-- Outcomes with fixed windows, so early and late cohorts are compared fairly.
create or replace table outcomes as
with back as (
  select n.user_id, count(*) > 0 as returned
  from new_learners n join user_days d using (user_id)
  where d.practice > 0 and d.day between n.day + 1 and n.day + 7
  group by 1)
select n.*,
  test_answers >= 7                                                        as past_six,
  test_answers = 6                                                         as stopped_at_six,
  coalesce(first_practice_ts <= first_ts + interval 24 hour, false)        as activated_24h,
  coalesce(b.returned, false)                                              as practised_d1_7,
  coalesce(first_pay_ts <= first_ts + interval 14 day, false)              as paid_14d,
  coalesce(first_refund_ts <= first_ts + interval 28 day, false)           as refunded_28d
from new_learners n left join back b using (user_id);
