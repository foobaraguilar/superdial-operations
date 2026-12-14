#!/usr/bin/env python3
"""Render the Adonis weekly report (HTML -> PDF -> page-exact DOCX) from a data JSON.

Usage:
  uv run --with pymupdf --with python-docx python build_report.py DATA.json [--out DIR] [--workdir DIR] [--metrics-only]

--metrics-only prints the derived numbers (status, rollups, 4-week rate, gap) so the TL;DR and
notes can be written from them; it renders nothing. The data schema is in
references/data-schema.md; references/example_2026-12-10.json is a full example.
"""
import argparse
import html
import io
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
COL = {"green": "#1f8a4c", "amber": "#c27c0e", "red": "#b3261e"}
e = html.escape


def md(d: date) -> str:
    return f"{d.month}/{d.day}"


def pct(x) -> str:
    return "-" if x is None else f"{x:.1f}%"


def table(cols, rows, cls=""):
    h = "".join(f"<th>{c}</th>" for c in cols)
    b = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def pill(txt, st):
    return f'<span class="pill" style="background:{COL[st]}">{txt}</span>'


def status(wow, cur, prior3):
    up, above = wow > 0, cur > prior3
    return "green" if up and above else "red" if not up and not above else "amber"


def metrics(D: dict) -> dict:
    ws = date.fromisoformat(D["week_start"])
    W = D["weekly"]  # newest first
    if len(W) < 14:
        raise SystemExit(f"weekly needs 14 weeks (newest first); got {len(W)}")
    if W[0]["wk"] != D["week_start"]:
        raise SystemExit(f"weekly[0] is {W[0]['wk']}, expected week_start {D['week_start']}")
    M = {"ws": ws, "we": ws + timedelta(days=6), "prev": ws - timedelta(days=7), "prev2": ws - timedelta(days=14),
         "four": ws - timedelta(days=21), "acct": {}}
    tot4 = {}
    for acct, ck, sk in (("Adonis", "adonis_calls", "adonis_succ"), ("Robo", "robo_calls", "robo_succ")):
        s = [w[sk] for w in W]
        prior3 = sum(s[1:4]) / 3
        wow = s[0] - s[1]
        t4 = sum(w[ck] for w in W[:4])
        succ4 = D["succ4"][acct]
        r4 = succ4 / t4 * 100
        fails4 = sum(c[acct.lower()][0] for c in D["causes"])
        if fails4 + succ4 != t4:
            print(f"WARNING {acct}: causes ({fails4}) + succ4 ({succ4}) != 4-week calls ({t4}). Check q3 vs q1.", file=sys.stderr)
        tot4[acct] = t4
        M["acct"][acct] = dict(cur=s[0], calls=W[0][ck], wow=wow, prior3=prior3, roll3=sum(s[0:3]) / 3,
                               lo=min(s[:13]), hi=max(s[:13]), r4=r4, t4=t4, gap=90 - r4,
                               status=status(wow, s[0], prior3))
    return M


