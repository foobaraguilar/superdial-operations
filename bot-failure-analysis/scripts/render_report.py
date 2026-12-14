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


def validate(d):
    c = d["counts"]
    cases = d["cases"]
    require(c["total"] > 0 and c["total"] == c["passed"] + c["failed"] + c["ungraded"], "Weekly grades do not reconcile")
    require(len(cases) == c["failed"], "Missing or extra failed attempts")
    lookup = {(a["call"], a["att"]): a for a in cases}
    require(len(lookup) == len(cases), "Duplicate call and attempt number")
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
    output.write_text(template.replace("@@BASE_CSS@@", styles).replace("@@TITLE@@", escape(data["title"])).replace("@@DATA@@", payload))
    output.chmod(0o600)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    render(args.input, args.output)
