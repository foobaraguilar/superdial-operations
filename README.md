# SuperDial Playbook Operations

A library of Codex skills for turning SuperDial’s standard operating procedures into repeatable, automated workflows.

<table>
<thead><tr><th>Directory and purpose</th><th>Workflow</th></tr></thead>
<tbody>
<tr>
<td><a href="bot-failure-analysis/">bot-failure-analysis/</a><br>Compare the request inputs and script with the call transcript to identify where the bot failed and why.</td>
<td>

```mermaid
flowchart LR
  A["Inputs and script"] --> C["Cause of failure"]
  B["Call transcript"] --> C
```

</td>
</tr>
<tr>
<td><a href="bot-failure-analysis/superbill-navigation/">superbill-navigation/</a><br>Find a request in the Superbill QM Portal and open its individual call attempts.</td>
<td>

```mermaid
flowchart LR
  A["Batch"] --> B["Request"] --> C["Attempts"]
```

</td>
</tr>
<tr>
<td><a href="customer-weekly-reporting/">customer-weekly-reporting/</a><br>Use each customer’s agreed metrics and data sources to write their weekly report.</td>
<td>

```mermaid
flowchart LR
  A["Source data"] --> B["Weekly metrics"] --> C["Report"]
```

</td>
</tr>
<tr>
<td><a href="reporting/">reporting/</a><br>Define counting rules that every report can reuse, including how retries affect request and attempt totals.</td>
<td>

```mermaid
flowchart LR
  A["One request called 3 times"] --> B["1 request"]
  A --> C["3 attempts"]
```

</td>
</tr>
<tr>
<td><a href="slack-requests/">slack-requests/</a><br>Triage operations requests from Slack and record what needs to happen next.</td>
<td>

```mermaid
flowchart LR
  A["Slack request"] --> B["Triage"] --> C["Follow-up"]
```

</td>
</tr>
</tbody>
</table>
