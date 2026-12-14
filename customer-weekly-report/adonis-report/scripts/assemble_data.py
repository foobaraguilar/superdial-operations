#!/usr/bin/env python3
"""Turn saved query outputs into the report data JSON (numbers only; text left as TODO).

Usage: assemble_data.py WORKDIR [--report-date YYYY-MM-DD]

WORKDIR holds params.json (from render_sql.py) and q1_weekly.json ... q7_swaps.json. Each q*.json is
either a raw Hex `get_cell_output` response or a plain list of row dicts. Writes WORKDIR/data.json
and prints payer driver candidates (exact WoW decomposition) to help write the drivers table.
"""
import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path


def rows(wd: Path, name: str) -> list[dict]:
    j = json.loads((wd / f"{name}.json").read_text())
    r = j["result"]["rows"] if isinstance(j, dict) else j
    if isinstance(j, dict) and j["result"].get("truncated"):
        raise SystemExit(f"{name}: Hex output is truncated at 50 rows; tighten the query.")
    return r


def num(v):
    if v is None or v == "" or v == "None":
        return None
    f = float(v)
    return int(f) if f.is_integer() and "." not in str(v) else f


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("--report-date")
    a = ap.parse_args()
    wd = Path(a.workdir)
    P = json.loads((wd / "params.json").read_text())
    ws, pw = P["week_start"], P["prev_week"]

    q1 = rows(wd, "q1_weekly")
    by = {}
    for r in q1:
        by.setdefault(r["wk"], {})[r["acct"]] = r
    weeks = sorted(by, reverse=True)
    weekly = [{"wk": w, "adonis_calls": num(by[w]["Adonis"]["calls"]), "adonis_succ": num(by[w]["Adonis"]["succ"]),
               "robo_calls": num(by[w]["Robo"]["calls"]), "robo_succ": num(by[w]["Robo"]["succ"])}
              for w in weeks if "Adonis" in by[w] and "Robo" in by[w]]
    bot_only = {k: [num(by[pw][k]["bot_only_success_pct"]), num(by[ws][k]["bot_only_success_pct"])] for k in ("Adonis", "Robo")}
    human = {k: [num(by[pw][k]["human_touch_pct"]), num(by[ws][k]["human_touch_pct"])] for k in ("Adonis", "Robo")}

    q3 = rows(wd, "q3_causes")
    causes, succ4 = {}, {}
    for r in q3:
        acct, c = r["acct"], r["cause"]
        trip = [num(r["n4"]), num(r["n0"]), num(r["n1"])]
        if c == "_SUCCESS":
            succ4[acct] = trip[0]
        elif c != "_TOTAL":
            causes.setdefault(c, {"Adonis": [0, 0, 0], "Robo": [0, 0, 0]})[acct] = trip
    causes = [{"cause": c, "adonis": v["Adonis"], "robo": v["Robo"]} for c, v in sorted(causes.items(), key=lambda kv: -kv[1]["Adonis"][0])]

    q2 = rows(wd, "q2_payers")
    payers = [[r["acct"], r["payer"], num(r["n0"]), num(r["sr0"]), num(r["n1"]), num(r["sr1"]), num(r["n2"]), num(r["sr2"])]
              for r in q2 if num(r["n0"])]
    payers.sort(key=lambda p: -p[2])

    scripts = [[r["acct"], r["script"], num(r["n0"]), num(r["s0"]), num(r["n1"]), num(r["s1"]), num(r["s_prior4"]), num(r["human0"])]
               for r in rows(wd, "q4_scripts") if num(r["n0"])]
    cnf = [[r["payer"], "Adonis" if r["acct"] == "Adonis" else "Adonis - Robo", num(r["n4"]), num(r["cnf4"]), num(r["cnf0"])]
           for r in rows(wd, "q5_claim_not_found")]
    swaps = [[r["payer"], r["acct"], r["cur_number"], num(r["n4"]), num(r["sr4"]), num(r["nf"]),
              f"{num(r['dead'])} / {num(r['wd'])} / {num(r['ivr'])}", num(r["n0"]), num(r["sr0"]), r["best_number"],
              num(r["best_sr"]), num(r["best_n"]), num(r["back"])] for r in rows(wd, "q7_swaps")]

    rd = a.report_date or datetime.now(timezone.utc).date().isoformat()
    data = {
        "report_date": rd, "week_start": ws,
        "excluded_batches": [{"id": b, "note": ""} for b in P["excluded_batches"]],
        "weekly": weekly, "bot_only": bot_only, "human_touch": human, "succ4": succ4, "causes": causes,
        "cause_actions": {}, "payers": payers, "drivers": [], "scripts": scripts, "cnf": cnf, "swaps": swaps,
        "text": {"title": "TODO", "tldr": ["TODO"], "went_well": [], "went_bad": [], "todos": [],
                 "todo_note": "", "score_note": "", "drivers_note": "", "causes_note": "", "cnf_note": "", "swaps_note": ""},
    }
    (wd / "data.json").write_text(json.dumps(data, indent=1))
    print(f"wrote {wd / 'data.json'}: {len(weekly)} weeks, {len(payers)} payers, {len(causes)} causes, "
          f"{len(scripts)} scripts, {len(cnf)} cnf, {len(swaps)} swaps")
    if len(weekly) < 14:
        print("WARNING: fewer than 14 complete weeks in q1; the scorecard needs 14.")

    # WoW decomposition per payer, against the account average (sums to the account WoW over all payers):
    #   rate = share_now * (sr_now - sr_prev);  mix = (share_now - share_prev) * (sr_prev - acct_prev)
    # A payer new this week has no sr_prev; its whole effect is mix vs the account average.
    for acct in ("Adonis", "Robo"):
        k = acct.lower()
        w0 = next(w for w in weekly if w["wk"] == ws)
        w1 = next(w for w in weekly if w["wk"] == pw)
        n0, n1, S1 = w0[f"{k}_calls"], w1[f"{k}_calls"], w1[f"{k}_succ"]
        contrib = []
        for p in payers:
            if p[0] != acct:
                continue
            c0, s0, c1, s1 = p[2], p[3] or 0, p[4] or 0, p[5]
            sh0, sh1 = c0 / n0, c1 / n1
            if s1 is None:
                rate, mix = 0.0, sh0 * (s0 - S1)
            else:
                rate, mix = sh0 * (s0 - s1), (sh0 - sh1) * (s1 - S1)
            contrib.append((rate + mix, rate, mix, p[1], c1, s1, c0, s0))
        contrib.sort()
        print(f"\n{acct} driver candidates (pts of WoW = rate + mix; top-volume payers only):")
        for tot, rate, mix, name, c1, s1, c0, s0 in contrib[:6] + contrib[-6:]:
            print(f"  {tot:+.2f} (rate {rate:+.2f}, mix {mix:+.2f})  {name}: {s1}% ({c1}) -> {s0}% ({c0})")


if __name__ == "__main__":
    main()
