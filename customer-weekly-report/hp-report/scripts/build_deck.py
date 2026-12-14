"""Build "Payer Performance MM_DD_YY.pptx" for Health Prime from the workdir.

Usage: uv run --with python-pptx --with matplotlib python build_deck.py WORKDIR --out DIR

Starts from assets/template_deck.pptx (the 12/01 deck) so fonts, colours and layout match. Unadjusted basis (all payers,
numbers as sent), compared with the prior 3 weeks combined. Numbers come from results.json and the action CSVs; the
narrative comes from text.json["deck"] (references/text-schema.md). Code copied from hpi-report-1207/build_deck.py.
"""
from __future__ import annotations

import argparse
import collections
import copy
import csv
import datetime as dt
import io
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.opc.packuri import PackURI  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402
from pptx.util import Emu, Pt  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hp_common import SKILL, family, load_json, long_date, week_label  # noqa: E402

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
RED = RGBColor(0xB4, 0x46, 0x2F)
SHORT = {"UnitedHealthcare (incl. AARP, UBH, UMR)": "UnitedHealthcare*", "Anthem / Blue Cross of California": "Anthem / Blue Cross of CA",
         "Blue Shield of California": "Blue Shield of CA"}
GROUP_KEYS = ["NO_REP", "WRONG_DEPT", "MISSING", "INCORRECT", "NUM_HP", "NUM_SD", "REFUSED", "OTHER"]
BULLET_LABEL = {"NO_REP": "Phone menus (IVR)", "WRONG_DEPT": "Wrong department / routing", "MISSING": "Missing fields",
                "INCORRECT": "Field mismatches", "NUM_HP": "Wrong numbers Health Prime sent", "NUM_SD": "SuperDial directory numbers",
                "REFUSED": "Rep ended call or refused", "OTHER": "Other failures"}


def sn(k: str) -> str:
    return SHORT.get(k, k)


def pp(x: float) -> str:
    return f"{x:.1f}%"


def delta(x) -> str:
    return "—" if x is None else ("0.0" if abs(x) < 0.05 else f"{x:+.1f}".replace("-", "−"))


def fmt_num(ph: str) -> str:
    return f"{ph} (not a valid number)" if ph.startswith("1") or len(ph) != 10 else f"{ph[:3]}-{ph[3:6]}-{ph[6:]}"


def range_long(a: str, b: str, year: bool) -> str:
    """'2026-11-30','2026-12-04' -> 'November 30 – December 4' ('November 9 – 23' within one month)."""
    x, y = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    right = f"{y.day}" if x.month == y.month else long_date(b)
    return f"{long_date(a)} – {right}" + (f", {y.year}" if year else "")


# ---------------- pptx helpers (verbatim from the 12/07 builder) ----------------
def shape(slide, name_suffix: str):
    return next(s for s in slide.shapes if s.name.endswith(name_suffix))


def set_paras(shp, spec: list) -> None:
    """spec: list of (template paragraph index, [run texts]). Each new paragraph copies the template paragraph's formatting;
    run i copies template run i (or the last run when the spec has more runs)."""
    tb = shp.text_frame._txBody
    tpl = [copy.deepcopy(p._p) for p in shp.text_frame.paragraphs]
    for p in list(tb.iterchildren(A + "p")):
        tb.remove(p)
    for idx, runs in spec:
        p = copy.deepcopy(tpl[idx])
        rs = p.findall(A + "r")
        for r in rs[len(runs):]:
            p.remove(r)
        rs = rs[:len(runs)]
        while len(rs) < len(runs):
            nr = copy.deepcopy(rs[-1])
            rs[-1].addnext(nr)
            rs.append(nr)
        for r, t in zip(rs, runs):
            r.find(A + "t").text = t
        tb.append(p)


def set_cell(cell, text: str, color=None) -> None:
    p = cell.text_frame.paragraphs[0]
    runs = p.runs
    if not runs:
        p.add_run()
        runs = p.runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    for extra in cell.text_frame.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    if color is not None:
        runs[0].font.color.rgb = color


