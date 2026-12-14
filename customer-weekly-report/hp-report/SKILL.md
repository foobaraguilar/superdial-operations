---
name: hp-report
description: Build the Health Prime weekly review for the last full batch due-date week and save it to ~/Downloads/hpi-report-MMDD/ — the summary PDF ("Health_Prime_Summary_<dates>.pdf"), the "Payer Performance MM_DD_YY.pptx" deck, and the three action CSVs (missing inputs, missing inputs by claim, wrong/dead numbers). Pulls the numbers from BigQuery through Hex, writes the TL;DR, the "why the rate moved" page, went well / didn't go well, who fixes what, better numbers and next steps, and renders the same layout as the 12/07 report. Use when asked for "/hp-report", "the Health Prime weekly report", "HPI weekly review", "Health Prime deck", or "Payer Performance deck".
---

# Health Prime weekly report

Build the Health Prime (HPI, `fm39SHUS9EV8Rgt4fWfK`) weekly review for one batch due-date week. Output goes to
`~/Downloads/hpi-report-MMDD/` (MMDD = the Monday after the week):

- `Health_Prime_Summary_<Mon D>-<D>_<YYYY>.pdf` — 4-page summary, **adjusted** basis
- `Payer Performance MM_DD_YY.pptx` — 10-slide deck, **unadjusted** basis
- `HPI_action_missing_inputs.csv`, `HPI_action_missing_inputs_by_claim.csv`, `HPI_action_wrong_or_dead_numbers.csv`

## Arguments

| Argument | Default | Meaning |
| --- | --- | --- |
| `--week YYYY-MM-DD` | last full week | Any date in the due-date week. Snaps to that Monday. An unfinished week is rejected. |
| `--out DIR` | `~/Downloads/hpi-report-MMDD` | Where the PDF, deck and CSVs go. |
| `--prev-dir DIR` | newest other `~/Downloads/hpi-report-*` | Last week's folder. Its wrong-number CSV marks numbers "already flagged". |

Standing settings live in `config.json` (see `references/config.md`): payers Health Prime asked us to exclude,
the flagged number swaps, always-flagged numbers, and known dead/wrong number labels. Change them only when the
user or Health Prime changes the decision. Tell the user when you change one.

## Rules that do not change

