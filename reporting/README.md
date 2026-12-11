# Reporting

Start with the customer’s question. For a weekly report, a useful default is “Did customers get the results they requested, what changed since last week, and what needs attention?” For a single incident, start with the expected result and trace what happened to that request.

## Reporting heuristics

| Decision | Rule of thumb |
| --- | --- |
| What counts as success? | Define the result the customer can use and the evidence that confirms it. If you can verify only that the agent saved an answer, report that milestone and say that delivery is unverified. |
| What belongs in the denominator? | For customer impact, count distinct eligible requests for the named customer, workflow, and time window. State which timestamp selects them and when outcomes were checked. Count a request that succeeds on retry once. Use attempts as the denominator for questions about call behavior. |
| How should open work appear? | Show delivered, terminally unsuccessful, still open, and unknown outcomes as applicable. Reconcile the counts to the cohort total. If reporting a rate for closed requests only, label it and show how many requests are still open or unknown. |
| Is a week-over-week change meaningful? | Compare the same outcome, eligibility rules, and time allowed for completion. Show counts beside rates and express rate differences in percentage points. If the workflow mix shifted, check the rates within each workflow before attributing the overall change to agent behavior. |
| Which finding should lead? | Lead with the finding that changes what the reader should do. Give the number of affected requests and the consequence for the customer. A single time-sensitive blocked request can deserve attention even when the overall rate is stable. |
| How much can we say about the cause? | Trace an affected request from input through conversation, saved result, and delivery. Name the first observed divergence. If only a sample was reviewed, say how it was selected and how many cases support the explanation. Give the next check when the cause is unresolved. |

## Worked weekly example

Suppose the customer needs a completed answer in their export. In this example, both cohorts are measured 48 hours after submission.

> This week, 43 of 50 requests delivered an answer within 48 hours (86%), compared with 45 of 50 last week (90%), a drop of 4 percentage points. Of the other seven this week, three closed without an answer and four were still open. Three of the four open requests had an answer saved. Check their export events to see where delivery stopped or whether it happened after the cutoff.

In an actual report, link the counts to a reproducible source the reader can access. Keep identifiable case records in the authorized source system. When reporting a fix, verify that affected requests reached the customer-visible outcome.
