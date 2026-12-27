create or replace table daily as
select day, platform, count(*) as n,
  avg(past_six::int) as past_six, avg(stopped_at_six::int) as stopped_at_six,
  avg(activated_24h::int) as activated, avg(practised_d1_7::int) as back_d1_7,
  avg(paid_14d::int) as paid_14d,
  sum((past_six and activated_24h)::int) / nullif(sum(past_six::int),0)::double as activated_if_past_six,
  sum(past_six::int) as n_past_six, sum((past_six and activated_24h)::int) as k_act
from outcomes group by all order by platform, day;
