-- One row per new learner: people whose first logged event is opening the placement test.
-- 20,490 learners whose log starts anywhere else are left out, because their real first day is unknown.
create or replace table new_learners as
with u as (
  select user_id,
    min(ts)                                                              as first_ts,
    arg_min(platform, ts)                                                as platform,
    arg_min(source, ts)                                                  as first_source,
    arg_min(action, ts)                                                  as first_action,
    count(distinct item_id) filter (action='submit' and source='diagnosis') as test_answers,
    max(ts) filter (action='submit' and source='diagnosis')              as test_last_ts,
    min(ts) filter (action='submit' and source is distinct from 'diagnosis') as first_practice_ts,
    min(ts) filter (action='pay')                                        as first_pay_ts,
    min(ts) filter (action='refund')                                     as first_refund_ts
  from events group by user_id)
select *, (first_ts + interval 9 hour)::date as day
from u where first_source='diagnosis' and first_action='enter';
