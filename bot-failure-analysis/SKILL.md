---
name: bot-failure-analysis
description: Build an offline weekly HTML report that traces customer inputs and script conditions through bot turns, payer replies, failed retries and possible completion gains. Use for a production script, customer or existing bot completion review.
---

# Bot failure analysis

1. **Pull inputs and schema.** Use [qm-superbill-navigation](qm-superbill-navigation/SKILL.md) first. Match customer, full production script ID and UTC week. Follow each input from its original header to the delivered field, then read the questions and conditions on that same inference. Label any later reference by date.
2. **Reconcile in Hex.** Use Hex ClickHouse only. Record the grade definition, source links and denominator. Join episodes to their feedback. Keep every failed attempt, its overlapping flags and one assigned failure group, including unresolved. Pair a failed first with a later second attempt on the same call. Report completed, failed and ungraded retries separately.
3. **Trace the first supported blocker.** For each failure, align the field, applicable question, bot action, following payer reply and recorded result. Preserve speaker order and positions. Distinguish complete matches, ambiguous values, keypad entries, waits, fragments and unavailable evidence. Check an input against its source before calling it wrong.
4. **Build the [offline report](references/report-data.md)** with the [dashboard styling](styling/SKILL.md). Keep the following views in order.
   - **Failure Sankey** opens first. Show matched field uses, paired exchanges, reviewed conversations and all failures where available. Display counts, shares and retry filters. Open speaker turns inside the selected attempt. Omit a standalone turn tab.
   - **Script & transcript evidence** traces individual fields and compares the same pattern with and without each flag on the same eligible failures. Link both groups to examples.
   - **Failures** shows overlapping flags, distinct calls, an attempt finder, retry history and a filtered export.
   - **Script walkthrough** reveals follow-ups from simulated answers. **Input fields** shows aliases, supplied, blank, absent and unknown counts. **Question schema** shows the searchable tree, conditions, required answers, supporting attempts and JSON export.
   - **Retries & activity** separates repeated outcomes from model activity. **Changes to test** shows each problem, proposed test, affected failures, failed retries, assumed recoveries and percentage-point gain.
5. **Verify and deliver.** Reconcile each view to its own denominator. Test a branch change, a repeated failure and an empty selection. Count each candidate once. Gain in points equals 100 × additional completions ÷ all eligible attempts. Keep the HTML, raw inputs and case identifiers private. Share the report link, evidence coverage and any limits on attribution.
