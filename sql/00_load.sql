-- EdNet-KT4: 131,441,538 logged actions from 297,915 learners of the Santa TOEIC app.
-- {path} is the folder with the 20 parquet files. Timestamps were shifted by a fixed amount by the publisher.
create or replace table events as
select make_timestamp(timestamp*1000) as ts, action_type as action, item_id, source, platform, subject_id as user_id
from read_parquet('{path}/train-*.parquet');

create or replace table user_days as
select user_id, (ts + interval 9 hour)::date as day,
  count(*) filter (action='submit' and source is distinct from 'diagnosis') as practice
from events group by all;
