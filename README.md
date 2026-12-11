# SuperDial Playbook Operations

A library of Codex skills for turning SuperDial’s standard operating procedures into repeatable, automated workflows.

- [bot-failure-analysis/](bot-failure-analysis/) — Pull the request inputs, script, and call transcript to trace a bot failure to its root cause.
  - [superbill-navigation/](bot-failure-analysis/superbill-navigation/) — Find the relevant batch, request, and call attempts in the Superbill QM Portal.
- [customer-weekly-reporting/](customer-weekly-reporting/) — Build each customer’s weekly report using its agreed metrics and data sources.
- [reporting/](reporting/) — Define counting rules shared across reports, such as how to count a request that took several calls.
- [slack-requests/](slack-requests/) — Triage operations requests from Slack and record the follow-up.
