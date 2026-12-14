# Offline report data

Resolve the customer, production script, metric and UTC window before collecting rows. For “last week” use the previous Monday at 00:00 UTC up to the current Monday, exclusive. Record a dated snapshot for the report. Run `python3 scripts/render_report.py cohort.json report.html` from the skill folder. The generated HTML works offline. QM and Hex links require authorized access.

## Render and check

The HTML renderer needs Python 3. Run the checks with Node 18 or newer. PNG export uses the Node module `@napi-rs/canvas`. The checker looks in the local installation and the Codex runtime. If unavailable, run with `--check` alone, open the HTML and select **Download overview (PNG)**. The offline page also provides a chart-only PNG.

```sh
python3 scripts/render_report.py references/example.json sample.html --check --png sample.png
python3 scripts/render_report.py cohort.json report.html --check --png overview.png
```

A previous report from this renderer can replace `cohort.json` to reuse the exact embedded ledger. Use a different output filename. The importer reads only the embedded JSON. For a new week, replace all rows, date labels, counts, notes, examples and links. A document containing only totals cannot provide transcript paths.

## Prepare the ledger

1. Use the [portal steps](../qm-superbill-navigation/SKILL.md) for the exact upload, audit record and script. Save literal identifiers only in the restricted investigation workspace. For each attempt, record whether each field was supplied, blank, absent or unavailable. Preserve valid zeroes and leading zeroes.
2. In Hex, inspect the account's script-level metric and ClickHouse schema. Match the full customer and script IDs. Set the cohort using the documented timestamp. Resolve feedback by episode and metric under the selected grade definition. Record the priority order for assigning one failure group. Keep every positive failure flag separately. Treat reaching a person as context.
3. Check unique episode and call plus stored attempt keys, coverage by UTC day, and counts before and after each join. Reconcile retries by timestamp. A second attempt with no eligible failed first stays in the full ledger. Use a verified full key or a checked, collision-free mapping for any redacted extracts.
4. Match field values only within that attempt. Use a documented normalization rule appropriate to the field. Compare whole tokens or complete keypad entries. Track shared identifiers, redactions and fragments. Check the next actual reply and the surrounding conversation. A hold can separate an input from a later rejection. Label model decisions, reviewer comments, inferred stages and speaker lines separately.
5. Select one path per attempt in each diagram. Document selection priority and coverage. Keep separate flags for patterns elsewhere in the transcript. Compare pattern matches divided by eligible flagged failures with matches divided by eligible unflagged failures. Keep zero denominators unknown. Do not infer a change in success probability from a failure-only sample.

## Choose the four columns

- **Input context** uses a field relevant to this script. For an authorization question compare the submitted procedure codes with the opening prompt. For a claim lookup distinguish no claim number, one source, another source and both fields. Call a field part of the opening question only when the rendered question contains it. Unknown delivery and an absent field are different states.
- **Bot turn** uses the actual speech or action immediately preceding the selected response. Give evidence positions in the transcript or retained window. A spoken or keyed identifier requires a complete normalized match to claim a readback. If several fields share the same value, mark it ambiguous.
- **Payer or phone system** uses the next recorded reply. Rank qualifying pairs by refusal, lookup rejection, redirection, closure, then hold or prompt issue. Within the first matching category select the earliest pair. Use the last usable pair when nothing matches, with matched false. A hold may be incidental. Document any script-specific rule. Never use the grade to guess a reply.
- **Recorded failure flags** come from feedback joined to that attempt. Supply all names in flags. An empty array means reviewed with no tracked flag. Omit flags for unavailable feedback. The template counts one terminal group per attempt, preserving overlapping flags for filtering. The exclusive grade is separate and still belongs in path[3] and the retry tables.

## When a missing input is a large band

Count missing, blank, populated and unknown separately. Check every alias and compare the source upload with the delivered payload. Distinguish an input the customer should supply from an answer the script asks the payer to provide. Look for the payer asking for the missing field, the bot offering an alternative, and the payer refusing to proceed. A failed search can also mean the wrong payer or plan.

Use the full attempt denominator to compare completion rates with and without the input. Report the ungraded count and repeat the comparison for first attempts. Separate payer mix and version changes when volume permits. If only failures are available, report frequencies in that sample and leave the effect on completion unresolved. Put the evidence in fieldNotes and findings, and use a short explanation beside the first column.

## Match the template to a new customer

Use the [small example](example.json) for the exact data shape. Set customer, reportDate (ISO date), scriptName and week. Use the script’s real field and speaker categories throughout. Do not copy a previous customer’s values, source IDs or counts.

