---
name: bot-failure-analysis
description: Create the six-tab bot failure report and four-column Failure Sankey for any customer, script and week. Use when asked for a bot failure graph, failure analysis, transcript drill-down or the same report for a different customer.
---

# Bot failure analysis

Use the [bundled renderer](scripts/render_report.py) for every run. The approved graph is built in. Change the data and labels for each script. No screenshot or design discussion is needed.

1. **Pull the inputs first.** Use [QM navigation](qm-superbill-navigation/SKILL.md) for the customer, full production script ID and UTC week. Capture the delivered fields, then the question schema on the same attempt. For an existing export, reuse verified evidence. “Last week” means the last complete Monday–Sunday UTC.
2. **Build the ledger in Hex ClickHouse only.** Use the [data contract](references/report-data.md). Keep one row per failed attempt and every recorded flag. Link a retry to a failed first attempt by call ID and time. Reconcile failed, completed and ungraded counts.
3. **Trace one path per failure.** Follow the script’s relevant input → observed bot turn → next payer or phone-system reply → recorded flags. Keep source positions. Choose a matching exchange from the transcript independently of the flags. Label missing evidence and distinguish keypad actions from speech.
4. **Check whether the input mattered.** The first column describes availability. Compare completion with and without the field across all eligible attempts, then first attempts alone. Check whether a payer required it and whether another lookup worked. Trace the upload before attributing an omission to the customer.
5. **Render the [approved layout](styling/SKILL.md).** Open on matched payer exchanges. Keep six tabs and three filters above the graph. Put speaker turns inside the selected attempt. Keep retries and proposed changes under **Failures**. Preserve chart code, typography, colors, spacing and controls across customers.
6. **Check and send.** Run the command below from this folder. Compare matched attempts, distinct calls and all failures with Hex. Inspect the PNG for clipping and verify one path against its source. Deliver the private HTML and PNG with the UTC dates and any evidence gaps.

```sh
python3 scripts/render_report.py cohort.json report.html --check --png overview.png
```

Use the [synthetic example](references/example.json) to test the layout. Keep real customer data out of the skill and repository.
