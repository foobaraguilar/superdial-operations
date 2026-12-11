# Synthetic investigation

**Request:** Review the failed bot attempts for TEST-CALL-7. The supplied evidence covers all three attempts for this fictional call.

| Attempt | Evidence |
| --- | --- |
| 1 | The upload and QM audit show callback code `0042`. The exact runtime input shows `42`. The transcript records the payer rejecting the code for having fewer than four digits at 00:31. No retained schema was supplied. |
| 2 | At 00:48 the transcript shows the payer answered “yes” and the bot asked a follow-up. The current script export is v5. The runtime revision and condition are unavailable. The transcript shows the attempt ended incomplete after the follow-up. |
| 3 | The saved result confirms a successful retry. |

**Result:** One of two failed attempts had a delivered input mismatch. The other failure is unresolved. The successful retry is outside the failed-attempt denominator.

| Primary cause | Failed attempts | Distinct calls | Evidence |
| --- | ---: | ---: | --- |
| Delivered input mismatch | 1 / 2 | 1 | Attempt 1 runtime input and payer rejection at 00:31 |
| Unresolved | 1 / 2 | 1 | Attempt 2 follow-up at 00:48, applied gate unavailable |

**Coverage:** Delivered inputs 1 / 2, applied schema 0 / 2, transcripts 2 / 2. One distinct call overall.

**Next checks:** Trace where the callback code lost its leading zeroes. Retrieve attempt 2's retained question schema or verify the script revision and applied condition before attributing the follow-up to a branch error.
