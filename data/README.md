# Data files

All files cover only me. "Waking hours" are 08:00–23:59. Times are local (Istanbul, and Maryland from 6 June to 15 September 2025).

## Cleaned data

| File | One row is | Columns |
|---|---|---|
| `daily_steps.csv` | a day | `steps` |
| `daily_listening.csv` | a day with at least one play | `minutes` on any device, `phone_minutes` on my phone, `plays` of 30+ seconds |
| `daily_merged.csv` | each day from 5 Nov 2023 to 28 Nov 2026 (used for the daily analysis) | the columns above, `weekday`, `is_weekend` |
| `hourly_steps.csv` | an hour with steps | `steps` |
| `hourly_listening.csv` | an hour with listening | `minutes`, `phone_minutes` |
| `hourly_minutes.csv` | a waking hour with 100+ steps | `walking_min` (minutes with 60+ steps), `no_step_min`, and how many of those minutes had music on my phone (`walking_music_min`, `no_step_music_min`) |
| `walk_starts.csv` | a walk of 500+ steps | 1 if music was on that many minutes before (`-30`) or after (`+30`) the start, 0 if not |

Hours and days that are missing from a file had no steps or no listening.

## Result tables

Written by `scripts/analysis.py`. Columns ending in `_lo` and `_hi`, or called "95% CI", are 95% confidence intervals from resampling whole days.

| File | What it shows |
|---|---|
| `robustness_thresholds.csv` | the hourly result with other step and minute cut-offs |
| `phone_with_me_check.csv` | the hourly result with and without the hours that have 0 steps |
| `gap_by_year.csv` | the hourly result for each year |
| `walking_minutes_by_quarter.csv` | % of walking and no-step minutes with music, every three months |
| `maryland_vs_rest.csv` | the same for my summer in Maryland and the rest of the time |
| `same_dates_each_summer.csv` | the same for 7 June – 14 September of each year |
