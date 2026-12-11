---
name: qm-superbill-navigation
description: Navigate the Superbill QM Portal to retrieve a customer's exact call inputs and script schema. Use Hex attempt evidence to identify and rank causes of bot failures.
---

# Extract the inputs and schema for a failed bot attempt

An input is a value available before the bot asks a question. The script schema defines what the bot should ask, which answers it can accept, and which follow-up applies. Collect both before reading the transcript. A call can have several attempts, and a later successful retry can conceal an earlier bot failure.

## Locate the customer and the attempt

1. If starting from a weekly review, open **Customer Health Dashboard** in Hex. Set **Account**, **Robodialers**, **Week**, and **Batch (optional)**. For an account-wide review, select all of that account's robodialers and **All batches**. Wait until the rows show the selected customer. Record the displayed Monday. The dashboard week ends the next Monday at 00:00 UTC.
2. Open **Scripts** and record the script names and IDs. Use the selected-week attempt data for bot failures. The **Weekly Success Plan → Failures by script** table includes unsuccessful calls across handlers.
3. Start with the supplied failed bot attempt when available. For a weekly cohort using the dashboard's bot completion grade, inspect its **Scripts: AI clean completion + FBS (CH)** cell in Hex. Preserve its customer, time, variant and script filters. Match bot episodes to feedback on `episode_id = target_id`. Count an episode as graded incomplete when it has an explicit `llm_evaluated_call_completed` grade and none of those grades is true. Keep missing grades unknown and record external blockers separately. Use Hex's ClickHouse connection for this analysis.
4. Carry the customer, call ID, attempt ID, episode ID and script ID forward. In **QM Portal → Outbound → Calls**, select the robodialer and the call's creation dates, click **Search**, then use **Search by call ID, batch, phone, assigned user...** to locate the call. Copy its batch ID. A retry can occur after the creation week. If the portal reports a result cap, narrow the creation range before treating a missing call as absent.

## 1. Extract the exact inputs

1. Open **Outbound → Batches**. Select the same robodialer, paste the batch ID into **Search batches**, and click **Search**. Check that both the batch ID and customer match.
2. On that row, open the **⋮** menu and select **Download Inputs**. Find the matching request in the export using its stable identifier or a verified request-to-row mapping. Preserve the literal headers and the values from that row, including empty strings, zeroes and leading zeroes. Record the batch, row and column so another reviewer can reproduce the lookup. An original customer upload is needed to establish provenance if the batch export has transformed the data.
3. Open **Outbound → Scripts**, select the robodialer, paste the script ID into **Search by name or script ID**, and click **Search**. Match the **entire Script ID**. A copy can have the same name and contain the original ID inside a longer ID.
4. Open the matching row's **⋮ → View Inputs**. Use **All Inputs**, **Required**, and **Optional** to read the declared input name, required status and description. **Download Inputs Template** provides the expected upload headers. Use the batch row for the submitted values.
5. To see what reached the bot, inspect its retained turn in Hex. On `tensorzero_unredacted.ChatInference`, match the customer, `tags['callId']`, `tags['attemptId']`, and episode. Read `input.system.call_inputs` in timestamp and inference-ID order. Preserve each entry's `name`, `value`, and `alternate_names`. Compare these with the batch row to locate a missing header, a blank value, or a mapping error. An unavailable turn leaves delivery unknown.

## 2. Extract the matching question schema

1. On the same **Outbound → Scripts** row, record **Script**, **Script ID**, and **Version**. Open **⋮ → Download Script Definition → Download JSON**. Use **Download CSV** when a flat review table is useful.
2. In the JSON, verify `scriptId` and `scriptVersion`. Read `rows[]`. Each exported row can include `questionNumber`, `questionIdAlias`, `questionText`, `answerType`, `logicalOrganization`, and `conditions`. Preserve the question paths and conditions. Check `depthTruncated` before claiming full branch coverage.
3. For an older attempt, verify the effective version in **Outbound → Script Versions** or use its retained Hex turn. Read `input.system.script.questions` and `input.system.custom_call_instructions`. Inspect message arguments such as `modified_script` and `questions_to_ask` when present. Match to the **same episode and inference ID** used for the inputs. Label a current definition provisional when the historical match is unknown.

## 3. Identify and rank the leading causes

1. From the matching call, open **Audit call** and locate the individual attempt by ID or number. Follow the conversation in order. Identify the first required question on the activated branch that the bot could not complete. Record its alias, expected next action, observed speaker turn or time, and saved answer when available. A payer refusal before the first question is itself a possible cause.
2. Assign one primary cause per failed attempt using the earliest supported blocker. For a missing input, cite the exact source header and bot-visible field. For a wrong branch, cite the payer's answer and the schema condition. For a spoken answer that was lost, check that attempt's saved answer. Record other contributing factors separately. Use **unresolved** when the evidence cannot distinguish two explanations.
3. Group by primary cause and sort by distinct failed attempts, largest first. Report **affected attempts / all in-scope failed attempts**, distinct affected calls, and one de-identified evidence pointer per leading cause. Keep unresolved attempts in the denominator. When reviewing a sample, label the denominator as reviewed attempts and describe the selection.
4. Check that the primary-cause counts, including unresolved, sum to the failed-attempt total. Report how many attempts had matched inputs, schemas, and transcripts. Keep customer payloads and raw transcripts in the access-controlled investigation.