def build_html(D: dict, M: dict) -> str:
    T, W, A, R = D["text"], D["weekly"], M["acct"]["Adonis"], M["acct"]["Robo"]
    ws, we, prev, prev2, four = M["ws"], M["we"], M["prev"], M["prev2"], M["four"]
    lw = f"{md(ws)}-{md(we)}"
    bo, ht = D["bot_only"], D["human_touch"]

    where = table(["Metric", "Adonis", "Adonis - Robo"], [
        [f"Last full week ({lw})", pill(f"{A['cur']:.1f}% ({A['wow']:+.1f} pts WoW) on {A['calls']:,} calls", A["status"]),
         pill(f"{R['cur']:.1f}% ({R['wow']:+.1f} pts WoW) on {R['calls']:,} calls", R["status"])],
        [f"Last 4 full weeks ({md(four)}-{md(we)})", f"<b>{A['r4']:.1f}% on {A['t4']:,} calls</b>", f"<b>{R['r4']:.1f}% on {R['t4']:,} calls</b>"],
        ["3-week rolling avg (full weeks)", f"<b>{A['roll3']:.1f}%</b>", f"<b>{R['roll3']:.1f}%</b>"],
        ["13-week range", f"<b>{A['lo']:.1f}% - {A['hi']:.1f}%</b>", f"<b>{R['lo']:.1f}% - {R['hi']:.1f}%</b>"],
        ["Bot-only success (no human touch), WoW", f"<b>{bo['Adonis'][0]}% -> {bo['Adonis'][1]}%</b>", f"<b>{bo['Robo'][0]}% -> {bo['Robo'][1]}%</b>"],
        ["Gap to 90%", f"<b>{A['gap']:.1f} pts (~{A['gap'] / 100 * A['t4']:,.0f} more successes per 4 weeks)</b>",
         f"<b>{R['gap']:.1f} pts (~{R['gap'] / 100 * R['t4']:,.0f} more successes per 4 weeks)</b>"],
    ], "where")

    wb = table(["", "Account", "Payer / script"],
               [["<span class='ok'>Went well</span>", a, t] for a, t in T["went_well"]] +
               [["<span class='bad'>Went badly</span>", a, t] for a, t in T["went_bad"]], "wb")

    todos = table(["#", "To-do", "Owner", "When", "Expected gain"], T["todos"], "todo")

    score_rows = []
    for i in range(13):
        w, p = W[i], W[i + 1]
        da, dr = w["adonis_succ"] - p["adonis_succ"], w["robo_succ"] - p["robo_succ"]
        ac = pill(f"{w['adonis_succ']:.1f}%", A["status"]) if i == 0 else f"<b>{w['adonis_succ']:.1f}%</b>"
        rc = pill(f"{w['robo_succ']:.1f}%", R["status"]) if i == 0 else f"<b>{w['robo_succ']:.1f}%</b>"
        score_rows.append([md(date.fromisoformat(w["wk"])), f"{w['adonis_calls']:,}", ac, f"{da:+.1f} pts ({'up' if da > 0 else 'down'})",
                           f"{w['robo_calls']:,}", rc, f"{dr:+.1f} pts ({'up' if dr > 0 else 'down'})"])
    score = table(["Week", "Adonis calls", "Adonis success", "Adonis WoW", "Robo calls", "Robo success", "Robo WoW"], score_rows)

    pay = table(["Payer", "Acct", f"Calls {md(ws)}", "Calls WoW", f"Success {md(prev2)}", f"Success {md(prev)}", f"Success {md(ws)}", "WoW pts"],
                [[e(p), a, f"{n0:,}", f"{n0 - n1:+,}", pct(s2), pct(s1), f"<b>{s0:.1f}%</b>",
                  "-" if s1 is None else f"{s0 - s1:+.1f} pts"]
                 for a, p, n0, s0, n1, s1, n2, s2 in D["payers"][:30]], "pay")

    drv = table(["Account", "Direction", "Driver", f"Week of {md(prev)} -> {md(ws)}", "Pts"],
                [[a, d, dr, det, f"<b>{p}</b>"] for a, d, dr, det, p in D["drivers"]], "drv")

    scr = table(["Account", "Script", f"Calls {md(ws)}", f"Success {md(prev)}", f"Success {md(ws)}", "Prior 4-wk avg", f"Human touch {md(ws)}"],
                [[a, e(s), f"{n0:,}", pct(s1), f"<b>{s0:.1f}%</b>", pct(p4), f"{h:.0f}%"] for a, s, n0, s0, n1, s1, p4, h in D["scripts"]])

    actions = D.get("cause_actions", {})
    fa, fr = A["t4"] - D["succ4"]["Adonis"], R["t4"] - D["succ4"]["Robo"]
    rows = []
    for c in D["causes"]:
        a4, a0, _ = c["adonis"]
        r4, r0, _ = c["robo"]
        rows.append((c["cause"] == "Other", -a4, [f"<b>{e(c['cause'])}</b>", f"{a4 / A['t4'] * 100:.1f}", f"{a4:,} / {a4 / fa * 100:.0f}%",
                     f"{a0 / A['calls'] * 100:.1f}", f"{r4 / R['t4'] * 100:.1f}", f"{r4:,} / {r4 / fr * 100:.0f}%",
                     f"{r0 / R['calls'] * 100:.1f}", actions.get(c["cause"], "")]))
    causes = table(["Cause", "Adonis (pts lost)", "Adonis # / % of fails", f"Adonis pts, wk {md(ws)}", "Robo (pts lost)",
                    "Robo # / % of fails", f"Robo pts, wk {md(ws)}", "Action"], [r for *_, r in sorted(rows)], "cz")

    cnf = table(["Payer", "Account", "Calls (4 wks)", "Claim not found", "% of calls", f"Claim not found, wk {md(ws)}"],
                [[e(p), a, f"{n:,}", c, f"<b>{c / n * 100:.1f}%</b>", c0] for p, a, n, c, c0 in D["cnf"]])

    swp = table(["Payer", "Account", "Current number", "Calls (4 wks)", "Success", "Number fails", "Dead / wrong dept / IVR",
                 f"Calls wk {md(ws)} (success)", "Swap to (SuperDial 60d)", "Successes back / 4 wks"],
                [[e(p), a, cur, f"{n4:,}", f"{s4}%", nf, br, f"{n0} ({s0}%)", f"{to}<br>({tsr}%, n={tn:,})", f"<b>~{bk}</b>"]
                 for p, a, cur, n4, s4, nf, br, n0, s0, to, tsr, tn, bk in D["swaps"]], "swp")

    excl = D.get("excluded_batches", [])
    excl_sub = f" Excludes batches {' and '.join(b['id'] for b in excl)}{(' ' + T['excl_detail']) if T.get('excl_detail') else ''}." if excl else ""
    excl_note = (" Batches " + " and ".join(f"{b['id']} ({b['note']})" if b.get("note") else b["id"] for b in excl) +
                 " are excluded from every table.") if excl else ""
    tldr = "".join(f"<li>{li}</li>" for li in T["tldr"])
    note = lambda k: f'<div class="note">{T[k]}</div>' if T.get(k) else ""

    css = (Path(__file__).resolve().parent / "report.css").read_text()
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<h1>{T['title']}</h1>
<div class="sub">Adonis weekly success plan | week of {md(ws + timedelta(days=7))}. Last full week = {lw}. The partial week ({md(ws + timedelta(days=7))} on) is not included. Adonis and Adonis - Robo reported separately; Monday weeks (UTC).{excl_sub}</div>
<div class="tldr"><h3>TL;DR</h3><ul>{tldr}</ul></div>

