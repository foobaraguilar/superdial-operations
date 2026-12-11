---
name: qm-superbill-navigation
description: Investigate why a SuperDial bot attempt failed using QM, Hex, or supplied evidence. Use for a call or request ID, a batch, or a weekly bot-failure review. Verify which inputs and script reached the bot, identify the first blocker, and rank causes across attempts.
---

# Investigate bot failures

1. **Set the scope.** Start with a call or request ID, a batch ID, or an account and week. Record the account or robodialer, requested population, and the time window for a cohort. Resolve the call and attempt before joining evidence. If the task is about a single failed attempt and more than one fits, ask which one or report each separately. Keep a successful retry separate.
2. **Gather the evidence.** For live retrieval, follow [QM and Hex lookup steps](references/qm-and-hex.md) using authorized read-only access. With supplied evidence, use the same identity and version checks. Compare source upload, QM audit inputs, declared script inputs, and delivered inputs where available. Match the applied script revision or retained runtime schema, transcript, and saved result to the same attempt. Keep identifiers and string values exact during the comparison, including leading zeroes and blanks.
3. **Locate the first blocker.** Follow the conversation in order. Record the action attempted, question alias if reached, and turn or timestamp. Assign one primary cause per failed attempt and keep contributing factors separate. An input diagnosis needs evidence of the field and where it blocked progress. A wrong-branch diagnosis needs the applied condition, answer and next question. An answer-loss diagnosis needs the answer and the saved result. A refusal can block the attempt before any question. Use **unresolved** when evidence cannot distinguish the causes.
4. **Handle access and gaps.** Use what is available and name the exact missing item, source and next check. A current script export establishes the current definition only. Mark a historical branch claim unresolved if the applied definition cannot be verified. If there is no verified attempt evidence, return a blocked result with the smallest evidence request needed to proceed.

## Deliver

- **Single attempt:** Give the scope, primary cause or unresolved finding, first blocked action, evidence pointer, and next check. Include any evidence gap that could change the conclusion.
- **Cohort:** Give the eligibility rule, selection method, failed attempts and distinct calls. Rank the primary causes by failed attempts and show count / denominator, distinct affected calls per cause, and a de-identified evidence pointer for each leading cause. Include unresolved attempts in the totals. Show coverage for delivered inputs, applied schema and transcript as verified attempts / reviewed attempts. If sampled, report the sample denominator and selection method. A call can appear in multiple cause rows when different attempts failed for different reasons.
- Keep raw customer values, exports and transcripts in the authorized investigation. Use de-identified evidence pointers in shareable summaries.

See [synthetic investigation](references/example.md) for a complete result using supplied evidence.
