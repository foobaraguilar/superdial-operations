# Reporting customer outcomes

Lead with what the customer received, how many requests were affected, and what needs attention. A single blocked request can lead the report if the customer has a deadline.

## Count requests

- Define success in the customer’s terms. If they need an answer in an export, a saved answer proves only that the agent captured it. Check the export to confirm delivery.
- Name the customer, workflow, date range, date field, and cutoff. Count each eligible request once, including retries. Count attempts separately when measuring call behavior.
- At the cutoff, split requests into delivered, closed without a result, still open, or unknown. The counts should add up to the total. If a rate covers only closed requests, label it and show how many were open or unknown.

## Explain changes

Compare weeks using the same eligibility rules, success definition, and time allowed for delivery. Show counts alongside percentages. If the share of requests in each workflow changed, compare results within each workflow before drawing a conclusion about the agent.

For an incident, [trace the request](../README.md#debug-a-request) to the first observed problem. If you reviewed a sample, say how you chose it and how many cases showed the same issue. Link the underlying report or query. When the cause is unclear, name the next check.

## Example weekly update

> Answers reached the customer’s export within 48 hours for 43 of 50 requests (86%), down 4 percentage points from 45 of 50 (90%) last week. Three requests closed without an answer and four were still open at 48 hours.
>
> Three of the four open requests already had a saved answer. Check their export events for late or missing delivery.
