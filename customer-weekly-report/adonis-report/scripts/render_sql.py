#!/usr/bin/env python3
"""Fill the Adonis report SQL for one week and write one ready-to-run file per query.

Usage:
  render_sql.py [--week YYYY-MM-DD] [--exclude-batches ID,ID] [--no-default-exclusions] [--workdir DIR]

--week is any date in the report week; it snaps to that week's Monday. Default: the last full
Monday-Sunday week before today (UTC). Writes <workdir>/<query>.sql and <workdir>/params.json.
"""
import argparse
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Standing exclusions (user decision 2026-12-10): these batches "shouldn't be there".
DEFAULT_EXCLUDED = ["0HlRTlFgdnHMuTN7d1ii", "4YxMlZ1dfbPEzi3s4R0Y"]


def last_full_week_monday(today: date) -> date:
    return today - timedelta(days=today.weekday() + 7)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--week")
    ap.add_argument("--exclude-batches", default="")
    ap.add_argument("--no-default-exclusions", action="store_true")
    ap.add_argument("--workdir")
    a = ap.parse_args()

    today = datetime.now(timezone.utc).date()
    if a.week:
        d = date.fromisoformat(a.week)
        ws = d - timedelta(days=d.weekday())
    else:
        ws = last_full_week_monday(today)
    if ws + timedelta(days=7) > today:
        raise SystemExit(f"Week of {ws} is not finished yet. The report uses full weeks only.")

    excluded = [] if a.no_default_exclusions else list(DEFAULT_EXCLUDED)
    excluded += [b.strip() for b in a.exclude_batches.split(",") if b.strip() and b.strip() not in excluded]
    for b in excluded:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", b):
            raise SystemExit(f"Bad batch ID: {b!r}")

    we = ws + timedelta(days=7)
    p = {
        "week_start": ws, "week_end": we,
        "prev_week": ws - timedelta(days=7), "prev2_week": ws - timedelta(days=14),
        "four_wk_start": ws - timedelta(days=21), "prior4_start": ws - timedelta(days=28),
        "hist_start": ws - timedelta(weeks=13), "swap_start": we - timedelta(days=60),
    }
    p = {k: v.isoformat() for k, v in p.items()}
    p["excluded"] = ", ".join(f"'{b}'" for b in excluded) or "''"

    text = (HERE / "queries.sql").read_text()
    parts = re.split(r"^-- @(\w+)(?: (\w+))?\s*$", text, flags=re.M)
    base, queries = None, {}
    for i in range(1, len(parts), 3):
        kind, name, body = parts[i], parts[i + 1], parts[i + 2]
        if kind == "base":
            base = body.strip()
        elif kind == "query":
            queries[name] = body.strip()

    wd = Path(a.workdir) if a.workdir else Path(f"/tmp/adonis-report-{ws:%Y%m%d}")
    wd.mkdir(parents=True, exist_ok=True)
    for name, body in queries.items():
        sql = (base + "\n" + body).format(**p)
        (wd / f"{name}.sql").write_text(sql + "\n")

    params = {k: v for k, v in p.items() if k != "excluded"} | {"excluded_batches": excluded, "workdir": str(wd)}
    (wd / "params.json").write_text(json.dumps(params, indent=2))
    print(json.dumps(params, indent=2))
    print("queries:", ", ".join(f"{n}.sql" for n in queries))


if __name__ == "__main__":
    main()
