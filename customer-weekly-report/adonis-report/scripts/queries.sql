-- Adonis weekly report queries. render_sql.py fills the {placeholders} and splits this file on
-- the "-- @query <name>" markers. Each query is self-contained and aggregated so it fits a
-- 50-row Hex preview.
--
-- Placeholders:
--   {week_start}     Monday of the report week (last full week by default), YYYY-MM-DD
--   {week_end}       week_start + 7 days
--   {prev_week}      week_start - 7 days
--   {prev2_week}     week_start - 14 days
--   {four_wk_start}  week_start - 21 days (first Monday of the last 4 full weeks)
--   {prior4_start}   week_start - 28 days (scripts: the 4 weeks before the report week)
--   {hist_start}     week_start - 13 weeks (scorecard history)
--   {swap_start}     week_end - 60 days (best-line lookup window)
--   {excluded}       quoted, comma-separated batch IDs to leave out ('' when none)

-- @base
WITH inactive AS (
  SELECT document_id FROM `superbill-a35cd.analytics.batches`
  WHERE createdAt >= TIMESTAMP_SUB(TIMESTAMP('{week_end}'), INTERVAL 200 DAY)
  QUALIFY ROW_NUMBER() OVER (PARTITION BY document_id ORDER BY timestamp DESC) = 1
    AND (COALESCE(cancelled, FALSE) OR LOWER(COALESCE(status, '')) IN ('cancelled', 'canceled', 'paused'))
),
att AS (
  SELECT a.call_id,
    LOGICAL_OR(a.outcome = 'Success') AS ok,
    LOGICAL_OR(a.supportCall = TRUE) AS had_human,
    ARRAY_AGG(IF(a.outcome = 'Failure', STRUCT(a.mainFailureReason AS m, a.detailedFailureReason AS d), NULL)
      IGNORE NULLS ORDER BY a.start DESC LIMIT 1)[SAFE_OFFSET(0)] AS f
  FROM `superbill-a35cd.analytics.attempts` a
  WHERE a.customer_id IN ('04cUJE4kOKYmTRqYTOGB', 'opJOtSzs630NfDFLx6Q2')
    AND a.start >= TIMESTAMP_SUB(TIMESTAMP('{hist_start}'), INTERVAL 30 DAY)
  GROUP BY a.call_id
),
base AS (
  SELECT
    IF(c.customer_id = '04cUJE4kOKYmTRqYTOGB', 'Adonis', 'Robo') AS acct,
    c.call_id,
    DATE_TRUNC(DATE(c.completedAt), WEEK(MONDAY)) AS wk,
    UPPER(TRIM(c.inputs_payerName)) AS payer,
    c.call_to,
    c.scriptId,
    COALESCE(att.ok, FALSE) AS ok,
    COALESCE(att.had_human, FALSE) AS hh,
    LOWER(COALESCE(att.f.d, '')) AS d,
    LOWER(COALESCE(att.f.m, '')) AS m
  FROM `superbill-a35cd.analytics.calls` c
  LEFT JOIN att ON att.call_id = c.call_id
  WHERE c.customer_id IN ('04cUJE4kOKYmTRqYTOGB', 'opJOtSzs630NfDFLx6Q2')
    AND c.completed = TRUE
    AND c.completedAt >= TIMESTAMP('{hist_start}')
    AND c.completedAt < TIMESTAMP('{week_end}')
    AND COALESCE(c.batchId, '') NOT IN (SELECT document_id FROM inactive)
    AND COALESCE(c.batchId, '') NOT IN ({excluded})
),
cz AS (
  SELECT *, CASE
    WHEN ok THEN NULL
    WHEN REGEXP_CONTAINS(d, r'wont_speak_to_ai') OR m = 'wont_speak_to_ai' THEN 'Rep refuses AI'
    WHEN REGEXP_CONTAINS(d, r'no_rep_option|ivr|passcode') THEN 'Stuck in IVR'
    WHEN REGEXP_CONTAINS(d, r'phone_not_operational|incorrect_number|line_cut|incorrect_phone') OR m = 'incorrect_phone_number' THEN 'Bad number'
    WHEN REGEXP_CONTAINS(d, r'closed') THEN 'Office closed'
    WHEN REGEXP_CONTAINS(d, r'voicemail') OR m = 'reached_voicemail' THEN 'Voicemail'
    WHEN REGEXP_CONTAINS(d, r'long_wait|hold') THEN 'Long wait'
    WHEN REGEXP_CONTAINS(d, r'rep_refuses|hang_up|info_not_available') THEN 'Rep refuses / hangs up'
    WHEN REGEXP_CONTAINS(d, r'department') THEN 'Wrong department'
    WHEN REGEXP_CONTAINS(d, r'portal') OR m = 'info_at_portal' THEN 'Portal'
    WHEN REGEXP_CONTAINS(d, r'member|patient|date_of_birth|dob|subscriber') THEN 'Member data'
    WHEN REGEXP_CONTAINS(d, r'provider|facility|tax_id|taxid|npi|ptan|billing|fax') THEN 'Provider data'
    WHEN REGEXP_CONTAINS(d, r'claim|eft|check|charge|date_of_service|amount|payment') THEN 'Claim / payment data'
    ELSE 'Other' END AS cause,
    REGEXP_CONTAINS(d, r'^(claim_number_incorrect|claim_id_incorrect|claimnumber_incorrect|claimid_incorrect|claim_no_match|claim_incorrect)$') AND NOT ok AS cnf
  FROM base
)

