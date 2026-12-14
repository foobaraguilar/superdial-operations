# Offline renderer input

Run `python3 scripts/render_report.py cohort.json report.html` from the skill directory. The output is one HTML file with inline styles, chart code and case data. Use internal source links and de-identified summaries.

| JSON key | Contents |
| --- | --- |
| title, subtitle, week, scriptId | Customer/script name, expanded script name, UTC date range, production script ID |
| counts | Integer total, passed, failed and ungraded. Also firstFailed, retried, retryPassed, retryUngraded and noRetry for the in-window first-to-second cohort. |
| grades | A mapping from exclusive failure code to display name, in assignment order. Include unresolved cases. |
| cases | One object per failed attempt with call (opaque lookup key), att (recorded ordinal), grade, retry (boolean), bucket and decisions (nonnegative count, or null). Use observed model decision buckets in buckets. For a qualified retry include the failed first attempt in the ledger. |
| buckets | Ordered list of activity bucket labels, including an unknown label if needed. |
| Optional case evidence | inputs is an object of de-identified field/value pairs. questions is an array of effective question labels. turns is an ordered array of {speaker, text} copied or faithfully de-identified from the same attempt. flow is an array of four labels for input state, observed bot action, following payer response and assigned failure. Provide flow only with matched inputs, effective questions and verified speaker turns. Use null or omit missing material. |
| observations | List of {call, att, stage, field, finding, source} for same-attempt observations. Label reviewer evidence explicitly. |
| reference | {scope, fields, questions}. Scope includes observation date, version provenance and completeness. Each field has name and optional aliases. Each question has alias, text, type and condition. Use an empty array when unavailable. |
| findings | List of {title, text} with scoped aggregate findings and evidence limits. |
| improvements | Rows of {problem, action, failed, retry, wins}. Assign candidate pools exclusively before combining rows. The wins column is a hypothetical count. |
| sources, coverage | Sources is a list of {label, url} with HTTPS evidence links. Coverage is explanatory text on the grading and available evidence for the cohort. |

For the weekly Sankey, include every failure. The spoken-turn view uses only cases with complete linked evidence and states its own denominator. The retry Sankey counts observed first-to-second pairs on the same call. Verify the result against independently aggregated cross-tabs, especially when an export is paginated.

Set optional robodialerId when verified to enable a read-only QM link for each call/attempt. A question may also include branch (status used by the branch filter), required (boolean) and options (allowed answers). Preserve blank and zero input values in restricted evidence. Use de-identified values or presence markers in any report intended for wider circulation.