def set_rows(tbl, n_rows: int, tpl_idx: int) -> None:
    """Grow or shrink the table to n_rows body rows (after the header), cloning body row tpl_idx."""
    tr = tbl._tbl.tr_lst
    while len(tbl._tbl.tr_lst) - 1 > n_rows:
        tbl._tbl.remove(tbl._tbl.tr_lst[-1])
    while len(tbl._tbl.tr_lst) - 1 < n_rows:
        tbl._tbl.append(copy.deepcopy(tr[tpl_idx]))


def page_no(slide, n: int) -> None:
    for s in slide.shapes:
        if s.has_text_frame and s.text_frame.text.strip().isdigit() and s.top > 4700000:
            set_paras(s, [(0, [str(n)])])


def duplicate(prs, src_slide):
    new = prs.slides.add_slide(src_slide.slide_layout)
    for s in list(new.shapes):
        s._element.getparent().remove(s._element)
    for el in src_slide.shapes._spTree.iterchildren():
        if el.tag.endswith("}nvGrpSpPr") or el.tag.endswith("}grpSpPr"):
            continue
        new.shapes._spTree.append(copy.deepcopy(el))
    return new


def move_last_to(prs, pos: int) -> None:
    lst = prs.slides._sldIdLst
    ids = list(lst)
    lst.remove(ids[-1])
    lst.insert(pos, ids[-1])