-- @query q1_weekly
-- Scorecard, status chips, bot-only success, human touch. 14 weeks x 2 accounts = 28 rows.
SELECT acct, CAST(wk AS STRING) AS wk, COUNT(*) AS calls,
  ROUND(100 * AVG(IF(ok, 1, 0)), 2) AS succ,
  ROUND(100 * AVG(IF(hh, 1, 0)), 1) AS human_touch_pct,
  ROUND(100 * AVG(IF(ok AND NOT hh, 1, 0)), 1) AS bot_only_success_pct
FROM cz GROUP BY 1, 2 ORDER BY 1, 2 DESC

-- @query q2_payers
-- Top payers by volume, last week vs the 2 weeks before. Take the top 30 by n0.
SELECT acct, payer,
  COUNTIF(wk = '{week_start}') n0, ROUND(100 * SAFE_DIVIDE(COUNTIF(wk = '{week_start}' AND ok), COUNTIF(wk = '{week_start}')), 1) sr0,
  COUNTIF(wk = '{prev_week}') n1, ROUND(100 * SAFE_DIVIDE(COUNTIF(wk = '{prev_week}' AND ok), COUNTIF(wk = '{prev_week}')), 1) sr1,
  COUNTIF(wk = '{prev2_week}') n2, ROUND(100 * SAFE_DIVIDE(COUNTIF(wk = '{prev2_week}' AND ok), COUNTIF(wk = '{prev2_week}')), 1) sr2,
  COUNTIF(wk = '{week_start}' AND hh) h0, COUNTIF(wk = '{prev_week}' AND hh) h1
FROM cz WHERE wk >= '{prev2_week}' GROUP BY 1, 2
HAVING n0 >= 25 OR n1 >= 60 ORDER BY n0 DESC LIMIT 50

-- @query q3_causes
-- Failure causes, last 4 weeks / last week / week before. Plus the _TOTAL row per account.
SELECT acct, cause,
  COUNTIF(wk >= '{four_wk_start}') n4, COUNTIF(wk = '{week_start}') n0, COUNTIF(wk = '{prev_week}') n1
FROM cz WHERE wk >= '{four_wk_start}' AND NOT ok GROUP BY 1, 2
UNION ALL
SELECT acct, '_TOTAL', COUNTIF(wk >= '{four_wk_start}'), COUNTIF(wk = '{week_start}'), COUNTIF(wk = '{prev_week}')
FROM cz WHERE wk >= '{four_wk_start}' GROUP BY 1
UNION ALL
SELECT acct, '_SUCCESS', COUNTIF(wk >= '{four_wk_start}' AND ok), COUNTIF(wk = '{week_start}' AND ok), COUNTIF(wk = '{prev_week}' AND ok)
FROM cz WHERE wk >= '{four_wk_start}' GROUP BY 1
ORDER BY 1, 3 DESC

-- @query q4_scripts
-- Success by script, last week vs week before vs the prior 4 weeks.
, s AS (SELECT document_id, customer_id, ANY_VALUE(name) name FROM `superbill-a35cd.analytics.scripts` GROUP BY 1, 2)
SELECT cz.acct, COALESCE(s.name, cz.scriptId) script,
  COUNTIF(wk = '{week_start}') n0, ROUND(100 * SAFE_DIVIDE(COUNTIF(wk = '{week_start}' AND ok), COUNTIF(wk = '{week_start}')), 1) s0,
  COUNTIF(wk = '{prev_week}') n1, ROUND(100 * SAFE_DIVIDE(COUNTIF(wk = '{prev_week}' AND ok), COUNTIF(wk = '{prev_week}')), 1) s1,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(wk BETWEEN '{prior4_start}' AND '{prev_week}' AND ok), COUNTIF(wk BETWEEN '{prior4_start}' AND '{prev_week}')), 1) s_prior4,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(wk = '{week_start}' AND hh), COUNTIF(wk = '{week_start}')), 1) human0
