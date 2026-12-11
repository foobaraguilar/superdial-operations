## Open the right record

| Starting point | Where to go |
| --- | --- |
| Call or request ID | Open **QM Portal → Outbound → Audit → Load specific call**. Select the robodialer, enter **Call ID** or **Request ID**, then the number in **Attempt (optional)** if known. Click **Get Call (Read-Only)** and confirm **Read-Only Mode**. |
| Batch ID | Open **Outbound → Batches**, select the robodialer, paste the ID into **Search batches**, and click **Search**. Match the whole batch ID. Start with the batch export under **Pull the exact inputs**. |
| Customer and week | Open **Customer Health Dashboard** in Hex. Set **Account**, **Robodialers**, **Week**, and **Batch (optional)**. Use **All batches** for an account-wide review. Wait for the customer name on the rows to match. The displayed week runs Monday to Monday, 00:00 UTC, end exclusive. Open **Scripts** and record the relevant script IDs. |

For weekly bot failures, use the filters and feedback window in Hex’s **Scripts: AI clean completion + FBS (CH)** cell. Join episodes to feedback on `episode_id = target_id`. A **graded incomplete** attempt has at least one explicit `llm_evaluated_call_completed` grade and no true grade. Missing grades stay unknown. **Weekly Success Plan → Failures by script** includes human-handled calls.

To recover the batch ID, open **Outbound → Calls**, select the robodialer and call creation dates, click **Search**, then search the results by call ID. Narrow the dates if QM reports a result cap. Copy the **Batch** ID beside the matching **Call**. Its **Audit call** link opens the lookup form.

## Pull the exact inputs

1. **Read the call record.** In the read-only audit view, find **Inputs Information**. Capture every field name and its **Value** as displayed, including blanks, zeroes and leading zeroes.
2. **Trace it to the batch.** On the matched **Outbound → Batches** row, choose **⋮ → Download Inputs**. Locate the request using a shared stable ID or verified row mapping. Record the batch, row, exact column header and value. Use the original upload to verify any transformed values. Mark an unmatched source row unverified.
3. **Check what the script accepts.** In **Outbound → Scripts**, select the robodialer, enter the script ID in **Search by name or script ID**, and click **Search**. Match the entire **Script ID**. Copies can have the same name and a longer ID containing the original. Open **⋮ → View Inputs**. Use **All Inputs**, **Required** and **Optional** for declared names, flags and descriptions. **Download Inputs Template** gives the expected upload headers.
4. **Check what reached the bot.** In Hex's ClickHouse connection, match the customer's `single-user-message` rows in `tensorzero_unredacted.ChatInference` by `tags['robodialerId']`, `tags['callId']`, `tags['attemptId']` and `episode_id`. Inspect `input.system.call_inputs` in timestamp and inference-ID order. Keep each entry's `name`, `value` and `alternate_names`. Record the inference ID for the schema lookup. If the turn payload is unavailable, record delivery as unknown.

## Pull the question schema that applied

1. On the matched **Scripts** row, record **Script**, **Script ID** and **Version**. Choose **⋮ → Download Script Definition → Download JSON**. **Download CSV** provides a flat review table.
2. Verify `scriptId` and `scriptVersion` in the JSON. Read `rows[]` for each question's numbered path, `questionIdAlias`, `questionText`, `answerType`, `answerOptions` when present, `logicalOrganization` and `conditions`. Use the numbered path to locate a follow-up and the condition and payer answer to establish whether it applied. Check `depthTruncated` before claiming the export covers every branch.
3. For a past attempt, open **Outbound → Script Versions → Select robodialer → Select script**. Use **Left** and **Right** to compare candidate revisions. Duplicate names can open different histories. Use the recorded version or retained turn to establish which revision actually ran.
4. On the **same Hex inference ID** as the inputs, read `input.system.script.questions` and `input.system.custom_call_instructions`. Inspect `modified_script` and `questions_to_ask` in the message arguments when present. If you only have today's QM export, label it **current definition only** and leave historical branch attribution unresolved.
