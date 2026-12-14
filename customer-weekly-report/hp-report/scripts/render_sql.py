"""Render the Health Prime report SQL for one batch due-date week.

Usage:
  python3 render_sql.py [--week YYYY-MM-DD] [--workdir DIR] [--buckets buckets.json]

--week      any date in the due-date week (snaps to its Monday). Default: the last full Monday-Sunday week.
--buckets   JSON list of [bucket name, BigQuery regex on lower(payer name)]. Renders q_xclient.sql as well.
Writes q_base.sql, q_missing.sql, q_payer_hist.sql (and q_xclient.sql) plus params.json to the workdir.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hp_common import HP_CUSTOMER_ID  # noqa: E402


def week_params(week: str | None, today: dt.date) -> dict:
    last_full = today - dt.timedelta(days=today.weekday() + 7)
    start = last_full if week is None else dt.date.fromisoformat(week) - dt.timedelta(days=dt.date.fromisoformat(week).weekday())
    end = start + dt.timedelta(days=6)
    if end >= today:
        sys.exit(f"Week {start} ends {end}, which is not over yet. Use a finished week (latest: {last_full}).")
    d = lambda x: x.isoformat()  # noqa: E731
    report = end + dt.timedelta(days=1)
    return dict(cid=HP_CUSTOMER_ID, week_start=d(start), week_end=d(end), four_start=d(start - dt.timedelta(days=21)),
                prior4_start=d(start - dt.timedelta(days=28)), prior_end=d(start - dt.timedelta(days=1)),
                weeks=[d(start - dt.timedelta(days=7 * k)) for k in (3, 2, 1, 0)], report_date=d(report))


def bucket_case(buckets: list) -> str:
    lines = []
    for name, pat in buckets:
        if "'" in name or "'" in pat:
            sys.exit(f"Quote in bucket {name!r}; remove it.")
        lines.append(f"      when regexp_contains(lower(c.inputs_payerName), r'{pat}') then '{name}'")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--week")
    ap.add_argument("--workdir")
    ap.add_argument("--buckets")
    a = ap.parse_args()
    p = week_params(a.week, dt.date.today())
    wd = Path(a.workdir or f"/tmp/hp-report-{p['week_start'].replace('-', '')}")
    wd.mkdir(parents=True, exist_ok=True)
    p["bucket_case"] = bucket_case(json.loads(Path(a.buckets).read_text())) if a.buckets else ""
    sql = (HERE / "queries.sql").read_text()
    parts = re.split(r"^-- @query (\w+)\s*$", sql, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        if name == "xclient" and not a.buckets:
            continue
        (wd / f"q_{name}.sql").write_text(body.strip().format(**p) + "\n")
    (wd / "params.json").write_text(json.dumps({k: v for k, v in p.items() if k != "bucket_case"}, indent=1))
    print(json.dumps({k: v for k, v in p.items() if k != "bucket_case"}, indent=1))
    print("workdir:", wd)


if __name__ == "__main__":
    main()