- **Week = batch due date, ET, Monday–Sunday.** A claim counts in the week its batch was due. The last completed
  attempt decides it. Open claims are not in the rate. Voicemail counts as success (Health Prime's rule).
  Cancelled batches and calls are left out. `queries.sql` does all of this.
- **Compare with the prior 3 weeks combined**, not just last week. Mention last week only to explain a jump.
- **PDF = adjusted** (excluded payers out, flagged numbers at the replacement rate), with unadjusted shown next to it.
  **Deck = unadjusted** (every payer and number as sent).
- **Always include "Better numbers we found"** whenever a number sent or dialed has a better-completing
  alternative (user rule). Use the cross-client query.
- Failure ownership comes from `hp_common.classify`. Do not re-label groups by hand.
- **No PHI.** The CSVs carry opaque call/batch IDs, payer names and payer phone numbers only. Never put member IDs,
  patient names, DOBs or claim numbers in any output.

## Workflow

### 1. Render the SQL

```bash
python3 .claude/skills/hp-report/scripts/render_sql.py [--week YYYY-MM-DD]
```

Writes `/tmp/hp-report-<YYYYMMDD>/q_base.sql`, `q_missing.sql`, `q_payer_hist.sql` and `params.json`.

### 2. Run the queries in Hex

Local `gcloud` credentials are usually expired. Do not ask the user to log in.

1. `create_agent_run`. Use the scratch project `01a1f502-2d4d-7342-9e59-892b821f2a75` (named "EnableComp-expansion…" in Hex; the Health Prime cells live there) and the
   BigQuery connection `0198ed6f-ed7d-7005-82bf-204c2c4a0945`.
2. One SQL cell per query, labelled `zz-hp-report <query>`. Run it. Poll `get_cell_output`.
3. Save each raw response as `/tmp/hp-report-<YYYYMMDD>/q_<query>.json`. A large response goes to a tool-results
   file; copy that file. The queries are chunked (`chunk`, `psv`) so they fit the 50-row preview.
4. Then:

```bash
python3 .claude/skills/hp-report/scripts/assemble_psv.py /tmp/hp-report-<YYYYMMDD>
```

It stops if a response is truncated or a chunk is missing. Do not build on partial data.

### 3. Analyze

```bash
python3 .claude/skills/hp-report/scripts/analyze.py /tmp/hp-report-<YYYYMMDD> [--prev-dir DIR]
python3 .claude/skills/hp-report/scripts/build_summary.py /tmp/hp-report-<YYYYMMDD> --metrics-only
```

`analyze.py` writes `results.json` and the three CSVs into the workdir and prints the brief: weeks, batch days,
failure-group shares, payer groups vs the prior 3 weeks, what-if, and the payer mix (known / rare / never sent).
`--metrics-only` prints the adjusted numbers the TL;DR quotes.

### 4. Find the why

Do this before you write any text.

- Big movers: payer groups with the largest point change × claims. For each one, find the failure group behind it
  (the brief prints the top two) and the number(s) dialed.
- Mix: compare known payers' rate with last week. If it held, the change is mix (rare/new payers), not performance.
- Weak payers with volume: pick 6–15 low-success payers. Write a buckets file and run the cross-client query:

```bash
echo '[["Sedgwick","sedgwick"],["HMSA","hmsa"]]' > /tmp/hp-report-<YYYYMMDD>/buckets.json
python3 .claude/skills/hp-report/scripts/render_sql.py --week ... --buckets /tmp/hp-report-<YYYYMMDD>/buckets.json
```

  Run `q_xclient.sql` in Hex, save as `q_xclient.json`, re-run `assemble_psv.py`. Read `xclient.json`: a better
  number is one with clearly higher success on enough calls (about 30+), across clients (`s_other/n_other`).
- Last week's open items: check the previous folder's deck next steps and the swaps in `config.json`.
- Read recent Health Prime memories (routing, Anthem CA, UHC 3210, agent quality) for context.

### 5. Write `text.json`

Write `/tmp/hp-report-<YYYYMMDD>/text.json`. Schema: `references/text-schema.md`. Style:
`references/writing-guide.md`. `references/example_2026-12-07.json` is a complete example that reproduces the
12/07 report exactly. Every number in the text must come from the brief, the metrics, or a query you ran.

### 6. Render

```bash
cd .claude/skills/hp-report/scripts
W=/tmp/hp-report-<YYYYMMDD>; OUT=~/Downloads/hpi-report-<MMDD>
python3 build_summary.py $W --out $OUT
uv run -q --with python-pptx --with matplotlib python build_deck.py $W --out $OUT
cp $W/HPI_action_*.csv $OUT/
```

### 7. Check and report

1. `qlmanage -t -s 900 -o /tmp/ql <pdf>` and read page 1. Check the tables and page breaks.
2. Dump the deck text (python-pptx) and read each slide for overflow: long text in the 4-line boxes, and the
   better-numbers table (keep it to about 14 rows). Keynote export does not work here, so text is the check.
3. Final message, short: the output folder, success this week vs prior 3 weeks (unadjusted and adjusted),
   the top 2 reasons, the top Health Prime ask, anything you did not verify.
4. Save a short project memory for the week. Delete the `zz-hp-report` Hex cells.

## Files

| File | Purpose |
| --- | --- |
| `config.json` | Standing exclusions, swaps, flagged numbers, number labels |
| `scripts/queries.sql` | base, missing, payer_hist, xclient (templated) |
| `scripts/render_sql.py` | Fills week dates (and xclient buckets); writes one file per query |
| `scripts/assemble_psv.py` | Hex responses → `base.psv`, `missing_claims.psv`, `payer_hist.psv`, `xclient.json` |
| `scripts/hp_common.py` | Failure classification, payer names, payer groups (from the 12/07 scripts) |
| `scripts/analyze.py` | → `results.json`, the 3 CSVs, and the printed brief |
| `scripts/build_summary.py` | → summary PDF (Chrome headless) |
| `scripts/build_deck.py` | → deck, from `assets/template_deck.pptx` |
| `references/text-schema.md` | Every `text.json` field |
| `references/writing-guide.md` | How to write each part |
| `references/config.md` | What each `config.json` setting means |
| `references/example_2026-12-07.json` | Full example (week of 11/30) |

## Reproduction check

Run this after any change to `hp_common.py`, `analyze.py` or a builder. It must print no differences.

```bash
W=/tmp/hpr-check; mkdir -p $W && cp ~/Downloads/hpi-report-1207/{base.psv,missing_claims.psv} $W/
python3 scripts/render_sql.py --week 2026-11-30 --workdir $W >/dev/null
cp references/example_2026-12-07.json $W/text.json
python3 scripts/analyze.py $W --prev-dir ~/Downloads/hpi-report-1202 >/dev/null
for f in HPI_action_wrong_or_dead_numbers.csv HPI_action_missing_inputs.csv HPI_action_missing_inputs_by_claim.csv; do cmp $W/$f ~/Downloads/hpi-report-1207/$f; done
python3 scripts/build_summary.py $W --out $W/out
uv run -q --with python-pptx --with matplotlib python scripts/build_deck.py $W --out $W/out
```

Then compare the PDF text (pymupdf) and the deck text with the 12/07 files in `~/Downloads/hpi-report-1207/`.
Verified 2026-12-11: CSVs byte-identical, PDF text identical, deck shapes/text/fonts identical (chart PNG differs
only in metadata).

## Known limits

- Payer groups come from regex families in `hp_common.FAMILIES`. A new large payer that fits none shows under its
  own name. Add a family only if it groups names that are the same payer.
- The cross-client "better number" does not prove the line gives claim status for this payer's plans. Say
  "SuperDial tests first" unless the number already completes for Health Prime.
- `missing_claims.psv` and `base.psv` must come from the same run. `analyze.py` warns when their counts differ.