FROM cz LEFT JOIN s ON s.document_id = cz.scriptId
  AND s.customer_id = IF(cz.acct = 'Adonis', '04cUJE4kOKYmTRqYTOGB', 'opJOtSzs630NfDFLx6Q2')
WHERE wk >= '{prior4_start}' GROUP BY 1, 2 HAVING n0 >= 20 OR n1 >= 50 ORDER BY 1, n0 DESC

-- @query q5_claim_not_found
SELECT payer, acct, COUNTIF(wk >= '{four_wk_start}') n4, COUNTIF(wk >= '{four_wk_start}' AND cnf) cnf4,
  COUNTIF(wk = '{week_start}' AND cnf) cnf0
FROM cz WHERE wk >= '{four_wk_start}' GROUP BY 1, 2 HAVING cnf4 >= 5 ORDER BY cnf4 DESC LIMIT 10

-- @query q6_payer_causes
-- Driver research: which payer x cause moved week over week.
SELECT acct, payer, cause, COUNTIF(wk = '{week_start}') n0, COUNTIF(wk = '{prev_week}') n1,
  COUNTIF(wk = '{week_start}') - COUNTIF(wk = '{prev_week}') delta
FROM cz WHERE wk >= '{prev_week}' AND NOT ok
GROUP BY 1, 2, 3 HAVING n0 >= 12 OR n1 >= 12 ORDER BY ABS(delta) DESC LIMIT 50

-- @query q7_swaps
-- Phone swap list: Adonis lines with 20+ number fails and a line for the same payer that is 15+ pts better.
, nm AS (SELECT customer_id, ARRAY_AGG(TRIM(name) ORDER BY timestamp DESC LIMIT 1)[OFFSET(0)] AS client
         FROM `superbill-a35cd.analytics.robodialers` GROUP BY 1),
sd AS (
  SELECT UPPER(TRIM(c.inputs_payerName)) payer_u, RIGHT(REGEXP_REPLACE(c.call_to, r'\D', ''), 10) AS to10,
    COUNT(*) n, AVG(IF(COALESCE(a.ok, FALSE), 1, 0)) sr
  FROM `superbill-a35cd.analytics.calls` c
  LEFT JOIN nm USING (customer_id)
  LEFT JOIN (SELECT call_id, LOGICAL_OR(outcome = 'Success') ok FROM `superbill-a35cd.analytics.attempts`
             WHERE start >= TIMESTAMP_SUB(TIMESTAMP('{swap_start}'), INTERVAL 10 DAY) GROUP BY 1) a USING (call_id)
  WHERE c.completed AND c.completedAt >= TIMESTAMP('{swap_start}') AND c.completedAt < TIMESTAMP('{week_end}')
    AND c.call_to IS NOT NULL
    AND NOT REGEXP_CONTAINS(LOWER(COALESCE(nm.client, '')), r'test|demo|sandbox|deterministic|internal|superdial|prod-ops')
  GROUP BY 1, 2 HAVING n >= 30),
best AS (SELECT * FROM sd QUALIFY ROW_NUMBER() OVER (PARTITION BY payer_u ORDER BY sr DESC, n DESC) = 1),
cur AS (
  SELECT acct, payer, RIGHT(REGEXP_REPLACE(call_to, r'\D', ''), 10) AS to10, COUNT(*) n4, AVG(IF(ok, 1, 0)) sr4,
    COUNTIF(NOT ok AND cause IN ('Bad number', 'Wrong department', 'Stuck in IVR')) nf,
    COUNTIF(NOT ok AND cause = 'Bad number') dead, COUNTIF(NOT ok AND cause = 'Wrong department') wd,
    COUNTIF(NOT ok AND cause = 'Stuck in IVR') ivr,
    COUNTIF(wk = '{week_start}') n0, ROUND(100 * SAFE_DIVIDE(COUNTIF(wk = '{week_start}' AND ok), COUNTIF(wk = '{week_start}'))) sr0
  FROM cz WHERE wk >= '{four_wk_start}' AND call_to IS NOT NULL GROUP BY 1, 2, 3 HAVING n4 >= 50)
SELECT cur.acct, cur.payer, cur.to10 AS cur_number, n4, ROUND(100 * sr4) sr4, nf, dead, wd, ivr, n0, sr0,
  best.to10 AS best_number, ROUND(100 * best.sr) best_sr, best.n best_n, ROUND(nf * best.sr) back
FROM cur JOIN best ON best.payer_u = cur.payer
WHERE best.to10 != cur.to10 AND best.sr - sr4 >= 0.15 AND nf >= 20
ORDER BY back DESC LIMIT 15
