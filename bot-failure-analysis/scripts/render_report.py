"""Build one offline HTML report from a reconciled, de-identified attempt ledger."""
import argparse
import json
import os
import re
import subprocess
import tempfile
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prepare(d):
    """Allow an incomplete evidence set without inventing matches or speaker turns."""
    if d.get("customer") and d.get("reportDate"):
        day = date.fromisoformat(d["reportDate"])
        d["title"] = f"{d['customer']} | Bot Failure Analysis {day.month}/{day.day}"
    if d.get("scriptName"):
        d["subtitle"] = d["scriptName"]
    for field in ("title", "subtitle", "week", "scriptId"):
        require(isinstance(d.get(field), str) and d[field].strip(), "Missing " + field)
    config = d.setdefault("sankey", {})
    require(isinstance(config, dict), "sankey must be an object")
    for field in ("flagOrder", "inputOrder", "botOrder", "replyOrder"):
        items = config.get(field, [])
        require(isinstance(items, list) and all(isinstance(x, str) and x.strip() for x in items)
                and len(set(items)) == len(items), "Invalid category order in " + field)
    d.setdefault("observations", [])
    d.setdefault("findings", [])
    d.setdefault("improvements", [])
    d.setdefault("sources", [])
    d.setdefault("dialogues", [])
    d.setdefault("fieldSets", {})
    d.setdefault("comparisons", [])
    d.setdefault("coverage", "Only graded failures are included in the attempt explorer.")
    d.setdefault("gainNote", "The candidate counts and assumed recoveries are a scenario.")
    d.setdefault("traceNote", "No field-level matching rule was supplied.")
    d.setdefault("inputScope", "Fields reflect the reference definition. Delivery is unknown unless separately verified.")
    d.setdefault("relNote", "Insufficient evidence for a comparison.")
    d.setdefault("matchMethod", "No comparison rule supplied.")
    d.setdefault("schemaCounts", "Branch activation is unknown unless established on the same attempt.")
    d.setdefault("reference", {"scope": "No script reference was available.", "fields": [], "questions": []})
    for f in d.get("fields", d["reference"]["fields"]):
        if isinstance(f.get("aliases"), str):
            f["aliases"] = [f["aliases"]] if f["aliases"] else []
    for name in ["reviewScope", "pairedScope", "allScope"]:
        scope = d.setdefault(name, {})
        require("cases" not in scope, "Scopes cannot override the failure ledger")
        scope.setdefault("intro", d["coverage"])
        scope.setdefault("insight", "")
        scope.setdefault("method", "Unknown stages remain visible.")
    if "traceScope" in d:
        require("cases" not in d["traceScope"], "Trace rows must come from the weekly ledger")
    for extra in d.get("extraStudies", []):
        require(extra.get("supplement") is True and extra.get("transcript") is True,
                "Additional transcript windows must be marked as supplements")
    d["reviewScope"]["transcript"] = True
    for i, a in enumerate(d["cases"]):
        # Earlier exports used separate input, question and turn arrays.
        if a.get("inputs") is not None and "fieldSet" not in a:
            values = a["inputs"]
            a["fieldSet"] = f"legacy-{i}"
            d["fieldSets"][a["fieldSet"]] = {
                "label": "Retained fields",
                "filled": [k for k, v in values.items() if v is not None and v != ""],
                "blank": [k for k, v in values.items() if v is None or v == ""],
                "covered": list(values)
            }
        if a.get("flow") and "exchange" not in a:
            a["exchange"] = dict(paired=True, path=a["flow"], inputs=a["flow"][0],
                                 schema=" · ".join(a.get("questions", [])),
                                 bot=a["flow"][1], response=a["flow"][2])
        ex = a.get("exchange")
        if ex is not None:
            require(isinstance(ex, dict) and type(ex.get("paired")) is bool, "Invalid exchange")
            # Legacy ledgers have one selected reply tag in signals. Explicit matched takes precedence.
            if "matched" not in ex:
                tags = {"refusal", "lookup", "route", "closed", "hold"}
                ex["matched"] = ex["paired"] and bool(tags.intersection(a.get("signals", [])))
            require(type(ex["matched"]) is bool and (not ex["matched"] or ex["paired"]),
                    "Matched payer exchange requires a paired bot turn and reply")
            if ex["paired"]:
                require(all(isinstance(ex.get(f), str) and ex[f].strip() for f in ("bot", "response")),
                        "A paired exchange needs both sides of the conversation")
            if ex["matched"]:
                require(all(isinstance(ex.get(f), str) and ex[f].strip() for f in ("inputs", "schema")),
                        "Include input and question context with each matched exchange")
        if "flags" in a:
            flags = a["flags"]
            require(isinstance(flags, list) and all(isinstance(f, str) and f.strip() and
                    not f.startswith("__") for f in flags), "Invalid recorded flag")
    return d


