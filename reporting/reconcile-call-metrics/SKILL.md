---
name: reconcile-call-metrics
description: Calculate and reconcile SuperDial call and attempt counts, success rates, resolution, and retry volumes from an authorized report or export. Use for a batch, a reporting window, or a discrepancy between dashboards when call counts and attempt counts may differ.
---

# Reconcile call and attempt metrics

1. **Record the reporting basis.** Capture source, account or batch, date field, time zone, inclusive start and exclusive end (or the source's documented boundary), as-of time, filters, and outcome definition. Use the account's documented definition when supplied. For a comparison, verify that both windows use equivalent populations, dates and cohort maturity. If the basis cannot be established, label any numbers provisional and say what would establish it.
2. **Count the right unit.** Keep submitted rows, created calls and attempts as separate populations. Join attempts to eligible calls using a stable key in the correct account or source namespace. Deduplicate on the stable key for that unit. Count retries as additional attempts, including a retry that later succeeds. Identify retries from a documented flag or verified attempt order and complete prior history for the call. If history is incomplete, report total attempts and mark the retry count unavailable unless a flag establishes it. Use the designated call-level outcome for call metrics. If the requested outcome is derived from attempts, apply the source's documented ordering and terminal rule as of the cutoff. Flag unmapped records and conflicting duplicates that the source rules cannot resolve.
3. **Reconcile the call snapshot.** For a created-call upload cohort, count each call in one outcome bucket as of the cutoff. Use successful, terminally failed, open with attempts, open with no attempt, canceled and unknown. If the source combines buckets, preserve the combined bucket and identify which metrics it prevents. Verify that the buckets sum to the number of created calls. Keep bot and human attempt or fallback counts separate from call outcomes and state what event qualifies each one.
4. **Show the math.** Follow the agreed metric definitions. For a created-call upload cohort without an account-specific rule, show resolved calls as successful plus terminally failed, resolution as resolved / created, success among resolved as successful / resolved, and success yield as successful / created. Keep canceled and unknown visible. Report a zero denominator as unavailable. Sum counts before computing aggregate rates and express comparable rate changes in percentage points.

## Deliver

Give the reporting basis, a table of metrics with counts and denominators, any reconciliation gaps, and the next check for each material discrepancy. If required data is unavailable, show the counts that can be verified and identify the missing key, outcome field, or cutoff. Keep raw records and customer identifiers in the authorized source.

See [synthetic reconciliation](references/example.md) for an example where retries and exclusions change the interpretation.
