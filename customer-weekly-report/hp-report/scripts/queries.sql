-- Health Prime weekly report queries (BigQuery, run in Hex). Copied from the 12/07 Hex cells "HP 1207 - ...".
-- Placeholders: {cid} {week_start} {week_end} {four_start} {prior4_start} {prior_end} {bucket_case}
-- Every query returns aggregated rows or opaque IDs only. No patient fields.

-- @query base
-- Claims in batches due {four_start} - {week_end} ET, by week/due/payer/phone/outcome. Chunked psv:
-- wk|due|payer|phone|status|err_cat|err_code|reason|n|dial_src|sent_phone
with calls as (
  select * from `superbill-a35cd.analytics.calls`
  where customer_id = '{cid}'
  qualify row_number() over (partition by call_id order by timestamp desc) = 1
),
batches as (
  select document_id, dueDate, cancelled from `superbill-a35cd.analytics.batches`
  qualify row_number() over (partition by document_id order by timestamp desc) = 1
),
last_attempt as (
  select a.call_id, a.outcome, a.to_number,
    coalesce(a.callAuditResults_mainFailureReason, a.mainFailureReason) failure_reason,
    a.customer_error_category err_cat, a.customer_error_code err_code,
    row_number() over (partition by a.call_id order by a.end_time desc) rn
  from `superbill-a35cd.analytics.attempts` a
  where a.customer_id = '{cid}'
    and a.outcome in ('Success','Failure') and a.start is not null and a.end_time is not null
),
agg as (
  select
    cast(date_trunc(date(timestamp(b.dueDate), 'America/New_York'), week(monday)) as string) wk,
    cast(date(timestamp(b.dueDate), 'America/New_York') as string) due_date,
    regexp_replace(replace(trim(coalesce(c.inputs_payerName, '')), '|', '/'), r'[\r\n]+', ' ') payer_raw,
    right(regexp_replace(coalesce(la.to_number, c.call_to, ''), r'[^0-9]', ''), 10) phone,
    case when la.call_id is null then 'Open' else la.outcome end status,
    coalesce(la.err_cat, '') err_cat, coalesce(la.err_code, '') err_code, coalesce(la.failure_reason, '') reason,
    coalesce(c.dialed_source, '') dial_src,
    right(regexp_replace(coalesce(c.payer_lookup_input_phone_number, c.toReplaced_givenPhoneNumber, c.call_to, ''), r'[^0-9]', ''), 10) sent_phone,
    count(*) n
  from calls c
  join batches b on c.batchId = b.document_id
  left join last_attempt la on la.call_id = c.call_id and la.rn = 1
  where coalesce(b.cancelled, false) = false
    and coalesce(c.cancelled, false) = false
    and date(timestamp(b.dueDate), 'America/New_York') between '{four_start}' and '{week_end}'
  group by 1,2,3,4,5,6,7,8,9,10
),
lines as (
  select concat(wk,'|',due_date,'|',payer_raw,'|',phone,'|',status,'|',err_cat,'|',err_code,'|',reason,'|',cast(n as string),'|',dial_src,'|',sent_phone) line,
    row_number() over (order by wk, due_date, payer_raw, phone, status, err_code) rn
  from agg
)
select div(rn - 1, 350) chunk, count(*) n_lines, string_agg(line, '\n' order by rn) psv
from lines group by 1 order by 1

-- @query missing
-- Claims in batches due {week_start} - {week_end} whose final attempt failed on a missing input. Opaque IDs only. Chunked psv:
-- call_id|batch_id|due|payer|called|code|reason
with calls as (
  select * from `superbill-a35cd.analytics.calls`
  where customer_id = '{cid}'
  qualify row_number() over (partition by call_id order by timestamp desc) = 1
),
batches as (
  select document_id, dueDate, cancelled from `superbill-a35cd.analytics.batches`
  qualify row_number() over (partition by document_id order by timestamp desc) = 1
),
la as (
  select a.call_id, a.outcome, a.to_number,
    coalesce(a.callAuditResults_mainFailureReason, a.mainFailureReason, '') reason,
    coalesce(a.customer_error_category, '') err_cat, coalesce(a.customer_error_code, '') err_code
  from `superbill-a35cd.analytics.attempts` a
  where a.customer_id = '{cid}'
    and a.outcome in ('Success','Failure') and a.start is not null and a.end_time is not null
  qualify row_number() over (partition by a.call_id order by a.end_time desc) = 1
),
x as (
  select concat(c.call_id,'|',c.batchId,'|',cast(date(timestamp(b.dueDate), 'America/New_York') as string),'|',
    regexp_replace(replace(trim(coalesce(c.inputs_payerName,'')),'|','/'), r'[\r\n]+', ' '),'|',
    right(regexp_replace(coalesce(la.to_number, c.call_to, ''), r'[^0-9]', ''), 10),'|',la.err_code,'|',la.reason) line,
    row_number() over (order by c.call_id) rn
  from calls c join batches b on c.batchId = b.document_id join la on la.call_id = c.call_id
  where coalesce(b.cancelled,false) = false and coalesce(c.cancelled,false) = false
    and date(timestamp(b.dueDate), 'America/New_York') between '{week_start}' and '{week_end}'
    and la.outcome = 'Failure'
    and ((la.err_cat = 'NOT_FOUND' and ends_with(la.err_code, '_MISSING'))
      or (la.err_code in ('OTHER','') and la.reason in ('missing_inputs','input_missing')))
)
select div(rn - 1, 300) chunk, count(*) n, string_agg(line, '\n' order by rn) psv from x group by 1 order by 1