<h2>Where we are</h2>{where}
<div class="note">Last full week is green if up WoW and above the prior 3-week average, red if down on both, amber if mixed. Adonis is {A['status']}: {A['wow']:+.1f} pts WoW {'but' if A['status'] == 'amber' else 'and'} {'above' if A['cur'] > A['prior3'] else 'below'} its prior 3-week average ({A['prior3']:.1f}%). Robo is {R['status']}: {R['wow']:+.1f} pts WoW {'but' if R['status'] == 'amber' else 'and'} {'above' if R['cur'] > R['prior3'] else 'below'} its prior 3-week average ({R['prior3']:.1f}%).</div>

<h2>What went well / badly by payer ({md(ws)} vs {md(prev)})</h2>{wb}

<h2>To-dos: what we will do</h2>{todos}
{note('todo_note')}

<h2>Weekly scorecard (Monday weeks, newest first)</h2>{score}
<div class="note">Full weeks only.{(' ' + T['score_note']) if T.get('score_note') else ''}{excl_note}</div>

<h2>Top 30 payers by volume, last full week</h2>{pay}
<div class="note">Payer names upper-cased. One row per payer per account.</div>

<h2>Why we moved: last full week ({md(ws)}) vs {md(prev)}</h2>{drv}
{note('drivers_note')}