The optional sankey object sets inputLabel (compact column heading), inputDescription (noun phrase after “Follow the”), pairedDescription (evidence after “had”), matchedDescription (pattern list after “with”), matchRule, and coverageNote. Supply inputOrder, botOrder and replyOrder arrays to keep the business sequence stable. Put the single flags to show individually in flagOrder. Other single flags share one node. Keep labels short and use the same spelling as the data. The selector still lists all flags.

Supply sankey.expected from an independent Hex cross-tab when available. Supported fields are failed, paired, matched, matchedCalls and failedRetries. The build rejects disagreements. Match counts use the explicit exchange.matched boolean. For earlier exports without that field, the renderer recognizes selected reply signals refusal, lookup, route, closed and hold. For new work always provide the boolean and set it false for unmatched or unavailable exchanges.

The checker executes the bundled chart code against the exported data. It tests six tabs, three top filters, four-stage totals, path and node membership, flag filtering, empty results, retry selection and the first conditional branch when available. Inspect the preview as well.

## JSON contract

| Key | Value |
| --- | --- |
| customer, reportDate, scriptName, week, scriptId, robodialerId | Customer name, reporting date, display script name, UTC period, exact production script and verified QM robodialer ID. Older files can use title and subtitle instead of customer, reportDate and scriptName. Omit the robodialer ID if unavailable. |
| counts | Nonnegative integers total, passed, failed, ungraded, firstFailed, retried, retryPassed, retryUngraded and noRetry. The rate uses passed divided by total. |
| grades, buckets | Ordered object mapping exclusive grade codes to labels, and an ordered list of model-activity bucket labels. |
| cases | One object per failed attempt with call, att (integer ordinal), day (UTC date if known), grade, bucket, decisions (integer or null), retry (true only for a second failure after a failed first), flags (array of overlapping names when available), human (boolean when known). |
| reference | Object with scope, fields and questions. Include source, date, revision and limitations in scope. Each field has name and aliases (array). Each question has unique string alias, text, type, options (array), required (boolean or unknown), branch, condition, parent (direct alias or empty string) and when (exact activating answer or empty string). Preserve optional guidance and alternateGuidance separately from spoken prompts. Use reference.links to map input names to arrays of related question aliases. A semantic link alone cannot verify substitution. Keep script order. Encode only verified conditions. For unsupported compound logic, provide a labeled partial tree and state the limitation. |
| fields, fieldSets | Observed fields in the same format as reference.fields. Map each distinct payload key to {label, filled, blank} with arrays of field names. Set case.fieldSet to its key. Other fields are absent. For a partial record give covered as the list of inspected fields. Outside coverage is unknown. Omit the key for an unavailable payload. |
| case.exchange | {paired, matched, path, inputs, schema, bot, response}. Use four path labels for field context, observed bot action, reply and assigned grade label. Include source positions in bot and response. Mark unavailable stages and set paired false for gaps. |
| case.traces | One entry per matched field with field, bot, reply, text, optional schema, priority and ambiguous. Include the normalization and rejection rule in traceNote. For the optional matched-field Sankey choose a primaryTrace from traces and set fieldFlow to four path labels ending with the assigned grade. |
| dialogues | Ordered examples keyed by call and att with day, title, flow (four labels), inputLabel, inputs, schema, question, record, finding, test, note, turns and pair. Each turn has speaker, position, text and optional key (highlight). Pair contains the two zero-based indices of the bot and the later payer reply. Use aliases for supported reference-question links. Mark paraphrases, excerpts and full histories in note. |
| reviewScope, pairedScope, allScope, traceScope | Each object contains insight, intro and method. Optional label and column customize headings. Provide traceScope only for fieldFlow rows. Use optional extraStudies for separately dated transcripts with label, intro, insight, method, cases in dialogue format, transcript true and supplement true. They never enter weekly counts. |
| comparisons | Array of {label, flag, signal, note}. Set comparable true only on eligible cases. Supply case.signals from independent transcript checks. Include flag and signal definitions, window and denominators in relNote and matchMethod. |
| coverage, flagNote, traceNote, inputScope, schemaCounts, relNote, matchMethod, gainNote | Brief scope and method notes for each section. Specify availability, selection rules and scenario assumptions. Optional fieldNotes maps field names to details. Optional schemaNotes contains {title, text, alias, review} with a question alias and a zero-based dialogue index when available. |
| observations, findings | Same-attempt observations {call, att, stage, field, finding, source} and scoped findings {title, text}. |
| improvements | Exclusive candidate rows {problem, action, failed, retry, wins}. Assign a candidate once. Count retries within failed. State assumptions in gainNote. |
| sources | Array of {label, url} with HTTPS links to the actual evidence. |

Use empty arrays for unavailable optional collections. Omit the flags key when feedback is unavailable. Never use a later definition as proof of a historical branch. Inspect the rendered Sankey, input detail, with/without comparisons, empty filters, retry paths, condition changes and exported JSON before delivery.
