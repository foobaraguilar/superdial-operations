# Synthetic reconciliation

**Request:** Summarize resolution, success and activity for demo batch B at the reporting cutoff. The source is a fictional upload-cohort export with one row per call and a separately deduplicated attempt export.

| Call outcome at cutoff | Calls |
| --- | ---: |
| Successful | 60 |
| Terminally failed | 20 |
| Open with attempts | 15 |
| Open with no attempt | 3 |
| Canceled | 2 |
| Unknown | 0 |
| **Created calls** | **100** |

| Measure | Result |
| --- | ---: |
| Resolution | 80 / 100 (80%) |
| Success among resolved | 60 / 80 (75%) |
| Success yield | 60 / 100 (60%) |
| Open calls | 18 |
| Attempts linked to the cohort | 137 |

A call that failed on attempt 1 and succeeded on attempt 2 contributes one successful call and two attempts. The 137 attempts establish attempt volume. A retry count also needs a first-attempt flag or enough call-level attempt history to distinguish first attempts from retries.

For a weekly comparison, use the same upload date basis and age at cutoff. If another report shows 75% and calls it “success,” check whether it uses resolved calls or all created calls before comparing.
