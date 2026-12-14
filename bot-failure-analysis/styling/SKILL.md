---
name: styling
description: Format a bot failure report with the approved six tabs, three filters and four-column interactive Sankey. Use with bot-failure-analysis.
---

# Failure Sankey layout

Use the [HTML template](../assets/report.html) and [stylesheet](report.css) through the [renderer](../scripts/render_report.py). The data supplies labels and counts. Preserve the same first screen whenever the customer or week changes.

## First screen, in order

1. White page. Navy Helvetica or Arial title `Customer | Bot Failure Analysis M/D`. On one gray line show the UTC period, customer and script. Use the Monday following the reporting week for M/D unless a different reporting date is specified.
2. Exactly six tabs. **Failure Sankey** opens first with the navy underline. Follow with **Script & transcript evidence**, **Failures**, **Script walkthrough**, **Input fields**, **Question schema**.
3. **From call inputs to failure flags** followed by one sentence explaining the script’s first column and the band widths.
4. Three selectors in a single desktop row. **Evidence coverage**, **Bot turn**, **Filter by recorded flag**. Show the current attempt and distinct-call counts underneath, then explain coverage against all failures. Keep summary cards on **Failures**.
5. Wide, white, lightly bordered Sankey with four columns. Use the script’s input context, **Bot turn**, **Payer or phone system**, **Recorded failure flags**. Keep the 1,450-unit drawing width, separated bands, navy labels, per-node counts and final-column percentages. Color follows the payer reply. Width follows the number of distinct attempts. On narrow screens scroll the graph horizontally.

## Interaction

Open **Matched payer exchanges** when supported. Fall back to **All paired records**, **Reviewed conversations** or **All failed attempts** in that order. Preserve the evidence limit in the coverage note.

A flag filter includes attempts with that flag even if the graph grouped them under **Multiple flags**. Recompute displayed totals and shares. Selecting a node or band must open exactly its underlying attempts. Show the input, applicable question, bot turn, reply, flags and the ordered speaker history when retained.

Keep path selection, input and retry filters, detailed flag counts and downloads below the graph. Keep **Retries & activity** and **Changes to test** under **Failures**. Never add a standalone turn tab.
