"""Build the Health Prime summary PDF ("Health_Prime_Summary_<Mon D>-<Mon D>_<YYYY>.pdf") from the workdir.

Usage: python3 build_summary.py WORKDIR --out DIR

Reads params.json, base.psv, results.json (analyze.py), text.json (narrative, see references/text-schema.md) and ../config.json.
Adjusted basis: the payers Health Prime asked us to exclude are left out, and claims on the flagged numbers count at the
replacement number's rate. Layout copied from hpi-report-1207/short2.py.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hp_common import SKILL, classify, family, load_json, norm_payer, read_base, week_label  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
GRP = {"Can't reach a rep: IVR navigation failure": "Can't reach a rep: phone menu (IVR)",
       "Can't reach a rep: wrong department / routing": "Can't reach a rep: wrong department",
       "Missing input: a required field was not sent": "Missing input on the request",
       "Payer could not match a field (SuperDial reviews)": "Payer could not match a field",
       "Wrong phone number: number Health Prime sent": "Wrong number sent by Health Prime",
       "Wrong phone number: number from SuperDial's directory": "Wrong number from SuperDial's directory",
       "Representative ended call or refused": "Rep ended call or refused", "Other": "Other"}
OWN = dict(zip(GRP.values(), ["SuperDial", "SuperDial", "Health Prime", "SuperDial reviews", "Health Prime", "SuperDial", "SuperDial", "—"]))


def pct(x) -> str:
    return "—" if x is None else f"{x:.1f}%"


def cls(x) -> str:
    return "" if x is None else ("good" if x >= 75 else "bad" if x < 40 else "")


def dcls(x) -> str:
    return "" if x is None or abs(x) < .05 else ("up" if x > 0 else "down")


def fmt(ph: str) -> str:
    return f"{ph[:3]}-{ph[3:6]}-{ph[6:]}" if len(ph) == 10 else (ph or "—")


def r(s, n):
    return 100 * s / n if n else None


def pdf_name(week_start: str, week_end: str) -> str:
    a, b = dt.date.fromisoformat(week_start), dt.date.fromisoformat(week_end)
    right = f"{b.day}" if a.month == b.month else f"{b:%b}{b.day}"
    return f"Health_Prime_Summary_{a:%b}{a.day}-{right}_{b.year}.pdf"


class Summary:
    """Adjusted weekly numbers, tables and the final HTML for the summary PDF."""

    def __init__(self, wd: Path) -> None:
        self.wd = wd
        self.P, self.D, self.T = load_json(wd / "params.json"), load_json(wd / "results.json"), load_json(wd / "text.json")
        self.cfg = load_json(SKILL / "config.json")
        self.weeks = self.P["weeks"]
        self.cur, self.prev, self.p3 = self.weeks[-1], self.weeks[-2], self.weeks[:-1]
        self.exclude = self.cfg["exclude_payers"]
        self.swap_rate = {sw["old"].replace("-", ""): sw["rate_new"] / 100 for sw in self.D["whatif"]["swaps"]}
        self.swap_new = {sw["old"].replace("-", ""): (sw["label"], sw["new"], sw["rate_new"]) for sw in self.D["whatif"]["swaps"]}
        self.adjusted()

    def excluded(self, payer: str) -> str | None:
        return next((lab for lab, pat in self.exclude if re.search(pat, payer, re.I)), None)

    def adjusted(self) -> None:
        act, adj = collections.defaultdict(lambda: [0, 0]), collections.defaultdict(lambda: [0.0, 0])
        famw = collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0, 0]))
        self.open_cur, self.swap_cur, self.excl_cur = 0, [0, 0], collections.Counter()
        for x in read_base(self.wd / "base.psv"):
            wk, n, phone = x["wk"], x["n"], x["phone"]
            if x["status"] == "Open":
                self.open_cur += n if wk == self.cur else 0
                continue
            ok = x["status"] == "Success"
            act[wk][0] += n * ok
            act[wk][1] += n
            p = norm_payer(x["payer_raw"])
            ex = self.excluded(p)
            if ex:
                if wk == self.cur:
                    self.excl_cur[ex] += n
                continue
            s = n * self.swap_rate[phone] if phone in self.swap_rate else n * ok
            if wk == self.cur and phone in self.swap_rate:
                self.swap_cur[0] += n
                self.swap_cur[1] += n * ok
            adj[wk][0] += s
            adj[wk][1] += n
            famw[family(p)][wk][0] += s
            famw[family(p)][wk][1] += n
        self.act, self.adj, self.famw = act, adj, famw

    def rc(self) -> list:
        return [x for x in self.D["rows_cur"] if not self.excluded(x["payer"]) and x["phone"] not in self.swap_rate]

    def tables(self) -> dict:
        """Every computed HTML fragment, named as in short2.py."""
        adj, act, D, CUR, P3 = self.adj, self.act, self.D, self.cur, self.p3
        L = {w: week_label(w) for w in self.weeks}
        t = {}
        t["wk_rows"] = "".join(
            f"<tr{' class=b' if w == CUR else ''}><td>{L[w]}{' (this week)' if w == CUR else ''}</td><td class='r'>{adj[w][1]:,}</td>"
            f"<td class='r b {cls(r(*adj[w]))}'>{pct(r(*adj[w]))}</td><td class='r muted'>{pct(r(*act[w]))}</td></tr>" for w in self.weeks[::-1])
        RC = self.rc()
        fails = collections.Counter()
        for x in RC:
            if x["status"] == "Failure":
                fails[GRP[x["group"]]] += x["n"]
        self.tot_f = tot_f = sum(fails.values())
        t["fail_rows"] = "".join(f"<tr><td>{k}</td><td>{OWN[k]}</td><td class='r'>{v:,}</td><td class='r'>{100 * v / tot_f:.0f}%</td></tr>"
                                 for k, v in fails.most_common())
        pg = []
        for k, f in self.famw.items():
            if f[CUR][1] < self.cfg["summary_min_group_claims"]:
                continue
            c, b = r(*f[CUR]), r(sum(f[w][0] for w in P3), sum(f[w][1] for w in P3))
            pg.append((f[CUR][1], k, c, b))
        pg.sort(reverse=True)
        t["pg_rows"] = "".join(f"<tr><td>{k}</td><td class='r'>{n:,}</td><td class='r muted'>{pct(b)}</td><td class='r b {cls(c)}'>{pct(c)}</td>"
                               f"<td class='r {dcls(None if b is None else c - b)}'>{'—' if b is None else f'{c - b:+.1f}'}</td></tr>"
                               for n, k, c, b in pg[:11])
        G = D["group_order"]
        NO_REP, WRONG_DEPT, MISSING, INCORRECT, NUM_HP, NUM_SD, REFUSED, OTHER = G
        cnt = lambda group: sum(x["n"] for x in RC if x["status"] == "Failure" and x["group"] == group)  # noqa: E731
        self.cnt = {g: cnt(g) for g in G}
        mc, mp = collections.Counter(), collections.defaultdict(collections.Counter)
        for x in RC:
            if x["status"] == "Failure" and x["group"] == MISSING:
                mc[x["label"]] += x["n"]
                mp[x["label"]][family(x["payer"])] += x["n"]
        t["miss"] = "".join(f"<tr><td class='b'>{lab.replace(' missing', '')}</td><td class='r b'>{n}</td><td class='small'>"
                            f"{', '.join(f'{k} ({v})' for k, v in mp[lab].most_common(3))}</td></tr>" for lab, n in mc.most_common(7))
        wc = collections.Counter()
        for x in RC:
            if x["status"] == "Failure" and x["group"] == NUM_HP:
                wc[(x["payer"], x["phone"])] += x["n"]
        t["wrong"] = "".join(f"<tr><td>{p}</td><td class='mono'>{fmt(ph)}</td><td class='r b'>{n}</td><td class='small'>"
                             f"{'Placeholder. Send the real number' if ph == '8888888888' else 'Send the payer’s claims-status number'}</td></tr>"
                             for (p, ph), n in wc.most_common(7))
        tb, sc, kd = collections.defaultdict(lambda: [0, 0]), collections.Counter(), collections.defaultdict(collections.Counter)
        for x in RC:
            k = (family(x["payer"]), x["phone"])
            tb[k][0] += x["n"]
            tb[k][1] += x["n"] * (x["status"] == "Success")
            if x["status"] == "Failure" and x["group"] in (NO_REP, WRONG_DEPT):
                sc[k] += x["n"]
                kd[k]["m" if x["group"] == NO_REP else "d"] += x["n"]
        sd = ""
        for (fm, ph), n in sc.most_common(10):
            cl, okn = tb[(fm, ph)]
            rt = 100 * okn / cl
            sd += (f"<tr><td>{fm}</td><td class='mono'>{fmt(ph)}</td><td class='r b'>{n}</td><td class='r small'>{kd[(fm, ph)]['m']} / {kd[(fm, ph)]['d']}</td>"
                   f"<td class='r {cls(rt)}'>{rt:.0f}%</td><td class='small'>"
                   f"{'Most calls get through. Fix the menu branch that dead-ends' if rt >= 60 else 'Map a new route to claims, or test another number'}</td></tr>")
        t["sd"] = sd
        self.hp_n = self.cnt[MISSING] + self.cnt[NUM_HP]
        self.sd_n = self.cnt[NO_REP] + self.cnt[WRONG_DEPT] + self.cnt[NUM_SD] + self.cnt[REFUSED]
        t["daily"] = "".join(f"<tr><td>{int(d[5:7])}/{int(d[8:])}</td><td class='r'>{x['success'] + x['failure']:,}</td><td class='r'>{x['open']:,}</td></tr>"
                             for d, x in D["daily"].items() if d >= CUR)
        t["excl_txt"] = ", ".join(f"{k} ({v})" for k, v in self.excl_cur.most_common())
        t["swap_txt"] = "".join(f"<tr><td>{lab}</td><td class='mono'>{fmt(old)}</td><td class='mono'>{new}</td><td class='r'>{rt:.0f}%</td></tr>"
                                for old, (lab, new, rt) in self.swap_new.items())
        return t

    def metrics(self) -> dict:
        """Numbers the TL;DR quotes. --metrics-only prints them."""
        adj, act, P3 = self.adj, self.act, self.p3
        G = self.D["group_order"]
        return dict(
            claims=act[self.cur][1], rate=r(*act[self.cur]), p3_rate=r(sum(act[w][0] for w in P3), sum(act[w][1] for w in P3)),
            p3_avg_claims=sum(act[w][1] for w in P3) / 3, adj_rate=r(*adj[self.cur]),
            adj_p3=r(sum(adj[w][0] for w in P3), sum(adj[w][1] for w in P3)), prev_rate=r(*act[self.prev]),
            ivr_share=100 * self.D["groups"][self.cur][G[0]] / act[self.cur][1],
            ivr_share_p3=100 * sum(self.D["groups"][w][G[0]] for w in P3) / sum(act[w][1] for w in P3),
            open=self.open_cur, excluded=dict(self.excl_cur), swap_claims=self.swap_cur,
            daily={d: round(x["rate"], 1) for d, x in self.D["daily"].items() if d >= self.cur})

    def why_html(self) -> str:
        """The 'why the rate moved' page, from text.json["why"]. Empty when the key is absent."""
        w = self.T.get("why")
        if not w:
            return ""
        mix = ""
        for m in w["mix_rows"]:
            kind = m.get("kind", "row")
            if kind == "sub":
                mix += (f"<tr><td class='small'>&nbsp;&nbsp;{m['label']}</td><td class='r small'>{m['claims']}</td>"
                        f"<td class='r small {m.get('cls', '')}'>{m['rate']}</td></tr>")
            elif kind == "total":
                mix += f"<tr class='b'><td>{m['label']}</td><td class='r'>{m['claims']}</td><td class='r'>{m['rate']}</td></tr>"
            else:
                mix += f"<tr><td>{m['label']}</td><td class='r'>{m['claims']}</td><td class='r b {m.get('cls', '')}'>{m['rate']}</td></tr>"
        bullets = "".join(f"<li>{b}</li>" for b in w["meaning"])
        rows = ""
        for p in w["payers"]:
            name, claims, succ, main, dialed, better, who = p
            c = cls(float(succ.rstrip("%"))) if succ.rstrip("%").replace(".", "").isdigit() else ""
            rows += (f"<tr><td>{name}</td><td class='r'>{claims}</td><td class='r {c}'>{succ}</td><td class='small'>{main}</td>"
                     f"<td class='small'>{dialed}</td><td class='small'>{better}</td><td class='small'>{who}</td></tr>")
        tc, ts, tn = w["total"]
        rows += f"<tr class='b'><td>Total</td><td class='r'>{tc}</td><td class='r'>{ts}</td><td colspan='4' class='small'>{tn}</td></tr>"
        return f"""
