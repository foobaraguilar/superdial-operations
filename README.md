# SuperDial Operations Playbook

This is the operational playbook for SuperDial. It brings together a suite of reusable Codex skills, runbooks, and reporting guidance for day-to-day operations requests: investigating failed calls, pulling batch records, answering customer questions, and reporting recurring issues.

## Start here

- **Run a request in Codex.** Open this repo and describe the outcome you need, the relevant customer or batch, and the date range. Use the matching skill when one exists; otherwise start with the relevant runbook.
- **Pull failed call records.** Follow the [Superbill QM Portal runbook](superbill/README.md).
- **Summarize impact.** Use the [reporting guide](reporting/README.md) to document what happened, who was affected, and what the evidence supports.

## Trace one request end to end

For a calling issue, start with the outcome the customer expected. Trace the submitted inputs, what the agent heard and did on each attempt, and the result the customer received.

| Stage | Question to answer | Evidence to look for |
| --- | --- | --- |
| Customer request | What would a correct result look like for this customer? Did the request include the information needed to obtain it? | The reported symptom, submitted fields, and expected output |
| Call setup | Which script and inputs did each attempt actually use? | The request’s linked attempts, script version, and values available at call time |
| Conversation | What did the other party say, what did the agent do next, and what should it have done given what it knew then? | The relevant speaker turns and the script branch for that exchange |
| Recorded result | Which answers and final status did the workflow save? Do they agree with the conversation? | The saved answers and disposition for the same attempt |
| Customer delivery | What result reached the customer, and when? | The customer-facing record or delivery event for the original request |

For example, if a customer reports a missing answer, check whether the other party ever gave it. If the answer is audible, compare it with the saved field, then compare that field with what reached the customer. If the agent never asked the question, inspect the earlier turn and the branch that led it to move on.

Identify the earliest point where the evidence shows behavior diverging from what the customer needed. If a handoff is unobserved, name the missing evidence and the check that would distinguish the remaining explanations. Verify a fix against the same customer-visible outcome.

## What we keep here

Capture repeatable investigations as skills and the observations that change a debugging decision as heuristics. Use the [reporting folder](reporting/README.md) for guidance on summarizing customer impact and recurring findings. Keep raw call records and customer identifiers in their authorized source systems.
