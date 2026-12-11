# SuperDial Playbook Operations

A library of Codex skills for turning SuperDial’s standard operating procedures into repeatable, automated workflows.

| Directory | Purpose |
| --- | --- |
| [bot-failure-analysis/](bot-failure-analysis/) | Compare the request inputs and script with the call transcript to identify where the bot failed and why. |
| [qm-superbill-navigation/](bot-failure-analysis/qm-superbill-navigation/) | Retrieve call inputs and script schemas from QM, then use attempt evidence to rank bot failure causes. |
| [customer-weekly-reporting/](customer-weekly-reporting/) | Use each customer’s agreed metrics and data sources to write their weekly report. |
| [reconcile-call-metrics/](reporting/reconcile-call-metrics/) | Reconcile call counts, attempt counts and outcome rates for a batch or reporting window. |
| [slack-requests/](slack-requests/) | Triage operations requests from Slack and record what needs to happen next. |

## Example requests

- “Investigate the failed bot attempt for this call and show the first blocker, evidence and next check.” Use [qm-superbill-navigation](bot-failure-analysis/qm-superbill-navigation/SKILL.md).
- “Reconcile the call and attempt totals in this batch export and explain which success rate applies.” Use [reconcile-call-metrics](reporting/reconcile-call-metrics/SKILL.md).
