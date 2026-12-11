# Export failed records from QM Portal

## Select batches

1. Using an authorized work account, open **QM Portal → Agents → Batches** from the team bookmark.
2. Match the report’s client, date range, date field (such as due date or upload date), and timezone.
3. Include completed batches. If a batch is missing, check status, paused, hidden, and canceled filters. Track canceled or excluded work separately unless the report includes it.
4. Confirm the client and dates for each matching batch, then review the individual records on every page.

## Export and reconcile

Use the batch export if your role provides it. Otherwise, use an authorized case-level export. This is a read-only task. If access fails or the portal returns **403**, use an authorized session or request access from the portal owner. Exact filter labels and export or recording controls still need verification in a signed-in session and may vary by role.

| Extract | One row per | What to include |
| --- | --- | --- |
| Terminal failures | Request | Requests that closed unsuccessfully. Track pending and unclassified requests separately. |
| Failed bot attempts | Attempt | Each failed bot call, including attempts on requests that later succeeded on retry or with human help. |

Keep the batch ID, request ID, attempt ID, outcome, original reason, handler, and timestamp where available. To locate a failure within a call, check the attempt recording or transcript.

Reconcile each extract with portal totals counted on the same basis. Record the export time, covered batches, and any missing batches or pages. Mark an incomplete extract as partial.

Keep exports, case and client IDs, signed links, recordings, transcripts, and patient details in approved access-controlled systems.