def check_links(d, lookup):
    questions = d["reference"]["questions"]
    by_alias = {q["alias"]: q for q in questions}
    require(len(by_alias) == len(questions), "Duplicate question alias")
    for q in questions:
        visited = {q["alias"]}
        while q.get("parent"):
            parent = q["parent"]
            require(parent in by_alias and parent not in visited, "Missing parent or circular question")
            visited.add(parent)
            q = by_alias[parent]
    names = {f["name"] for f in d.get("fields", d["reference"]["fields"])}
    for fields in d["fieldSets"].values():
        require(not set(fields["filled"]).intersection(fields["blank"]), "Field both populated and blank")
        if "covered" in fields:
            require(set(fields["filled"] + fields["blank"]) <= set(fields["covered"]), "Field outside coverage")
    for a in d["cases"]:
        require(not a.get("fieldSet") or a["fieldSet"] in d["fieldSets"], "Unknown payload")
        require(all(t["field"] in names for t in a.get("traces", [])), "Unknown traced field")
        require(not a.get("comparable") or isinstance(a.get("flags"), list), "Comparison lacks flags")
        if "flags" in a:
            require(len(a["flags"]) == len(set(a["flags"])), "Duplicate flag")
        for path in [a.get("exchange", {}).get("path"), a.get("fieldFlow")]:
            if path is not None:
                require(isinstance(path, list) and len(path) == 4 and all(isinstance(x, str) and x.strip() for x in path) and path[-1] == d["grades"][a["grade"]], "Inconsistent Sankey path")
        if "exchange" in a:
            require(a["exchange"].get("path") and isinstance(a["exchange"]["paired"], bool), "Missing exchange path")
        if a.get("fieldFlow"):
            require(a.get("primaryTrace") in a.get("traces", []), "Missing primary field trace")
    for study in [{"cases": d["dialogues"]}, *d.get("extraStudies", [])]:
        seen = set()
        for x in study["cases"]:
            k = (x["call"], x["att"])
            require(k not in seen, "Duplicate reviewed attempt")
            seen.add(k)
            require(len(x["flow"]) == 4 and all(x["flow"]), "Incomplete reviewed path")
            if not study.get("supplement"):
                require(k in lookup and x["flow"][3] == d["grades"][lookup[k]["grade"]], "Review does not match ledger")
            i, j = x["pair"]
            require(0 <= i < j < len(x["turns"]), "Speaker pair outside transcript")
            require(all(t.get("speaker") and t.get("position") and t.get("text") for t in x["turns"]), "Incomplete transcript")
            require(set(x.get("aliases", [])) <= by_alias.keys(), "Unrecognized question link")
    for note in d.get("schemaNotes", []):
        if note.get("alias"):
            require(note["alias"] in by_alias, "Unknown question in note")
        if note.get("review") is not None:
            require(0 <= note["review"] < len(d["dialogues"]), "Unknown review link")



