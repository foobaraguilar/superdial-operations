# SuperDial operations

Use this repo to debug customer requests and report what the customer received. When asking Codex to investigate, give it the customer or batch, date range, and expected result.

## Debug a request

Follow one request through delivery. Find the first step where the evidence differs from what should have happened.

1. **Request.** What did the customer need? Check the fields they submitted.
2. **Call setup.** Find each attempt and the script version and inputs it used.
3. **Conversation.** Read the relevant exchange. What answer did the other party give? Which branch did the agent take?
4. **Saved result.** Compare the answer and final status with the conversation.
5. **Delivery.** Check what reached the customer and when. Verify a fix at this step.

For a missing answer, start with the call. If the agent skipped the question, inspect the preceding turn and script branch. If the answer was spoken, follow it into the saved field and then the customer’s export. If a record is missing, say which check would resolve the gap.

## Runbooks

- [Export failed requests and bot attempts from QM Portal](superbill/README.md)
- [Report customer impact and weekly changes](reporting/README.md)

Keep raw customer records in approved systems. Use synthetic examples in this public repo.
