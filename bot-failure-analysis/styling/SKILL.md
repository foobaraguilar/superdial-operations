---
name: styling
description: Style a bot failure analysis report using the SuperDial Customer Health Dashboard's weekly success plan as the visual reference.
---

# Style a bot completion report

Use the [report stylesheet](report.css) and wrap the report in `<main class="bot-report">`. The visual reference is **Hex → Customer Health Dashboard → Weekly Success Plan**.

1. **Title and scope.** Use a navy heading such as `Customer | Bot completion | Week of …`. Under it, state the UTC dates and the completion definition. For the reference dashboard, bot completion is the share of completed calls whose terminal attempt was a bot Success or Failure and that had no human attempt.
2. **Where we are.** Lead with the bot completion rate, its numerator and denominator, and the percentage-point change from the prior comparable week. Put human fallback or ungraded coverage below it when relevant.
3. **Why bots stopped.** Make this the main table. Show primary blocker, affected bot attempts out of reviewed incomplete attempts, distinct calls, and the evidence that supports attribution. Keep unresolved attempts visible. A terminal bot Failure can count toward the headline completion rate. A later human success can hide an earlier incomplete bot attempt.
4. **What to change.** For each leading supported cause, show the proposed change and how success will be measured.

Use Helvetica or Arial on white, bold navy headings, white text on navy table headers, and alternating white and pale-gray rows. Highlight only the headline comparison cell. For weekly bot completion, use green when above both the prior week and the prior three-week average, red when below both, and amber for mixed movement. Use neutral styling for ties or missing baselines. Print the signed change and comparison period alongside any color.
