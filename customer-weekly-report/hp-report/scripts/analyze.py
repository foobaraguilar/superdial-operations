"""Aggregate one Health Prime due-date week (plus the 3 weeks before it) into results.json and the 3 action CSVs.

Usage: python3 analyze.py WORKDIR [--prev-dir DIR]

Reads WORKDIR/params.json (render_sql.py), base.psv, missing_claims.psv, payer_hist.psv (optional) and ../config.json.
--prev-dir  last week's report folder; its HPI_action_wrong_or_dead_numbers.csv marks numbers as "already flagged".
            Default: the newest ~/Downloads/hpi-report-* folder other than this week's.
Prints the numbers the narrative needs. Logic copied from hpi-report-1207/analyze.py and build.py.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hp_common import (DATA_INCORRECT, DATA_MISSING, GROUP_ORDER, NO_REP, NUMBER_HP, NUMBER_SD, OTHER, OWNER, REFUSED,  # noqa: E402
                       SKILL, WRONG_DEPT, classify, family, fmt_phone, load_json, norm_payer, read_base, week_label)

SHORT = {NO_REP: "menu", WRONG_DEPT: "wrong dept", DATA_MISSING: "missing input", DATA_INCORRECT: "field mismatch",
         NUMBER_HP: "wrong number (HP)", NUMBER_SD: "wrong number (SD)", REFUSED: "rep refused", OTHER: "other"}
NUMBER_WORKS = "Wrong-number result on a number that completes other claims (SuperDial reviews)"
FIELD_TO_SEND = {
    "PROVIDER_ID_MISSING": "Provider ID (the payer's ID for the provider)",
    "PROVIDER_OTHER_LICENSING_MISSING": "Other provider ID (payer's own provider number, e.g. LA Care provider #)",
    "MEDICARE_NUMBER_MISSING": "Medicare number (MBI)",
    "PROVIDER_PTAN_MISSING": "PTAN",
    "PROVIDER_FACILITY_INFO_MISSING": "Facility name",
    "FACILITY_ADDRESS_MISSING": "Facility address",
    "PROVIDER_FACILITY_LOCATION_MISSING": "Facility / service location",
    "PROVIDER_NAME_MISSING": "Provider name",
    "PROVIDER_FAX_MISSING": "Provider fax number",
    "CLAIM_NUMBER_MISSING": "Payer claim number",
    "CLAIM_EFT_CHECK_NUMBER_MISSING": "Check / EFT number",
    "CLAIM_AUTHORIZATION_NUMBER_MISSING": "Authorization number",
    "MEMBER_ADDRESS_MISSING": "Member address",
    "MEMBER_GROUP_MISSING": "Group number",
    "DATE_OF_INJURY_MISSING": "Date of injury",
    "OTHER": "Other required field (see the call result)",
    "": "Other required field (see the call result)",
}


def load_rows(wd: Path) -> list:
    rows = read_base(wd / "base.psv")
    for r in rows:
        r["payer"] = norm_payer(r.pop("payer_raw"))
        if r["status"] == "Failure":
            r["group"], r["label"] = classify(r["cat"], r["code"], r["reason"], bool(r["sent_phone"]) and r["phone"] != r["sent_phone"])
    # A wrong number fails every claim sent to it. When the same payer name and number completed other claims in the
    # 4-week window, the number is right; a single wrong-number result there is not a Health Prime fix.
    pair_ok = collections.Counter()
    for r in rows:
        if r["status"] == "Success":
            pair_ok[(r["payer"], r["phone"])] += r["n"]
    for r in rows:
        if r["status"] == "Failure" and r["group"] == NUMBER_HP and pair_ok[(r["payer"], r["phone"])] > 0:
            r["group"], r["label"] = OTHER, NUMBER_WORKS
    return rows


def rate(d: dict):
    n = d["s"] + d["f"]
    return 100 * d["s"] / n if n else None


def aggregate(rows: list, weeks: list, cfg: dict) -> dict:
    """Week totals, daily, failure groups, payers, what-if and the per-row lists the builders read."""
    cur, prev = weeks[-1], weeks[-2]
    out: dict = {"weeks": {}}
    for w in weeks:
        s = sum(r["n"] for r in rows if r["wk"] == w and r["status"] == "Success")
        f = sum(r["n"] for r in rows if r["wk"] == w and r["status"] == "Failure")
        o = sum(r["n"] for r in rows if r["wk"] == w and r["status"] == "Open")
        out["weeks"][w] = dict(success=s, failure=f, open=o, closed=s + f, rate=100 * s / (s + f) if s + f else 0.0)
    daily = collections.defaultdict(lambda: [0, 0, 0])
    for r in rows:
        if r["wk"] in (prev, cur):
            daily[r["due"]][{"Success": 0, "Failure": 1, "Open": 2}[r["status"]]] += r["n"]
    out["daily"] = {d: dict(success=v[0], failure=v[1], open=v[2], rate=100 * v[0] / max(1, v[0] + v[1])) for d, v in sorted(daily.items())}
    grp = collections.defaultdict(collections.Counter)
    for r in rows:
        if r["status"] == "Failure":
            grp[r["wk"]][r["group"]] += r["n"]
    out["groups"] = {w: {g: grp[w][g] for g in GROUP_ORDER} for w in weeks}
    out["group_owner"], out["group_order"] = OWNER, GROUP_ORDER
    out["payers"] = payer_weeks(rows, weeks)
    out["whatif"] = whatif(rows, weeks, cfg)
    out["rows_cur"] = [dict(payer=r["payer"], phone=r["phone"], sent_phone=r["sent_phone"], dial_src=r["dial_src"], status=r["status"],
                            group=r.get("group"), label=r.get("label"), code=r["code"], n=r["n"])
                       for r in rows if r["wk"] == cur and r["status"] != "Open"]
    return out


def payer_weeks(rows: list, weeks: list) -> list:
    cur, prev = weeks[-1], weeks[-2]
    pw = collections.defaultdict(lambda: collections.defaultdict(lambda: dict(s=0, f=0, o=0, g=collections.Counter(), l=collections.Counter())))
    for r in rows:
        d = pw[r["payer"]][r["wk"]]
        if r["status"] == "Success":
            d["s"] += r["n"]
        elif r["status"] == "Failure":
            d["f"] += r["n"]
            d["g"][r["group"]] += r["n"]
            d["l"][r["label"]] += r["n"]
        else:
            d["o"] += r["n"]
    payers = []
    for p, wks in pw.items():
        c = wks[cur]
        payers.append(dict(payer=p, cur_n=c["s"] + c["f"], cur_s=c["s"], cur_f=c["f"], cur_rate=rate(c),
                           prev_n=wks[prev]["s"] + wks[prev]["f"], prev_rate=rate(wks[prev]),
                           top_reason=c["l"].most_common(1)[0] if c["l"] else None,
                           weeks={w: dict(s=wks[w]["s"], f=wks[w]["f"], g=dict(wks[w]["g"]), l=dict(wks[w]["l"])) for w in weeks}))
    payers.sort(key=lambda x: -x["cur_n"])
    return payers


def whatif(rows: list, weeks: list, cfg: dict) -> dict:
    cur = weeks[-1]
    closed = [r for r in rows if r["wk"] == cur and r["status"] != "Open"]
    excl = []
    for label, pat in cfg["exclude_payers"]:
        sel = [r for r in closed if re.search(pat, r["payer"], re.I)]
        excl.append(dict(label=label, n=sum(r["n"] for r in sel), s=sum(r["n"] for r in sel if r["status"] == "Success")))
        for r in sel:
            r["excluded"] = True
    swaps = []
    end = (dt.date.fromisoformat(weeks[-1]) + dt.timedelta(days=6)).isoformat()
    window = f"{week_label(weeks[0])}-{week_label(end)}"
    for sw in cfg["swaps"]:
        hist = [r for r in rows if r["phone"] == sw["new"] and r["status"] != "Open"]
        h_s, h_n = sum(r["n"] for r in hist if r["status"] == "Success"), sum(r["n"] for r in hist)
        if sw["assumed_rate"] is None and not h_n:
            sys.exit(f"Swap {sw['label']}: no 4-week history on {sw['new']}; set assumed_rate in config.json")
        rate_new = sw["assumed_rate"] if sw["assumed_rate"] is not None else h_s / h_n
        sel = [r for r in closed if r["phone"] == sw["old"] and not r.get("excluded")]
        n, s = sum(r["n"] for r in sel), sum(r["n"] for r in sel if r["status"] == "Success")
        swaps.append(dict(label=sw["label"], old=fmt_phone(sw["old"]), new=fmt_phone(sw["new"]), n=n, s=s, rate_new=100 * rate_new,
                          rate_src="given" if sw["assumed_rate"] is not None else f"{h_s} of {h_n}, {window}",
                          extra=max(0.0, n * rate_new - s)))
    for r in closed:
        r.pop("excluded", None)
    return dict(base_s=sum(r["n"] for r in closed if r["status"] == "Success"), base_n=sum(r["n"] for r in closed),
                exclusions=excl, swaps=swaps)


class ActionCsvs:
    """Writes the three Health Prime action CSVs for this week's closed claims (same files as the 12/07 report)."""

    def __init__(self, wd: Path, rows_cur: list, swaps: list, cfg: dict, prev_csv: Path | None) -> None:
        self.wd, self.rc, self.swaps, self.cfg, self.prev_csv = wd, rows_cur, swaps, cfg, prev_csv

    def by_key(self, group: str, key) -> collections.Counter:
        c = collections.Counter()
        for r in self.rc:
            if r["status"] == "Failure" and r["group"] == group:
                c[key(r)] += r["n"]
        return c

    def claims_by(self, key) -> dict:
        t = collections.defaultdict(lambda: [0, 0])
        for r in self.rc:
            t[key(r)][0] += r["n"]
            if r["status"] == "Success":
                t[key(r)][1] += r["n"]
        return t

    def fail_pairs(self, group: str, key, total_key) -> list:
        c, t = self.by_key(group, key), self.claims_by(total_key)
        return [list(k) + [n, *t[total_key(dict(payer=k[0], phone=k[1], label=k[1]))]] for k, n in c.most_common()]

    def write(self, name: str, header: list, data: list) -> None:
        with open(self.wd / name, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(data)

    def run(self) -> dict:
        pair = lambda r: (r["payer"], r["phone"])  # noqa: E731
        flagged = set()
        if self.prev_csv and self.prev_csv.exists():
            flagged = {r["number_sent"][-10:] for r in csv.DictReader(open(self.prev_csv))}
        flagged |= {sw["old"].replace("-", "") for sw in self.swaps} | set(self.cfg["always_flagged_numbers"])
        issues = self.cfg["number_issues"]
        wrong = [r + ["already flagged" if r[1] in flagged else "new this week", issues.get(r[1], "")]
                 for r in self.fail_pairs(NUMBER_HP, pair, pair)]
        self.write("HPI_action_wrong_or_dead_numbers.csv", ["payer_as_sent", "number_sent", "wrong_number_fails", "claims_this_week",
                                                             "completed_this_week", "status", "issue"], wrong)
        miss = self.fail_pairs(DATA_MISSING, lambda r: (r["payer"], r["label"]), lambda r: r["payer"])
        self.write("HPI_action_missing_inputs.csv", ["payer_as_sent", "missing_field", "failed_this_week", "payer_claims_this_week",
                                                      "payer_completed_this_week"], [[a, b.replace(" missing", ""), n, c, d] for a, b, n, c, d in miss])
        claim_rows = []
        for line in (self.wd / "missing_claims.psv").read_text().splitlines():
            call_id, batch_id, due, payer, called, code, _reason = line.split("|")
            if code in ("MEMBER_SSN_MISSING", "PASSCODE_MISSING"):  # not fields Health Prime sends; counted as Other
                continue
            claim_rows.append([call_id, batch_id, due, payer, fmt_phone(called),
                               FIELD_TO_SEND.get(code, code.replace("_MISSING", "").replace("_", " ").title()), "Add the field to the request and resend"])
        claim_rows.sort(key=lambda r: (r[5], r[3], r[2]))
        self.write("HPI_action_missing_inputs_by_claim.csv",
                   ["call_id", "batch_id", "batch_due", "payer_as_sent", "number_called", "field_to_send", "action"], claim_rows)
        n_miss = sum(self.by_key(DATA_MISSING, lambda r: r["label"]).values())
        if len(claim_rows) != n_miss:
            print(f"WARNING: missing-input claim list has {len(claim_rows)} rows but base.psv counts {n_miss}. "
                  "Re-run both queries at the same time.")
        return dict(wrong_rows=len(wrong), missing_claims=len(claim_rows), prev_csv=str(self.prev_csv) if self.prev_csv else None)


def default_prev_dir(report_folder: str) -> Path | None:
    dirs = [p for p in (Path.home() / "Downloads").glob("hpi-report-*") if p.is_dir() and p.name != report_folder
            and (p / "HPI_action_wrong_or_dead_numbers.csv").exists()]
    return max(dirs, key=lambda p: p.stat().st_mtime) if dirs else None


def family_table(D: dict, weeks: list) -> dict:
    """Payer groups: this week vs the prior 3 weeks combined (unadjusted)."""
    cur, p3 = weeks[-1], weeks[:-1]
    fam = collections.defaultdict(lambda: collections.defaultdict(lambda: dict(s=0, f=0, g=collections.Counter())))
    for p in D["payers"]:
        for w, x in p["weeks"].items():
            d = fam[family(p["payer"])][w]
            d["s"] += x["s"]
            d["f"] += x["f"]
            for k, v in x["g"].items():
                d["g"][k] += v
    out = {}
    for k, f in fam.items():
        n = f[cur]["s"] + f[cur]["f"]
        pn, ps = sum(f[w]["s"] + f[w]["f"] for w in p3), sum(f[w]["s"] for w in p3)
        out[k] = dict(n=n, s=f[cur]["s"], f=f[cur]["f"], rate=100 * f[cur]["s"] / n if n else 0.0,
                      p3=100 * ps / pn if pn >= 15 else None, p3_n=pn, g=dict(f[cur]["g"]))
    return out


def print_brief(D: dict, weeks: list, wd: Path) -> None:
    """The facts the narrative is written from. Read all of it before writing text.json."""
    W, cur, p3 = D["weeks"], weeks[-1], weeks[:-1]
    p3n = sum(W[w]["closed"] for w in p3)
    p3r = 100 * sum(W[w]["success"] for w in p3) / p3n if p3n else 0
    print("\n== Weeks (unadjusted)")
    for w in weeks:
        print(f"  {w}: {W[w]['closed']:,} closed, {W[w]['rate']:.1f}%, {W[w]['open']} open")
    print(f"  prior 3 weeks: {p3r:.1f}% on {p3n:,} ({p3n / 3:,.0f}/wk)")
    print("\n== Daily (by batch due date)")
    for d, x in D["daily"].items():
        print(f"  {d}: {x['success'] + x['failure']:,} closed, {x['rate']:.1f}%, {x['open']} open")
    print("\n== Failure groups, share of closed claims: this week vs prior 3 weeks")
    for g in GROUP_ORDER:
        a = 100 * D["groups"][cur][g] / max(1, W[cur]["closed"])
        b = 100 * sum(D["groups"][w][g] for w in p3) / max(1, p3n)
        print(f"  {g}: {D['groups'][cur][g]:,} ({a:.1f}% vs {b:.1f}%)")
    fs = family_table(D, weeks)
    print("\n== Payer groups with 40+ claims: this week vs prior 3 weeks")
    for k, x in sorted(fs.items(), key=lambda kv: -kv[1]["n"]):
        if x["n"] < 40:
            continue
        d = "" if x["p3"] is None else f"{x['rate'] - x['p3']:+.1f}"
        pr = "—" if x["p3"] is None else f"{x['p3']:.1f}%"
        top = ", ".join(f"{SHORT[g]} {v}" for g, v in collections.Counter(x["g"]).most_common(2))
        print(f"  {k}: {x['n']} claims {x['rate']:.1f}% (prior {pr}) {d}  | {top}")
    print("\n== What-if")
    for e in D["whatif"]["exclusions"]:
        print(f"  excluded payer {e['label']}: {e['n']} claims, {e['s']} completed")
    for s in D["whatif"]["swaps"]:
        print(f"  swap {s['label']} {s['old']}->{s['new']}: {s['n']} claims this week, {s['s']} completed, new rate {s['rate_new']:.0f}% ({s['rate_src']})")
    ph = wd / "payer_hist.psv"
    if ph.exists() and ph.read_text().strip():
        print_mix(ph, weeks)


def print_mix(path: Path, weeks: list) -> None:
    """Split this week's claims by how often each payer name was sent before (for the 'why' page)."""
    new, rare, known = [0, 0], [0, 0], [0, 0]
    for line in path.read_text().splitlines():
        payer, first, prior_req, p4n, p4s, wn, ws = line.rsplit("|", 6)
        bucket = new if first >= weeks[-1] else (known if int(p4n) >= 40 else rare)
        bucket[0] += int(wn)
        bucket[1] += int(ws)
    print("\n== Payer mix (payer_hist.psv; 'known' = 40+ closed claims in the prior 4 weeks)")
    for name, b in (("known payers", known), ("rare payers", rare), ("never sent before this week", new)):
        print(f"  {name}: {b[0]:,} claims, {100 * b[1] / max(1, b[0]):.1f}%")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("--prev-dir")
    a = ap.parse_args()
    wd = Path(a.workdir)
    P, cfg = load_json(wd / "params.json"), load_json(SKILL / "config.json")
    weeks = P["weeks"]
    rows = load_rows(wd)
    D = aggregate(rows, weeks, cfg)
    folder = "hpi-report-" + P["report_date"][5:].replace("-", "")
    prev = Path(a.prev_dir) if a.prev_dir else default_prev_dir(folder)
    info = ActionCsvs(wd, D["rows_cur"], D["whatif"]["swaps"], cfg, prev / "HPI_action_wrong_or_dead_numbers.csv" if prev else None).run()
    D["families"] = family_table(D, weeks)
    (wd / "results.json").write_text(json.dumps(D, indent=1, default=str))
    print("results.json + 3 CSVs in", wd, info)
    print_brief(D, weeks, wd)


if __name__ == "__main__":
    main()