def validate(d):
    prepare(d)
    c = d["counts"]
    cases = d["cases"]
    for name in ("total", "passed", "failed", "ungraded", "firstFailed", "retried",
                 "retryPassed", "retryUngraded", "noRetry"):
        require(type(c.get(name)) is int and c[name] >= 0, "Invalid count " + name)
    require(c["total"] > 0 and c["total"] == c["passed"] + c["failed"] + c["ungraded"], "Weekly grades do not reconcile")
    require(len(cases) == c["failed"], "Missing or extra failed attempts")
    lookup = {(a["call"], a["att"]): a for a in cases}
    require(len(lookup) == len(cases), "Duplicate call and attempt number")
    for a in cases:
        require(isinstance(a["call"], str) and a["call"].strip(), "Missing opaque call key")
        require(a["grade"] in d["grades"] and a["bucket"] in d["buckets"], "Unrecognized failure or activity group")
        require(isinstance(a["retry"], bool), "Retry must be a boolean")
        require(type(a["att"]) is int and a["att"] > 0, "Invalid attempt number")
        require(a.get("decisions") is None or isinstance(a["decisions"], int) and a["decisions"] >= 0, "Invalid model decision count")
        if a["retry"]:
            require(a["att"] == 2 and (a["call"], 1) in lookup, "Missing paired failed first attempt")
        if a.get("flow"):
            require(len(a["flow"]) == 4 and all(a["flow"]) and a["flow"][-1] == d["grades"][a["grade"]], "Incomplete or inconsistent spoken path")
            require(a.get("inputs") is not None and a.get("questions") and a.get("turns"), "Spoken path lacks same-attempt evidence")
    check_links(d, lookup)
    require(sum(a["att"] == 1 for a in cases) == c["firstFailed"], "First attempts do not reconcile")
    retry_count = sum(a["retry"] for a in cases)
    require(c["retried"] == retry_count + c["retryPassed"] + c["retryUngraded"], "Retry outcomes do not reconcile")
    require(c["firstFailed"] == c["retried"] + c["noRetry"], "First failures do not reconcile")
    for o in d["observations"]:
        require((o["call"], o["att"]) in lookup, "Observation outside the failure cohort")
    for x in d["improvements"]:
        require(0 <= x["wins"] <= x["failed"] and 0 <= x["retry"] <= x["failed"], "Invalid gain assumption")
    require(sum(x["failed"] for x in d["improvements"]) <= len(cases), "Improvement pools exceed cohort")
    require(all(urlsplit(s["url"]).scheme == "https" for s in d["sources"]), "Evidence URLs must use HTTPS")
    paired = [a for a in cases if a.get("exchange", {}).get("paired")]
    matched = [a for a in paired if a["exchange"]["matched"]]
    counts = {"failed": len(cases), "paired": len(paired), "matched": len(matched),
              "matchedCalls": len({a["call"] for a in matched}), "failedRetries": retry_count}
    for field, expected in d["sankey"].get("expected", {}).items():
        require(field in counts and counts[field] == expected,
                f"Independent count mismatch for {field} (expected {expected}, found {counts.get(field)})")
    return counts


def load_data(source):
    text = source.read_text(encoding="utf-8")
    if source.suffix.lower() in (".html", ".htm"):
        # Import only embedded JSON. Never run the supplied HTML or copy its layout.
        match = re.search(r'<script type="application/json" id="report-data">(.+?)</script>', text, re.S)
        require(match is not None, "Expected a report with embedded report-data JSON")
        text = match.group(1)
    return json.loads(text)


def render(source, output):
    require(source.resolve() != output.resolve(), "Choose a separate output path")
    data = load_data(source)
    summary = validate(data)
    template = (ROOT / "assets/report.html").read_text(encoding="utf-8")
    styles = (ROOT / "styling/report.css").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    parts = {"BASE_CSS": styles, "TITLE": escape(data["title"]), "DATA": payload}
    for name in parts:
        require(template.count("@@" + name + "@@") == 1, "Invalid template slot " + name)
    html = re.sub(r"@@([A-Z_]+)@@", lambda m: parts[m[1]], template)
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False) as f:
        f.write(html)
    os.replace(f.name, output)
    print(json.dumps(summary))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--check", action="store_true", help="Run the Node interaction checks")
    p.add_argument("--png", type=Path, help="Also export the first view using Node and @napi-rs/canvas")
    args = p.parse_args()
    if args.png:
        require(args.png.resolve() not in (args.input.resolve(), args.output.resolve()),
                "PNG must have its own output path")
    render(args.input, args.output)
    if args.check or args.png:
        cmd = ["node", str(ROOT / "scripts/check_report.cjs"), str(args.output)]
        if args.png:
            args.png.parent.mkdir(parents=True, exist_ok=True)
            cmd.append(str(args.png))
        subprocess.run(cmd, check=True)