-- @query payer_hist
-- Per normalized payer name: first-ever request date (all history), prior 4 weeks ({prior4_start} - {prior_end}) and this week.
-- Chunked psv: payer|first_seen|prior_requests|prior4_closed|prior4_success|wk_closed|wk_success
with calls as (
  select * from `superbill-a35cd.analytics.calls`
  where customer_id = '{cid}'
  qualify row_number() over (partition by call_id order by timestamp desc) = 1
),
batches as (
  select document_id, dueDate, cancelled from `superbill-a35cd.analytics.batches`
  qualify row_number() over (partition by document_id order by timestamp desc) = 1
),
la as (
  select a.call_id, a.outcome
  from `superbill-a35cd.analytics.attempts` a
  where a.customer_id = '{cid}' and a.outcome in ('Success','Failure') and a.start is not null and a.end_time is not null
  qualify row_number() over (partition by a.call_id order by a.end_time desc) = 1
),
x as (
  select regexp_replace(lower(trim(coalesce(c.inputs_payerName,''))), r'[\s|]+', ' ') payer,
    date(coalesce(timestamp(b.dueDate), c.createdAt), 'America/New_York') d,
    coalesce(b.cancelled,false) or coalesce(c.cancelled,false) cancelled,
    la.outcome
  from calls c left join batches b on c.batchId = b.document_id left join la on la.call_id = c.call_id
),
agg as (
  select payer,
    min(d) first_seen,
    countif(d < '{week_start}') prior_requests,
    countif(d between '{prior4_start}' and '{prior_end}' and not cancelled and outcome is not null) prior4_closed,
    countif(d between '{prior4_start}' and '{prior_end}' and not cancelled and outcome = 'Success') prior4_success,
    countif(d between '{week_start}' and '{week_end}' and not cancelled and outcome is not null) wk_closed,
    countif(d between '{week_start}' and '{week_end}' and not cancelled and outcome = 'Success') wk_success
  from x group by 1 having wk_closed > 0
),
lines as (
  select concat(payer,'|',cast(first_seen as string),'|',cast(prior_requests as string),'|',cast(prior4_closed as string),'|',cast(prior4_success as string),'|',cast(wk_closed as string),'|',cast(wk_success as string)) line,
    row_number() over (order by wk_closed desc, payer) rn
  from agg
)
select div(rn - 1, 400) chunk, count(*) n, string_agg(line, '\n' order by rn) psv from lines group by 1 order by 1

-- @query xclient
-- All customers, calls created in the last 60 days: final outcome by payer bucket and dialed number.
-- {bucket_case} comes from render_sql.py --buckets (the weak payers you pick after analyze.py). Aggregated only.
with calls as (
  select * from `superbill-a35cd.analytics.calls`
  where createdAt >= timestamp_sub(current_timestamp(), interval 60 day)
  qualify row_number() over (partition by call_id order by timestamp desc) = 1
),
la as (
  select a.call_id, a.outcome, a.to_number
  from `superbill-a35cd.analytics.attempts` a
  where a.start >= timestamp_sub(current_timestamp(), interval 70 day)
    and a.outcome in ('Success','Failure') and a.end_time is not null
  qualify row_number() over (partition by a.call_id order by a.end_time desc) = 1
),
x as (
  select case
{bucket_case}
    end bucket,
    c.customer_id = '{cid}' is_hp,
    right(regexp_replace(coalesce(la.to_number, ''), r'[^0-9]', ''), 10) phone,
    la.outcome
  from calls c join la on la.call_id = c.call_id
)
select bucket, phone, count(*) n, countif(outcome='Success') s, countif(not is_hp) n_other, countif(not is_hp and outcome='Success') s_other
from x where bucket is not null
group by 1,2 having n >= 5
order by bucket, n desc
