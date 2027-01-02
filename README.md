# Steps vs. Listening

**Do I listen to more music on days I walk more?**

I almost always have headphones in when I'm outside, so I expected the days I walk a lot to also be the days I listen to a lot of music. This project checks that against three years of my own data: the step counts my iPhone has been recording and my full Spotify listening history.

## Data

| Source | What I used | Period |
|---|---|---|
| Apple Health (iPhone, no watch) | step counts, summed per day and per hour | Nov 2023 – Nov 2026 |
| Spotify Extended Streaming History | every play with its timestamp and length, turned into minutes per day and per hour | Apr 2019 – Dec 2026 |

The analysis uses the **1,119 days** where both sources overlap (5 Nov 2023 – 28 Nov 2026).

The raw exports are not in this repo. The Health export is ~170 MB and has other health records in it, and the Spotify files include IP addresses and every song I played. The scripts in `scripts/` turn them into the small CSVs in `data/`, which hold totals per day and hour, plus one row per walk (date only) saying whether music was on before and after it started.

## Results

**At the day level, no.** Days with more steps don't have more listening (Spearman ρ = −0.01, p = 0.83). It's the same on weekdays and weekends, and the same if I only count plays on my phone.

![Each dot is one day](figures/steps_vs_minutes_scatter.png)

Splitting the days into four equal groups by steps, the least-walking and most-walking days come out at a median of 87 and 91 minutes. The two middle groups listen more (120 and 102 minutes), and that difference is unlikely to be chance (Kruskal–Wallis p < 0.001). Part of it is timing, since both my steps and my listening changed over the three years: comparing days only with others from the same three months makes the pattern weaker (p = 0.017). So there is no "more steps, more music" trend, but my very still and very active days are both a bit quieter.

![Listening by step quartile](figures/listening_by_step_quartile.png)

**At the hour level, yes.** Looking only at waking hours (08:00–23:59), steps and listening minutes in the same hour are positively correlated (ρ = 0.25). Music is playing in 41% of hours where I took 500+ steps, compared with 17% of hours where I barely moved (<100 steps).

![Music share by hourly steps](figures/music_share_by_hourly_steps.png)

Across the day, the average steps curve and the average listening curve have almost the same shape, so a fair question is whether this is just "evenings": I walk more and listen more later in the day.

![Hour of day profile](figures/hour_of_day_profile.png)

It isn't. Comparing walking hours with still hours **at the same clock hour**, walking hours have more music in all 16 hours from 08:00 to 23:00. The gap is largest in the morning, when I almost never listen unless I'm on the move. A Cochran–Mantel–Haenszel test stratified by hour gives χ² = 797 (p < 0.001).

![Walking vs still at the same hour](figures/music_share_same_hour.png)

The same holds inside a single day. On the median day, walking hours had music 23 percentage points more often than still hours, and walking hours came out ahead on 77% of days (Wilcoxon signed-rank, p < 0.001). Comparing within a day cancels out anything that affects the whole day, like weather or exam weeks.

The cut-offs above (100 steps for "walking", 1 minute for "music") are my own choice, so I re-ran the comparison with 50, 100 and 200 steps and with 1 and 5 minutes. In every combination walking hours have more music in 16 of 16 clock hours and on 69–79% of days. The full table is in [`data/robustness_thresholds.csv`](data/robustness_thresholds.csv).

**What if the phone was just on a desk?** An hour with 0 steps can mean I sat still, or that the phone wasn't on me. Keeping only hours with at least 1 step, the gap at the same clock hour drops from 21 to 13 percentage points (95% CI 10.4–14.6, resampling whole days), but walking hours are still ahead in 16 of 16 clock hours. So a good part of the gap comes from hours with no steps at all, and the rest doesn't. Numbers are in [`data/phone_with_me_check.csv`](data/phone_with_me_check.csv).

**Is the music on while I'm actually walking?** This one surprised me. An hour with 100+ steps is mostly not walking, so I looked inside those hours minute by minute. Music was playing on my phone in 8% of the minutes I was walking (60+ steps), but in 14% of the minutes with no steps. The difference holds when I only compare minutes from the same hour (−5.6 points, 95% CI −6.8 to −4.4).

The start of a walk shows the same thing. Across 1,097 walks, music doesn't switch on when I set off. It drops from about 10% to 3%, and is back to 12% half an hour later.

![Music around the start of a walk](figures/music_around_walk_start.png)

**Has this always been the case?** No, and one number for three years hides it. Using hours with at least 1 step, the gap at the same clock hour grew from 5.0 points in 2024 to 16.1 in 2025 and 20.6 in 2026 ([`data/gap_by_year.csv`](data/gap_by_year.csv)).

Looking at minutes instead, there is one period that goes the other way: the summer of 2025, which I spent in Maryland on a Work and Travel program. I was mostly on my own and had headphones in on the way to work. There, music was on in 25% of my walking minutes and 10% of the minutes with no steps. For the rest of the three years it is 5% and 14%. The Maryland number is less certain (95% CI 18–33%) because it is only 100 days.

![Maryland vs the rest](figures/maryland_vs_rest.png)

The same thing by quarter: the blue line is only on top during that summer.

![Walking and no-step minutes by quarter](figures/walking_music_by_quarter.png)

**So more steps don't mean more music, and most of the time I'm not listening while I walk.** Hours with some walking in them do have more music than hours without, but the music is on around the walk, not during it. The exception is the summer I spent mostly on my own in a new place. I started this project assuming that was how I always am.

### Limitations
- Steps are only counted when the phone is on me. An hour with <100 steps can also mean the phone was on a desk, and then I'm probably not listening on it either. Dropping the 0-step hours shrinks the gap by about 40%, so 13 points is the safer number to quote.
- Hours from the same day aren't independent, so the hourly p-values above are too optimistic; the 95% CI resamples whole days to allow for this. The direction of the result is very consistent though (16 of 16 clock hours, 77% of days).
- The iPhone saves steps in blocks of up to about 10 minutes, and I spread them evenly over the block, so the minute-level numbers are estimates.
- In Maryland I mostly went to work by bike. Cycling doesn't count as steps, so music on the bike ends up in the "no steps" minutes.
- Times are local: Istanbul, and Maryland for the summer of 2025. Short trips of a few days are left in Istanbul time.

## Repo layout

```
data/      cleaned daily and hourly CSVs
figures/   charts used above
scripts/
  prepare_steps.py    Health export -> step CSVs
  prepare_spotify.py  Spotify files -> listening CSVs
  prepare_minutes.py  both exports -> minute-level CSVs
  local_time.py       Istanbul / Maryland clock
  analysis.py         numbers and figures
```

## Running it

```bash
pip install -r requirements.txt
python scripts/prepare_steps.py <export.xml>
python scripts/prepare_spotify.py <spotify_folder>
python scripts/prepare_minutes.py <export.xml> <spotify_folder>
python scripts/analysis.py
```

---

Azat Gül · DSA 210, Sabancı University, Fall 2026