<h1 style='font-size:14pt;margin-top:22px;border-bottom:2px solid #2f5fb3;page-break-before:always'>{w['heading']}</h1>
<div class='box'><p>{w['box']}</p></div>
<div class='two'><div><h2>Where this week's claims came from</h2><table><thead><tr><th>Payer group</th><th class='r'>Claims</th><th class='r'>Success</th></tr></thead><tbody>
{mix}</tbody></table></div>
<div><h2>What this means</h2><ul style='margin:4px 0 0 16px;padding:0;font-size:9pt'>
{bullets}
</ul></div></div>
<h2>{w['payers_heading']}</h2>
<div class='intro'>{w['payers_intro']}</div>
<table class='why'><thead><tr><th>Payer (as sent)</th><th class='r'>Claims</th><th class='r'>Success</th><th>Main failure</th><th>Number dialed (completed)</th><th>Better number (all clients)</th><th>Who acts</th></tr></thead><tbody>
{rows}
</tbody></table>
<div class='intro'>{w['outro']}</div>
"""

    def html(self) -> str:
        t, P, T = self.tables(), self.P, self.T
        G = self.D["group_order"]
        NO_REP, WRONG_DEPT, MISSING, INCORRECT, NUM_HP, NUM_SD, REFUSED, OTHER = G
        c, tot_f = self.cnt, self.tot_f
        ws, we = P["week_start"], P["week_end"]
        rng = f"{week_label(ws)} – {week_label(we)}"
        p3rng = f"{week_label(self.p3[0])} – {week_label(self.p3[-1])}"
        rd = dt.date.fromisoformat(T.get("report_date", P["report_date"]))
        nsw = len(self.swap_new)
        nword = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}.get(nsw, str(nsw))
        basis = ("<b>Adjusted:</b> the payers Health Prime asked us to exclude are left out, and claims sent to the "
                 f"{nword} numbers we flagged are counted at the replacement number's success rate. These {nword} numbers are still on "
                 "Health Prime's requests. The tables below use the adjusted basis.")
        css = (HERE / "report.css").read_text()
        h1 = "<h1 style='font-size:14pt;margin-top:22px;border-bottom:2px solid #2f5fb3{}'>{}</h1>"
        sd_note = f" {T['sd_note']}" if T.get("sd_note") else ""
        return f"""<!doctype html><html><head><meta charset='utf-8'><style>{css}
