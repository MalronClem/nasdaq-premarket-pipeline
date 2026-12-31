with morning as (
    select *
    from {{ ref("bars_1m") }}
    where
        time(ts_event, "America/New_York") >= "09:30:00"
        and time(ts_event, "America/New_York") < "12:00:00"
),

summary as (
    select
        session_date,
        max(high) as morning_high,
        min(low) as morning_low,
        min_by(open, ts_event) as morning_open
    from morning
    group by session_date
),

ranges as (
    select
        *,
        (morning_high - morning_low) / morning_open * 100 as morning_range_pct
    from summary
)

select
    *,
    lag(morning_range_pct) over (order by session_date) as previous_morning_range_pct

from ranges
