# Superbill: pull failed records from QM Portal

Use this read-only workflow to get the actual failed records behind a report. Batch totals are useful for checking coverage, but they are not a substitute for the records.

## Find the right batches

1. Sign in with an authorized work account. Open **QM Portal → Agents → Batches** from the team's approved bookmark.
2. Select the client and the reporting date range. Record the date basis (for example, due date versus upload date) and timezone. Match the report you are investigating; do not silently swap date bases.
3. Include completed batches. An outstanding-only view can exclude completed batches that contain failures. If a batch looks missing, check the status, paused, hidden, and canceled filters. Keep canceled or excluded work separate unless the scope explicitly includes it.
4. Open each matching batch and review its individual records. Check every page, not just the first. Confirm the client and date scope before collecting any records.

## Pull the failures

1. Collect **terminally failed requests** separately from **failed bot attempts**. A request can fail on the bot, then succeed on retry or with human help. Keep these for bot analysis, but do not count them as terminal failures. Keep pending and unclassified records separate.
2. Use the approved export or download option if it is available to your role. If the batch view has no export, use the authorized case-level export rather than changing statuses or rerunning calls. Record any batches you could not open or export.
3. Keep the batch ID, request ID, attempt identifier, outcome and raw reason, handler, and timestamp where available. For investigations that need them, keep access-controlled links to the exact attempt and any recording or transcript. Do not assume a reason label identifies where the call first broke.
4. Reconcile the extract against the portal totals at the same grain: one row per request for terminal failures, one row per attempt for bot failures. Record the export timestamp, batches covered, and gaps. Never report the extract as complete if a batch or page is missing.

## Access and data handling

- If sign-in or permissions block the view, or an export returns **403**, stop and use an authorized session or ask the portal owner for the appropriate access. Do not work around access controls.
- This repository is public. Keep all exports, case or client identifiers, signed URLs, recordings, transcripts, and patient details in approved access-controlled systems. Commit only reusable instructions and synthetic examples.
- The Batches route and batch links are known. The exact filter labels, available exports, and recording controls have not been verified in a signed-in portal session and can vary by role.