.two {{ display:flex; gap:18px; }} table.why td, table.why th {{ padding:2px 4px; font-size:7.6pt; line-height:1.2; }} table.why .mono {{ font-size:7.2pt; }} .two > div {{ flex:1; }}</style></head><body>
<h1>Health Prime: results for {rng}</h1>
<div class='sub'>Claim status · Batches due {rng} (full week) · Prepared by SuperDial · {rd:%B} {rd.day}, {rd.year}</div>
<div class='box'><p>{T['tldr']}</p><p class='small'>{basis}</p></div>
<div class='two'><div><h2>Success rate by week</h2><table><thead><tr><th>Week of</th><th class='r'>Claims</th><th class='r'>Success rate</th>
<th class='r'>Unadjusted</th></tr></thead><tbody>{t['wk_rows']}</tbody></table>
<h2>This week by batch</h2><table><thead><tr><th>Batch due</th><th class='r'>Claims finished</th><th class='r'>Still in progress</th></tr></thead><tbody>{t['daily']}</tbody></table></div>
<div><h2>Why claims did not complete this week</h2><table><thead><tr><th>Reason</th><th>Owner</th><th class='r'>Claims</th><th class='r'>Share</th></tr></thead>
<tbody>{t['fail_rows']}</tbody></table></div></div>
<h2>Largest payer groups this week</h2><div class='intro'>Prior 3 weeks = {p3rng} combined. Same basis as above.</div>
<table><thead><tr><th>Payer group</th><th class='r'>Claims</th><th class='r'>Prior 3 weeks</th><th class='r'>This week</th><th class='r'>Change (pts)</th></tr></thead>
<tbody>{t['pg_rows']}</tbody></table>
{h1.format(';page-break-before:always', f'What Health Prime can fix ({self.hp_n:,} claims, {100 * self.hp_n / tot_f:.0f}% of failures)')}
<h2>1. Change the {nword} numbers we flagged</h2><div class='intro'>Already flagged, still on the requests. This report counts these claims at the new number's rate.
This week {self.swap_cur[0]} claims went to the old numbers and {self.swap_cur[1]} completed. Excluded payers this week: {t['excl_txt']} claims.</div>
<table><thead><tr><th>Payer</th><th>Old number</th><th>New number</th><th class='r'>New-number success</th></tr></thead><tbody>{t['swap_txt']}</tbody></table>
<h2>2. Send missing inputs ({c[MISSING]:,} claims)</h2><div class='intro'>The payer asked for a field the request did not hold. Every claim is listed in HPI_action_missing_inputs_by_claim.csv.</div>
<table><thead><tr><th>Field to send</th><th class='r'>Failed</th><th>Top payer groups</th></tr></thead><tbody>{t['miss']}</tbody></table>
<h2>3. Fix wrong or dead numbers ({c[NUM_HP]:,} claims)</h2><div class='intro'>Numbers on Health Prime's requests where no claim completed in 4 weeks. Full list in HPI_action_wrong_or_dead_numbers.csv.</div>
<table><thead><tr><th>Payer (as sent)</th><th>Number sent</th><th class='r'>Failed</th><th>What to do</th></tr></thead><tbody>{t['wrong']}</tbody></table>
{h1.format('', f'What SuperDial is fixing ({self.sd_n:,} claims, {100 * self.sd_n / tot_f:.0f}% of failures)')}
<h2>Can't reach a rep ({c[NO_REP] + c[WRONG_DEPT]:,} claims)</h2>
<div class='intro'>Top payer and number pairs. Menu = the phone menu had no path to a rep; dept = we reached a department that does not give claim status. "Success" is all of this week's claims on that number.</div>
<table><thead><tr><th>Payer group</th><th>Number</th><th class='r'>Failed</th><th class='r'>Menu / dept</th><th class='r'>Success</th><th>Next step</th></tr></thead><tbody>{t['sd']}</tbody></table>
<div class='intro'>Also: {c[INCORRECT]:,} claims where the payer could not match a field (SuperDial reviews the calls before asking for any data change),
{c[REFUSED]:,} where the rep ended the call, and {c[NUM_SD]:,} on a wrong number from SuperDial's directory.{sd_note}</div>
{self.why_html()}
<p class='note'>Claims count in the week their batch was due. The last completed attempt decides each claim. Claims still in progress are not in the rate. Voicemail counts as a success, per Health Prime.</p>
</body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("--out", default=str(Path.home() / "Downloads"))
    ap.add_argument("--metrics-only", action="store_true")
    a = ap.parse_args()
    wd = Path(a.workdir)
    if a.metrics_only:
        if not (wd / "text.json").exists():
            (wd / "text.json").write_text('{"tldr": "TODO"}')
        s = Summary(wd)
        import json
        m = {k: round(v, 1) if isinstance(v, float) else v for k, v in s.metrics().items()}
        print(json.dumps(m, indent=1))
        return
    s = Summary(wd)
    html = s.html()
    (wd / "short.html").write_text(html)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pdf = out / pdf_name(s.P["week_start"], s.P["week_end"])
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", str(wd / "short.html")],
                   check=True, capture_output=True)
    print("PDF:", pdf)


if __name__ == "__main__":
    main()
