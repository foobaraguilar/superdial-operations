"""Turn saved Hex responses (q_base.json, q_missing.json, q_payer_hist.json, q_xclient.json) into the psv/json inputs.

Each JSON file is either the raw get_cell_output response or a plain list of row dicts. Chunked queries return
rows {chunk, psv}; xclient returns plain rows. Stops if Hex says the output was truncated.

Usage: python3 assemble_psv.py WORKDIR
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def rows_of(path: Path) -> list:
    d = json.loads(path.read_text())
    if isinstance(d, list) and d and isinstance(d[0], dict) and "text" in d[0]:  # MCP content wrapper
        d = json.loads(d[0]["text"])
    if isinstance(d, dict):
        res = d.get("result", d)
        if res.get("truncated"):
            sys.exit(f"{path.name}: Hex truncated the output ({res.get('rowsReturned')} of {res.get('totalRows')} rows). "
                     "Make the chunks bigger or split the query.")
        d = res["rows"]
    return d


def main() -> None:
    wd = Path(sys.argv[1])
    for name, out in (("base", "base.psv"), ("missing", "missing_claims.psv"), ("payer_hist", "payer_hist.psv")):
        src = wd / f"q_{name}.json"
        if not src.exists():
            if name == "missing":
                (wd / out).write_text("")
                print(f"{out}: no file, written empty (no missing-input failures)")
                continue
            sys.exit(f"missing {src}")
        rows = sorted(rows_of(src), key=lambda r: int(float(r["chunk"])))
        chunks = [str(r["psv"]) for r in rows]
        expect = list(range(len(chunks)))
        got = [int(float(r["chunk"])) for r in rows]
        if got != expect:
            sys.exit(f"{src.name}: chunks {got} are not 0..{len(chunks) - 1}; a chunk is missing")
        text = "\n".join(c.replace("\r", " ") for c in chunks)
        (wd / out).write_text(text)
        print(f"{out}: {len(text.splitlines())} lines from {len(chunks)} chunks")
    x = wd / "q_xclient.json"
    if x.exists():
        (wd / "xclient.json").write_text(json.dumps(rows_of(x), indent=1))
        print("xclient.json written")


if __name__ == "__main__":
    main()
