# text.json schema

All narrative for one week. Numbers in tables are computed; only the strings below are written by hand.
HTML is allowed in the summary fields (`<b>`, `<span class='mono'>`). Deck fields are plain text.
Full example: `example_2026-12-07.json`.

## Top level

| Field | Required | Used in | Meaning |
| --- | --- | --- | --- |
| `report_date` | no | PDF subtitle, deck file name | `YYYY-MM-DD`. Default `params.report_date` (Monday after the week). |
| `tldr` | yes | PDF page 1 box | One paragraph, starts with `<b>TL;DR: …</b>`. |
| `sd_note` | no | PDF, end of "What SuperDial is fixing" | One extra sentence (e.g. a routing change in flight). |
| `why` | no | PDF page 4 | The "why the rate moved" page. Omit to drop the page. |
| `deck` | yes | deck | See below. |

## `why`

| Field | Meaning |
| --- | --- |
| `heading` | e.g. `Why success fell from last week (70.2% to 65.3%)` |
| `box` | 2–4 sentences. First sentence = the answer. |
| `mix_rows` | Left table. Each `{label, claims, rate, cls?, kind?}`. `cls` = `good`/`bad`/omit. `kind` = `row` (default), `sub` (indented detail), `total`. Strings, already formatted (`"7,909"`, `"70.9%"`). |
| `meaning` | 2–4 bullets for "What this means". |
| `payers_heading` | Heading over the payer table. |
| `payers_intro` | One line: what "better number" means. |
| `payers` | Rows of 7 strings: payer, claims, success (`"12%"`, colour is automatic), main failure, number dialed (completed), better number (all clients), who acts. |
| `total` | `[claims, success, note]` for the total row. |
| `outro` | Expected gain if the fixes land, what else is needed, what you did not verify. |

## `deck`

| Field | Slide | Meaning |
| --- | --- | --- |
| `week_notes` | 2 | `{week_start: "(Thanksgiving)"}` suffixes for the weeks table. |
| `went_well.headline` | 3 | Title of the left list. |
| `went_well.bullets` | 3 | Keys: `success_rate`, `batch_day:YYYY-MM-DD:YYYY-MM-DD`, or a group key `NO_REP WRONG_DEPT MISSING INCORRECT NUM_HP NUM_SD REFUSED OTHER` (shows share prior 3 wks → this week). Pick only ones that improved. Max 6. |
| `went_well.happening`, `next_step` | 3 | Top-right box. ~2 sentences / 1 sentence. |
| `went_well.highlight` | 3 | `{group, lines}`. The delta is computed; `lines` = 3 short lines (~16 chars) under it. |
| `went_well.groups` | 3 | Payer groups that improved. A name, or `[name, true]` to show its claim count. Max 6. |
| `went_well.happening2`, `next_step2` | 3 | Bottom-right box. |
| `missed.metric` | 4 | Group key for the big number (default `NO_REP`). `metric_label` (e.g. `phone-menu`) and `metric_title` (e.g. `Phone menus (IVR)`) go with it. Top 6 groups by that failure are computed. |
| `missed.happening`, `next_step`, `highlight`, `groups`, `happening2`, `next_step2` | 4 | Same as went_well, for groups that fell. An "Excluded payers still sent" line is added automatically. |
| `who_fixes.superdial`, `superdial_next` | 7 | What SuperDial is doing about menus/routing/refusals. |
| `who_fixes.health_prime`, `health_prime_next` | 7 | Missing fields, wrong numbers, excluded payers. |
| `wrong_numbers.next_steps` | 8 | 1–2 numbered lines. |
| `wrong_numbers.footnotes` | 8 | 0–1 extra footnote between the two fixed ones. |
| `next_steps.title` | 10 | One-line summary. |
| `next_steps.rows` | 10 | `{"2","3","4"}` = SuperDial rows 1–3, `{"6","7","8","9"}` = Health Prime rows 4–7. Each `[action, impact this week]`. All 7 are required by the template. |
| `better_numbers.rows` | 9 | `{section}` header rows and `{payer, cells: [this week, number sent/dialed, better number, who acts]}`. Omit or empty to drop the slide. `subtitle` optional. |
