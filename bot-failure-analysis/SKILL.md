---
name: bot-failure-analysis
description: Build a private, interactive HTML bot-failure report for one customer, production script and reporting week. Trace inputs and question branches through bot and payer turns, count what repeats on retries, and quantify completion gains.
---

# Bot failure analysis

1. **Pull inputs, then the schema.** Use [qm-superbill-navigation](qm-superbill-navigation/SKILL.md). Match the full production script ID, customer and UTC window. Collect the batch header and value, what reached the bot, and the questions and conditions on the same attempt. Record coverage. Label a later script snapshot with its own date.
2. **Build the attempt ledger in Hex.** Use the approved ClickHouse connection. Recover the report’s grade definition and denominator. Join on episode, deduplicate by call and stored attempt number, and reconcile completed, failed and ungraded. Link a second attempt to a failed first only when both call IDs match and timestamps establish order. Keep all failed attempts in the ledger.
3. **Trace each failure.** Align the delivered input, applicable question, bot turn, next payer reply and recorded outcome on that attempt. Record the first supported break and keep overlapping flags separately. A reviewer’s field label can identify a check to run. A model decision can be a wait or keypad press. Label each by its actual evidence type. If spoken turns are unavailable, draw the observed activity-to-outcome flow and show the missing evidence in the inspector.
4. **Render the report.** Apply the [report styling](styling/SKILL.md). Use the [offline renderer](scripts/render_report.py) with the [input contract](references/report-data.md). Open on the Sankey. Provide a failed-retry view, clickable counts, an attempt finder, input and schema inspection, and a problem-to-fix table. Keep the report and case identifiers in the investigation workspace.
5. **Check the result.** Each path counts one distinct attempt per stage, and every filter reconciles to its denominator. Test a path, a repeated failure and an empty result. At fixed volume, calculate gain as 100 × additional completed bot attempts / all eligible attempts. Assign each candidate once and state the recovery assumption. Link the report and the evidence.

A typical request is “Run bot-failure-analysis for [customer], [production script], [week], using [review document or Hex link].”
