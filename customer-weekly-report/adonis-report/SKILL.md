---
name: adonis-report
description: Build the Adonis weekly success report (Adonis + Adonis - Robo) for the last full Monday-Sunday week and save it to ~/Downloads as both a PDF and a page-exact DOCX ("Adonis Weekly Report M:D"). Pulls the numbers from BigQuery through Hex, writes the TL;DR, drivers, went well/badly, to-dos and swap list, and renders the same layout as the 12/10 report. Use when asked for "/adonis-report", "the Adonis weekly report", "Adonis weekly success plan", or "build this week's Adonis PDF".
---

# Adonis weekly report

Build the Adonis weekly report for one full week and save it to `~/Downloads` as a PDF and a DOCX.
The DOCX is a page-exact copy of the PDF, one full-page image per page. It is not editable.

## Arguments

| Argument | Default | Meaning |
| --- | --- | --- |
| `--week YYYY-MM-DD` | last full week | Any date in the week to report. It snaps to that Monday. A week that is not finished is rejected. |
| `--exclude-batches ID,ID` | none extra | Batch IDs to leave out, added to the standing exclusions. |
| `--no-default-exclusions` | off | Drop the standing exclusions. |
| `--out DIR` | `~/Downloads` | Where the PDF and DOCX go. |

Standing exclusions (user decision, 2026-12-10): `0HlRTlFgdnHMuTN7d1ii` and `4YxMlZ1dfbPEzi3s4R0Y`.
They live in `DEFAULT_EXCLUDED` in `scripts/render_sql.py`.

## Rules that do not change

- **Full weeks only.** Monday-Sunday by `calls.completedAt`, UTC. Never put a partial week in a table.
- **Success = Customer Health logic.** Completed calls. A call succeeds if any attempt is `Success`. Cancelled and paused batches are left out. `queries.sql` already does this.
- Report **Adonis** (`04cUJE4kOKYmTRqYTOGB`) and **Adonis - Robo** (`opJOtSzs630NfDFLx6Q2`) separately.
- Keep the layout. The section order and style are fixed in `build_report.py` and `report.css`.
- **4-5 to-dos only.** Each to-do has a number, an owner, a "when" and an expected gain.
- Keep the phone swap list. It is the "better numbers we found" table.
- Adonis owns its aliases. Never ask Adonis to add or rename an alias.
- No PHI anywhere in the report: no member IDs, patient names or claim numbers. Payer phone numbers, payer names, TINs of billing facilities and counts are fine.

## Workflow

### 1. Render the SQL

```bash
python3 .claude/skills/adonis-report/scripts/render_sql.py [--week ...] [--exclude-batches ...]
```

This writes `/tmp/adonis-report-<YYYYMMDD>/q1_weekly.sql … q7_swaps.sql` and `params.json`.
Read `params.json` for the week labels.

### 2. Run the queries

Use Hex. Local `gcloud` credentials are usually expired. Do not ask the user to log in.

1. `create_agent_run`, then find the Hex project **"Adonis Weekly Success Plan"** with `search_projects`.
2. Create one scratch SQL cell per query on BigQuery connection `0198ed6f-ed7d-7005-82bf-204c2c4a0945`.
   Label each cell `zz-adonis-report <query>`.
3. Run each cell. Poll `get_cell_output`.
4. Save each raw response to `/tmp/adonis-report-<YYYYMMDD>/<query>.json`. A large response is saved to a
   tool-results file; copy that file.
5. Delete the scratch cells when the report is done.

Each query is aggregated to fit the 50-row Hex preview. If a response says `truncated: true`, tighten
the query. Do not report partial data.

### 3. Assemble the numbers

```bash
python3 .claude/skills/adonis-report/scripts/assemble_data.py /tmp/adonis-report-<YYYYMMDD>
```

This writes `data.json` with every numeric section filled in, and prints driver candidates per payer
(rate effect + mix effect, in points of WoW).

Then get the derived numbers:

```bash
python3 .claude/skills/adonis-report/scripts/build_report.py /tmp/adonis-report-<YYYYMMDD>/data.json --metrics-only
```

### 4. Find the "why"

Do this before you write any text. Use the driver candidates, `q6_payer_causes` and `q7_swaps`.
For each large mover, find the cause: a line, a script, a failure reason, or a mix change.
Run follow-up scratch queries when the cause is not clear. Examples are a line drill or an input drill
by facility or TIN.

Check last week's to-dos. Find each old line in `q7`, or query it. A line with 0 calls means the swap
is done.

Read recent memory for Adonis context: open swaps, test files, and payer changes such as the Aetna
888-632-3862 virtual assistant.

### 5. Write the text

Fill `text`, `drivers`, `cause_actions` and the `excluded_batches[].note` fields in `data.json`.
Follow `references/writing-guide.md`. The field-by-field schema is in `references/data-schema.md`.
`references/example_2026-12-10.json` is a complete example that reproduces the 12/10 report exactly.

### 6. Render

```bash
cd .claude/skills/adonis-report/scripts
uv run --with pymupdf --with python-docx python build_report.py /tmp/adonis-report-<YYYYMMDD>/data.json [--out DIR]
```

This writes `~/Downloads/Adonis Weekly Report M:D.pdf` and `.docx`. `M:D` is `report_date`, the day
the report is built. Chrome headless prints the PDF.

### 7. Check and report

1. Open page 1 of the PDF with `qlmanage -t -s 900 -o /tmp/ql <pdf>` and read the image.
   Check the chips, the tables and the page breaks.
2. Make sure every to-do has a number and an owner.
3. The final message is short:
   - the two file paths
   - Adonis and Robo success, WoW change and status color
   - the top 2 reasons
   - anything you did not verify

Save a short project memory for the week: the headline numbers, the main drivers and any open to-dos.

## Files

| File | Purpose |
| --- | --- |
| `scripts/queries.sql` | Templated base CTE and the 7 queries |
| `scripts/render_sql.py` | Fills dates and exclusions; writes one file per query |
| `scripts/assemble_data.py` | Query outputs → `data.json` numbers; driver candidates |
| `scripts/build_report.py` | `data.json` → HTML → PDF (Chrome) → page-exact DOCX |
| `scripts/report.css` | Report style |
| `references/data-schema.md` | Every `data.json` field and its source |
| `references/writing-guide.md` | How to write the TL;DR, drivers, to-dos and notes |
| `references/example_2026-12-10.json` | Full example (week of 11/30) |

## Known limits

- The DOCX is images. For an editable file, send the HTML (`/tmp/adonis-report-<YYYYMMDD>/report.html`).
- Payer names are matched exactly after `UPPER(TRIM())`. One payer can appear under several names.
- `q7` picks the best line for a payer across all non-test clients. It does not prove that the line handles claim status. Say so in the swaps note.
