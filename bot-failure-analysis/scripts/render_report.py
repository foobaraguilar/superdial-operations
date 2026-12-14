"""Build one offline HTML report from a reconciled, de-identified attempt ledger."""
import argparse
import json
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prepare(d):
    """Allow an incomplete evidence set without inventing matches or speaker turns."""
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
        d.setdefault(name, {"intro": d["coverage"], "insight": "", "method": "Unknown stages remain visible."})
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
                require(len(path) == 4 and all(path) and path[-1] == d["grades"][a["grade"]], "Inconsistent Sankey path")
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
    require(c["total"] > 0 and c["total"] == c["passed"] + c["failed"] + c["ungraded"], "Weekly grades do not reconcile")
    require(len(cases) == c["failed"], "Missing or extra failed attempts")
    lookup = {(a["call"], a["att"]): a for a in cases}
    require(len(lookup) == len(cases), "Duplicate call and attempt number")
    check_links(d, lookup)
    for a in cases:
        require(a["grade"] in d["grades"] and a["bucket"] in d["buckets"], "Unrecognized failure or activity group")
        require(isinstance(a["retry"], bool), "Retry must be a boolean")
        require(isinstance(a["att"], int) and a["att"] > 0, "Invalid attempt number")
        require(a.get("decisions") is None or isinstance(a["decisions"], int) and a["decisions"] >= 0, "Invalid model decision count")
        if a["retry"]:
            require(a["att"] == 2 and (a["call"], 1) in lookup, "Missing paired failed first attempt")
        if a.get("flow"):
            require(len(a["flow"]) == 4 and all(a["flow"]) and a["flow"][-1] == d["grades"][a["grade"]], "Incomplete or inconsistent spoken path")
            require(a.get("inputs") is not None and a.get("questions") and a.get("turns"), "Spoken path lacks same-attempt evidence")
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
    return Counter(a["grade"] for a in cases)


def render(source, output):
    data = json.loads(source.read_text())
    validate(data)
    template = (ROOT / "assets/report.html").read_text()
    styles = (ROOT / "styling/report.css").read_text()
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = template.replace("@@BASE_CSS@@", styles).replace("@@TITLE@@", escape(data["title"])).replace("@@DATA@@", payload)
    output.write_text(html, encoding="utf-8")
    output.chmod(0o600)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    render(args.input, args.output)
