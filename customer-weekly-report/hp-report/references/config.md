# config.json

| Key | Meaning | When to change |
| --- | --- | --- |
| `exclude_payers` | `[label, regex]` payers Health Prime asked us to exclude. Left out of the adjusted PDF basis. | Health Prime adds or lifts an exclusion. |
| `excluded_groups_in_deck` | Payer groups (from `hp_common.FAMILIES`) the deck counts as "excluded payers still sent". | Same as above. |
| `swaps` | Flagged numbers still on Health Prime's requests. `old` → `new`; `assumed_rate` = success to assume at the new number, or `null` to use our 4-week rate on it. | Health Prime switches a number (remove it) or we flag a new one (add it). |
| `always_flagged_numbers` | Numbers always shown as "already flagged" on the wrong-number slide (placeholder 888-888-8888, old Tricare West). | Rarely. |
| `number_issues` | `number: "dead line" / "wrong number" / "placeholder" / "not a valid phone number"` for the CSV `issue` column. | Add numbers you confirmed this week. |
| `deck_min_claims` | Payer-group size for the deck table and chart (75). | Low-volume weeks. |
| `summary_min_group_claims` | Payer-group size for the PDF table (40). | Low-volume weeks. |