<h2>Success by script</h2>{scr}
<div class="note">Scripts with 20+ calls last week. Human touch = calls with at least one human attempt.</div>

<h2>Why calls end unsuccessful (last 4 full weeks, {md(four)}-{md(we)})</h2>{causes}
{note('causes_note')}

<h2>Claim not found by payer (last 4 full weeks)</h2>{cnf}
{note('cnf_note')}

<h2>Phone resolution swap list</h2>{swp}
{note('swaps_note')}
</body></html>"""


def to_docx(pdf: Path, out: Path) -> bool:
    """Page-exact DOCX: every PDF page as a full-page 250-dpi image, same page size, no margins."""
    try:
        import docx
        import pymupdf as fitz
        from docx.enum.text import WD_LINE_SPACING
        from docx.shared import Emu, Pt
    except ImportError:
        print("DOCX skipped: run with `uv run --with pymupdf --with python-docx`.", file=sys.stderr)
        return False
    doc_pdf = fitz.open(str(pdf))
    d = docx.Document()
    for p in list(d.paragraphs):
        p._element.getparent().remove(p._element)
    r0 = doc_pdf[0].rect
    s = d.sections[0]
    s.page_width, s.page_height = Emu(int(r0.width * 12700)), Emu(int(r0.height * 12700))
    for m in ("left_margin", "right_margin", "top_margin", "bottom_margin", "header_distance", "footer_distance"):
        setattr(s, m, Emu(0))
    for i, page in enumerate(doc_pdf):
        buf = io.BytesIO(page.get_pixmap(dpi=250).tobytes("png"))
        para = d.add_paragraph()
        pf = para.paragraph_format
        pf.space_before = pf.space_after = Pt(0)
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
        pf.page_break_before = i > 0
        w, h = int(page.rect.width * 12700), int(page.rect.height * 12700)
        para.add_run().add_picture(buf, width=Emu(w - 12700), height=Emu(h - 25400))  # a hair smaller: no spill page
    d.save(str(out))
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--out", default=str(Path.home() / "Downloads"))
    ap.add_argument("--workdir", help="where report.html goes (default /tmp/adonis-report-<week>)")
    ap.add_argument("--metrics-only", action="store_true")
    a = ap.parse_args()

    D = json.loads(Path(a.data).read_text())
    M = metrics(D)
    for acct, m in M["acct"].items():
        print(f"{acct}: {m['cur']:.2f}% on {m['calls']:,} ({m['wow']:+.2f} WoW) | prior3 {m['prior3']:.1f} | roll3 {m['roll3']:.1f} | "
              f"4wk {m['r4']:.1f}% on {m['t4']:,} | 13wk {m['lo']:.1f}-{m['hi']:.1f} | gap90 {m['gap']:.1f} | {m['status']}")
    if a.metrics_only:
        return

    rd = date.fromisoformat(D["report_date"])
    stem = f"Adonis Weekly Report {rd.month}:{rd.day}"
    out = Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    work = Path(a.workdir) if a.workdir else Path(f"/tmp/adonis-report-{D['week_start'].replace('-', '')}")
    work.mkdir(parents=True, exist_ok=True)
    html_path = work / "report.html"
    html_path.write_text(build_html(D, M))
    pdf = out / f"{stem}.pdf"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                    html_path.as_uri()], capture_output=True, check=False)
    if not pdf.exists() or pdf.stat().st_size == 0:
        raise SystemExit(f"Chrome did not write {pdf}. Is Google Chrome installed at {CHROME}?")
    print("PDF ", pdf)
    docx_path = out / f"{stem}.docx"
    if to_docx(pdf, docx_path):
        print("DOCX", docx_path)
    print("HTML", html_path)


if __name__ == "__main__":
    main()
