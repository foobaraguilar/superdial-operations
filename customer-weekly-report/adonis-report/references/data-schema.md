# data.json schema

`assemble_data.py` fills every numeric field. You write the fields marked **text**.
All percentages are 0-100. Weeks are ISO dates of the Monday.

| Field | Shape | Source |
| --- | --- | --- |
| `report_date` | `"YYYY-MM-DD"` | Build date. Sets the file name `Adonis Weekly Report M:D`. |
| `week_start` | `"YYYY-MM-DD"` | Monday of the report week (`params.json`). |
| `excluded_batches` | `[{id, note}]` | IDs from `params.json`. **text** `note`: calls and weeks affected, e.g. `"992 calls, weeks 11/23 and 11/30"`. Empty note is fine. |
| `weekly` | `[{wk, adonis_calls, adonis_succ, robo_calls, robo_succ}]` | `q1`, newest first, 14 weeks. `weekly[0].wk` must equal `week_start`. |
| `bot_only` | `{Adonis: [prev, cur], Robo: [prev, cur]}` | `q1.bot_only_success_pct` |
| `human_touch` | same | `q1.human_touch_pct` |
| `succ4` | `{Adonis: n, Robo: n}` | `q3` `_SUCCESS` row, `n4` |
| `causes` | `[{cause, adonis: [n4, n0, n1], robo: [n4, n0, n1]}]` | `q3`. Causes + `succ4` must equal the 4-week calls; the builder warns if not. |
| `cause_actions` | `{cause: "To-do N"}` | **text**. Link each big cause to its to-do. |
| `payers` | `[[acct, payer, n0, sr0, n1, sr1, n2, sr2]]` | `q2`. The top 30 by `n0` are shown. `acct` is `Adonis` or `Robo`. |
| `drivers` | `[[acct, "UP"/"DOWN", driver, detail, pts]]` | **text**, from the driver candidates and `q6`. `pts` like `"-1.7 pts"` or `"(in Aetna)"`. |
| `scripts` | `[[acct, script, n0, s0, n1, s1, prior4, human0]]` | `q4` |
| `cnf` | `[[payer, account_label, n4, cnf4, cnf0]]` | `q5`. Label is `Adonis` or `Adonis - Robo`. |
| `swaps` | `[[payer, acct, cur, n4, sr4, nf, "dead / wd / ivr", n0, sr0, to, to_sr, to_n, back]]` | `q7`. Delete rows you know are wrong; say why in `swaps_note`. |

## text

| Field | Content |
| --- | --- |
| `title` | `Adonis: path from ~X% (Adonis) / ~Y% (Robo) to 85-90% success` |
| `excl_detail` | Optional words after the batch IDs in the subtitle, e.g. `(both Adonis; no Robo calls)` |
| `tldr` | 4-5 HTML strings. See the writing guide. |
| `went_well`, `went_bad` | `[[account, sentence]]`. Account is `Adonis`, `Robo` or `Both`. |
| `todos` | `[[n, html, owner, when, gain]]`, 4-5 rows |
| `todo_note` | Caveats, and the status of last week's to-dos |
| `score_note` | Holidays or events in the scorecard weeks. The builder adds "Full weeks only" and the exclusions. |
| `drivers_note` | One `<b>Read:</b>` line per account |
| `causes_note` | Where the points go |
| `cnf_note` | Definition and the biggest payer |
| `swaps_note` | How the list is built, lines dropped since last week, the pilot rule |