class Deck:
    """Fills the template deck for one week. Each slide method mirrors one block of the 12/07 builder."""

    def __init__(self, wd: Path) -> None:
        self.wd = wd
        self.P, self.D = load_json(wd / "params.json"), load_json(wd / "results.json")
        self.T, self.cfg = load_json(wd / "text.json")["deck"], load_json(SKILL / "config.json")
        D, weeks = self.D, self.P["weeks"]
        self.weeks, self.cur, self.p3 = weeks, weeks[-1], weeks[:-1]
        self.G = dict(zip(GROUP_KEYS, D["group_order"]))
        W = self.W = D["weeks"]
        self.cur_n, self.cur_s, self.cur_f, self.cur_rate = W[self.cur]["closed"], W[self.cur]["success"], W[self.cur]["failure"], W[self.cur]["rate"]
        self.p3_n = sum(W[w]["closed"] for w in self.p3)
        self.p3_rate = 100 * sum(W[w]["success"] for w in self.p3) / self.p3_n
        self.g_cur = D["groups"][self.cur]
        self.g_p3 = {g: sum(D["groups"][w][g] for w in self.p3) for g in D["group_order"]}
        g = self.gk
        self.sd_side = g("NO_REP") + g("WRONG_DEPT") + g("REFUSED") + g("NUM_SD")
        self.hp_side = g("MISSING") + g("NUM_HP")
        self.other_side = self.cur_f - self.sd_side - self.hp_side
        self.FS = {k: dict(v, g=collections.Counter(v["g"])) for k, v in D["families"].items()}
        mn = self.cfg["deck_min_claims"]
        table = sorted((dict(x, name=k) for k, x in self.FS.items() if x["n"] >= mn), key=lambda x: -x["rate"])
        self.hi, self.lo = [x for x in table if x["rate"] >= 75], [x for x in table if x["rate"] < 75]
        self.excl = self.cfg["excluded_groups_in_deck"]
        self.excl_n = sum(self.FS[k]["n"] for k in self.excl if k in self.FS)
        self.excl_s = sum(self.FS[k]["s"] for k in self.excl if k in self.FS)
        wrong = list(csv.DictReader(open(wd / "HPI_action_wrong_or_dead_numbers.csv")))
        self.new_w = [r for r in wrong if r["status"] == "new this week"]
        self.old_w = [r for r in wrong if r["status"] != "new this week"]
        self.new_fails = sum(int(r["wrong_number_fails"]) for r in self.new_w)
        self.old_fails = sum(int(r["wrong_number_fails"]) for r in self.old_w)
        due = [d for d, x in D["daily"].items() if d >= self.cur and x["success"] + x["failure"] > 0]
        self.DATE = range_long(self.cur, max(due), True)
        self.WK = range_long(self.cur, max(due), False)
        self.vs = f"Week of {long_date(self.cur)} compared with the prior 3 weeks ({range_long(self.p3[0], self.p3[-1], False)})"
        self.prs = Presentation(SKILL / "assets" / "template_deck.pptx")
        self.slides = list(self.prs.slides)

    def gk(self, key: str) -> int:
        return self.g_cur[self.G[key]]

    def share(self, key: str) -> float:
        return 100 * self.g_cur[self.G[key]] / self.cur_n

    def share3(self, key: str) -> float:
        return 100 * self.g_p3[self.G[key]] / self.p3_n

    def fam(self, name: str) -> dict:
        if name not in self.FS:
            sys.exit(f"text.json names payer group {name!r}, which has no claims. Groups: {sorted(self.FS)}")
        return self.FS[name]

    def group_line(self, item) -> tuple:
        name, show_n = (item, False) if isinstance(item, str) else item
        x = self.fam(name)
        return (1, [sn(name) + (f" ({x['n']:,})" if show_n else ""), f"   {pp(x['p3'])} to {pp(x['rate'])}"])

    def bullet(self, key: str) -> tuple:
        if key == "success_rate":
            return (1, ["Success rate", f"   {pp(self.p3_rate)} to {pp(self.cur_rate)}"])
        if key.startswith("batch_day:"):
            _, a, b = key.split(":")
            d = self.D["daily"]
            return (1, ["Rate by batch day", f"   {pp(d[a]['rate'])} ({week_label(a)}) to {pp(d[b]['rate'])} ({week_label(b)})"])
        return (1, [BULLET_LABEL[key], f"   {pp(self.share3(key))} to {pp(self.share(key))}"])

    def note_box(self, shp, happening: str, next_step: str, head: str = "WHAT’S HAPPENING") -> None:
        set_paras(shp, [(0, [head]), (1, [happening]), (2, ["NEXT STEP"]), (3, [next_step])])

    def agenda_and_rate(self) -> None:
        s = self.slides[0]
        set_paras(shape(s, "22;p4"), [(0, [self.DATE])])
        set_paras(shape(s, "23;p4"), [(0, [t]) for t in ["Success rate this week", "What went well", "What didn't go well", "Payer performance",
                                                         "Failure reasons by payer", "Better phone numbers", "Next steps"]] + [(4, [""])])
        for para_ in shape(s, "23;p4").text_frame.paragraphs:
            for r_ in para_.runs:
                r_.font.size = Pt(19)
        s = self.slides[1]
        n, d = self.cur_n, self.cur_rate - self.p3_rate
        word = "Up" if d >= 0 else "Down"
        set_paras(shape(s, "34;p5"), [(0, [f"{self.DATE} | {n:,} claims"])])
        set_paras(shape(s, "35;p5"), [
            (0, [pp(self.cur_rate)]), (1, ["successful outcomes this week"]),
            (2, [f"{word} {abs(d):.1f} points from the prior 3-week average of {pp(self.p3_rate)}, on {n / (self.p3_n / 3):.1f} times the volume. "
                 f"{self.cur_s:,} of {n:,} claims."]),
            (3, [f"{self.cur_f:,} UNSUCCESSFUL CLAIMS"]),
            (4, [f"{self.sd_side:,}", "  SuperDial side (phone menus, routing, calls)"]),
            (5, [f"{self.hp_side:,}", "  missing fields and phone numbers to update"]),
            (6, [f"{self.other_side:,}", "  other, incl. field mismatches we review"])])
        tbl = next(x for x in s.shapes if x.has_table).table
        notes = self.T.get("week_notes", {})
        for i, w in enumerate(self.weeks, start=1):
            c = tbl.rows[i].cells
            set_cell(c[0], long_date(w) + (f" {notes[w]}" if w in notes else ""))
            set_cell(c[1], f"{self.W[w]['closed']:,}")
            set_cell(c[2], pp(self.W[w]["rate"]))

    def went_well(self) -> None:
        s, T = self.slides[2], self.T["went_well"]
        op = self.W[self.cur]["open"]
        set_paras(shape(s, "101;p9"), [(0, [self.vs])])
        set_paras(shape(s, "102;p9"), [(0, [f"{self.cur_n:,}"]), (1, ["claims finished,"]), (2, [f"{self.cur_n / (self.p3_n / 3):.1f}× the weekly"]),
                                        (3, [f"average; {op} still open"])])
        set_paras(shape(s, "103;p9"), [(0, [T["headline"]])] + [self.bullet(k) for k in T["bullets"]])
        self.note_box(shape(s, "104;p9"), T["happening"], T["next_step"])
        h = self.fam(T["highlight"]["group"])
        set_paras(shape(s, "106;p9"), [(0, [delta(h["rate"] - h["p3"]).replace("−", "-")])] + [(i + 1, [t]) for i, t in enumerate(T["highlight"]["lines"])])
        set_paras(shape(s, "107;p9"), [(0, [T.get("groups_title", "Payer groups that improved")])] + [self.group_line(x) for x in T["groups"]])
        self.note_box(shape(s, "108;p9"), T["happening2"], T["next_step2"])

    def missed(self) -> None:
        T = self.T["missed"]
        s = duplicate(self.prs, self.slides[2])
        key = T.get("metric", "NO_REP")
        set_paras(shape(s, "99;p9"), [(0, ["MISSES"])])
        set_paras(shape(s, "100;p9"), [(0, ["What didn't go well this week"])])
        set_paras(shape(s, "101;p9"), [(0, [self.vs])])
        d = self.share(key) - self.share3(key)
        set_paras(shape(s, "102;p9"), [(0, [f"{d:+.1f}"]), (1, [f"points: {T.get('metric_label', 'phone-menu')}"]),
                                        (2, [f"failures, {pp(self.share3(key))} to"]), (3, [f"{pp(self.share(key))} of claims"])])
        top = collections.Counter({k: x["g"][self.G[key]] for k, x in self.FS.items()}).most_common(6)
        set_paras(shape(s, "103;p9"), [(0, [f"{T.get('metric_title', 'Phone menus (IVR)')}: {self.gk(key):,} claims"])] + [
            (1, [sn(k) + (" (excluded)" if k in self.excl else ""), f"   {v}"]) for k, v in top])
        self.note_box(shape(s, "104;p9"), T["happening"], T["next_step"])
        h = self.fam(T["highlight"]["group"])
        set_paras(shape(s, "106;p9"), [(0, [delta(h["rate"] - h["p3"]).replace("−", "-")])] + [(i + 1, [t]) for i, t in enumerate(T["highlight"]["lines"])])
        set_paras(shape(s, "107;p9"), [(0, ["Payer groups that fell"])] + [self.group_line(x) for x in T["groups"]] + [
            (1, ["Excluded payers still sent", f"   {self.excl_n} claims, {self.excl_s} completed"])])
        self.note_box(shape(s, "108;p9"), T["happening2"], T["next_step2"])
        for nm in ("102;p9", "106;p9", "99;p9"):
            shape(s, nm).text_frame.paragraphs[0].runs[0].font.color.rgb = RED
        move_last_to(self.prs, 3)
        self.top_metric = top

    def payer_table(self) -> None:
        s, mn = self.slides[3], self.cfg["deck_min_claims"]
        set_paras(shape(s, "47;p6"), [(0, [f"{self.WK} | Payer groups with {mn}+ claims, ranked by success rate | {len(self.lo)} groups below 75% in red"])])
        tl, tr_ = [x for x in s.shapes if x.has_table]
        for t, rows in ((tl.table, self.hi), (tr_.table, self.lo)):
            set_rows(t, len(rows), 1)
            set_cell(t.rows[0].cells[3], "vs prior 3 wks")
            for i, x in enumerate(rows, start=1):
                c = t.rows[i].cells
                set_cell(c[0], sn(x["name"]))
                set_cell(c[1], f"{x['n']:,}")
                set_cell(c[2], pp(x["rate"]))
                set_cell(c[3], delta(None if x["p3"] is None else x["rate"] - x["p3"]))
        note = ("* UnitedHealthcare includes AARP, UBH and UMR. Unadjusted: every payer and number as sent. "
                f"Prior 3 weeks = {week_label(self.p3[0])} – {week_label(self.p3[-1])} combined; — = fewer than 15 claims then.")
        foot = shape(s, "50;p6")
        if foot.text_frame.paragraphs[0].runs:
            set_paras(foot, [(0, [note])])
        else:
            r = foot.text_frame.paragraphs[0].add_run()
            r.text = note
            r.font.size = 114300
            r.font.color.rgb = RGBColor(0x5A, 0x54, 0x78)

    def chart(self) -> None:
        s, G = self.slides[4], self.G
        cats = [("Missing fields", "#1F7A71", (G["MISSING"],)), ("Phone menu", "#2C1A5C", (G["NO_REP"], G["WRONG_DEPT"])),
                ("Field mismatch / other", "#8C86A8", (G["INCORRECT"], G["REFUSED"], G["OTHER"])), ("Phone number", "#7FB8AE", (G["NUM_HP"], G["NUM_SD"]))]
        chart = sorted(self.lo, key=lambda x: x["f"])
        fig, ax = plt.subplots(figsize=(18, 6.62), dpi=100)
        left = [0] * len(chart)
        for label, color, gs in cats:
            vals = [sum(x["g"][g] for g in gs) for x in chart]
            bars = ax.barh(range(len(chart)), vals, left=left, color=color, height=0.62, label=label)
            for b, v in zip(bars, vals):
                if v >= 12:
                    ax.text(b.get_x() + v / 2, b.get_y() + b.get_height() / 2, str(v), ha="center", va="center", color="white", fontsize=13, fontweight="bold")
            left = [a + b for a, b in zip(left, vals)]
        ax.set_yticks(range(len(chart)), [f"{sn(x['name'])} ({x['f']})" for x in chart], fontsize=15, color="#160F4A")
        ax.tick_params(axis="x", labelsize=13, colors="#160F4A")
        ax.tick_params(axis="y", length=0)
        for sp in ("top", "right", "bottom"):
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_color("#160F4A")
        ax.xaxis.grid(True, color="#E4E4E4")
        ax.set_axisbelow(True)
        ax.legend(ncol=4, loc="lower right", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=15, handlelength=1, handleheight=1)
        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png")
        plt.close(fig)
        pic = next(x for x in s.shapes if x.shape_type == 13)
        pic.part.related_part(pic._element.blipFill.blip.rEmbed)._blob = buf.getvalue()
        set_paras(shape(s, "61;p7"), [(0, [f"{sum(x['f'] for x in self.lo):,} unsuccessful claims across the {len(self.lo)} payer groups below 75% "
                                            f"({self.cfg['deck_min_claims']}+ claims), by failure type"])])

    def drop_old_slide6(self) -> None:
        old6, lst = self.slides[5], self.prs.slides._sldIdLst
        for sid in list(lst):
            if self.prs.slides.part.related_part(sid.rId) is old6.part:
                self.prs.part.drop_rel(sid.rId)
                lst.remove(sid)

    def who_fixes(self) -> None:
        s, T, g = self.slides[6], self.T["who_fixes"], self.gk
        set_paras(shape(s, "102;p9"), [(0, [f"{self.sd_side:,}"]), (1, ["unsuccessful claims"]),
                                        (2, [f"SuperDial is fixing ({100 * self.sd_side / self.cur_f:.0f}%)"]), (3, ["phone menus and calls"])])
        set_paras(shape(s, "103;p9"), [(0, ["SuperDial phone menus and calls"]), (1, ["IVR: no path to a rep", f"   {g('NO_REP'):,}"]),
                                        (1, ["Wrong department / routing", f"   {g('WRONG_DEPT'):,}"]), (1, ["Rep ended call or refused", f"   {g('REFUSED'):,}"]),
                                        (1, ["Wrong number in SuperDial's directory", f"   {g('NUM_SD'):,}"])])
        self.note_box(shape(s, "104;p9"), T["superdial"], T["superdial_next"], head="WHAT SUPERDIAL IS DOING")
        set_paras(shape(s, "106;p9"), [(0, [f"{self.hp_side:,}"]), (1, ["unsuccessful claims"]),
                                        (2, [f"Health Prime fixes ({100 * self.hp_side / self.cur_f:.0f}%)"]), (3, ["fields and numbers"])])
        set_paras(shape(s, "107;p9"), [(0, ["Health Prime: fields and numbers"]), (1, ["Missing fields (CSV, by claim)", f"   {g('MISSING'):,}"]),
                                        (1, ["Wrong or dead numbers (next slide)", f"   {g('NUM_HP'):,}"]),
                                        (1, ["Claims from excluded payers", f"   {self.excl_n:,}"])])
        self.note_box(shape(s, "108;p9"), T["health_prime"], T["health_prime_next"])

    def num_list(self, rows: list, k: int) -> str:
        return ", ".join(f"{r['payer_as_sent'].title()} {fmt_num(r['number_sent'])}" + (f" ({r['wrong_number_fails']})" if int(r["wrong_number_fails"]) > 1 else "")
                         for r in rows[:k])

    def wrong_numbers(self) -> None:
        s, T = self.slides[7], self.T["wrong_numbers"]
        nw, ow = self.new_w, self.old_w
        set_paras(shape(s, "119;p10"), [(0, [f"{self.gk('NUM_HP'):,}"]),
                                         (1, [f"claims failed on a wrong or dead number that Health Prime sent: {pp(self.share('NUM_HP'))} of claims, "
                                              f"from {pp(self.share3('NUM_HP'))} over the prior 3 weeks. {self.new_fails} are on {len(nw)} new numbers"])])
        set_paras(shape(s, "120;p10"), [
            (0, [f"New this week: {self.new_fails} claims"]),
            (1, ["Numbers with the most failures: ", f"{sum(int(r['wrong_number_fails']) for r in nw[:6])}"]),
            (2, [self.num_list(nw, 6)]),
            (1, ["Other new numbers: ", f"{sum(int(r['wrong_number_fails']) for r in nw[6:])}"]),
            (2, [f"{max(0, len(nw) - 6)} numbers with one or two failures each. All are in the CSV."])])
        steps = T.get("next_steps", [f"1. Health Prime to correct the {len(nw)} new numbers (list in the CSV)."])
        foot = ["No claim completed on any of these numbers in the last 4 weeks."] + T.get("footnotes", []) + ["Not counted here: numbers that completed other claims."]
        set_paras(shape(s, "121;p10"), [(0, [f"ALREADY FLAGGED, STILL SENT: {self.old_fails}"]), (1, [self.num_list(ow, 7) + "."]), (2, ["NEXT STEP"])]
                  + [(min(3 + i, 4), [t]) for i, t in enumerate(steps)] + [(5, ["FOOTNOTES"])] + [(min(6 + i, 8), [t]) for i, t in enumerate(foot)])

    def next_steps(self) -> None:
        s, T = self.slides[8], self.T["next_steps"]
        set_paras(shape(s, "131;p11"), [(0, [T["title"]])])
        t = next(x for x in s.shapes if x.has_table).table
        for i, (a, b) in T["rows"].items():
            set_cell(t.rows[int(i)].cells[1], a)
            set_cell(t.rows[int(i)].cells[2], b)

    def better_numbers(self) -> None:
        """Copy of the next-steps slide, rebuilt as a 5-column table. Skipped when text.json has no better_numbers rows."""
        B = self.T.get("better_numbers")
        if not B or not B.get("rows"):
            return
        s = duplicate(self.prs, self.slides[8])
        set_paras(shape(s, "129;p11"), [(0, ["PHONE NUMBERS"])])
        set_paras(shape(s, "130;p11"), [(0, ["Better numbers we found"])])
        set_paras(shape(s, "131;p11"), [(0, [B.get("subtitle", "Numbers sent or dialed this week where another number completes far more claims (all SuperDial clients, last 60 days)")])])
        gf = next(x for x in s.shapes if x.has_table)
        tbl = gf.table._tbl
        trs = tbl.tr_lst
        hdr, sec_tpl, body_tpl = trs[0], trs[1], trs[2]
        wid = [1737360, 1005840, 1554480, 1874520, 1905000]
        grid = tbl.tblGrid
        gcs = grid.findall(qn("a:gridCol"))
        for gc in gcs:
            grid.remove(gc)
        for w in wid:
            gc = copy.deepcopy(gcs[0])
            gc.set("w", str(w))
            grid.append(gc)

        def mk_row(tpl, picks: list):
            tr = copy.deepcopy(tpl)
            tcs = tr.findall(qn("a:tc"))
            for tc in tcs:
                tr.remove(tc)
            for i in picks:
                tr.append(copy.deepcopy(tcs[i]))
            return tr

        kinds = [(r["section"], None) if "section" in r else (r["payer"], r["cells"]) for r in B["rows"]]
        new_rows = [mk_row(hdr, [1, 1, 1, 1, 1])] + [mk_row(sec_tpl, [0, 1, 1, 1, 1]) if v is None else mk_row(body_tpl, [1, 2, 2, 2, 2]) for _, v in kinds]
        for tr in list(tbl.tr_lst):
            tbl.remove(tr)
        for tr in new_rows:
            tbl.append(tr)
        gf.width = Emu(sum(wid))
        t = gf.table
        for j, h in enumerate(["Payer (as sent)", "This week", "Number sent / dialed", "Better number (all clients)", "Who acts"]):
            set_cell(t.rows[0].cells[j], h)
        for i, (label, vals) in enumerate(kinds, start=1):
            row = t.rows[i]
            row.height = Emu(182880)
            set_cell(row.cells[0], label)
            for j in range(1, 5):
                set_cell(row.cells[j], "" if vals is None else vals[j - 1])
            if vals is None and i > 1:
                row.cells[0].text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor(0x1F, 0x7A, 0x71)
            for c in row.cells:
                for r_ in c.text_frame.paragraphs[0].runs:
                    r_.font.size = Pt(8)
        move_last_to(self.prs, len(list(self.prs.slides._sldIdLst)) - 2)

    def build(self, out: Path) -> Path:
        self.agenda_and_rate()
        self.went_well()
        self.missed()
        self.payer_table()
        self.chart()
        self.drop_old_slide6()
        self.who_fixes()
        self.wrong_numbers()
        self.next_steps()
        self.better_numbers()
        for n, sl in enumerate(self.prs.slides, start=1):
            page_no(sl, n)
            for shp in sl.shapes:  # big numbers with a thousands comma do not fit the 1.33in stat box at 32 pt
                if shp.has_text_frame and shp.width < 1300000 and shp.text_frame.paragraphs[0].runs:
                    r0 = shp.text_frame.paragraphs[0].runs[0]
                    if "," in r0.text and r0.font.size and r0.font.size.pt >= 30:
                        r0.font.size = Pt(24)
        for i_, sl in enumerate(self.prs.slides, start=1):  # dropped + added slides can collide on partname; renumber in order
            sl.part.partname = PackURI(f"/ppt/slides/slide{i_}.xml")
        rd = dt.date.fromisoformat(load_json(self.wd / "text.json").get("report_date", self.P["report_date"]))
        path = out / f"Payer Performance {rd:%m_%d_%y}.pptx"
        self.prs.save(path)
        return path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("--out", default=str(Path.home() / "Downloads"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    d = Deck(Path(a.workdir))
    print("PPTX:", d.build(out))
    print(dict(claims=d.cur_n, rate=round(d.cur_rate, 1), p3=round(d.p3_rate, 1), superdial=d.sd_side, health_prime=d.hp_side, other=d.other_side,
               excluded=(d.excl_n, d.excl_s), new_numbers=(len(d.new_w), d.new_fails), flagged_fails=d.old_fails, high=len(d.hi), low=len(d.lo),
               top_metric=d.top_metric))


if __name__ == "__main__":
    main()
