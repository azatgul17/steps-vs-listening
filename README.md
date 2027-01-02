# Steps vs. Listening

**Do I listen to more music when I walk more?**

Azat Gül · DSA 210, Sabancı University, Fall 2026

I almost always have headphones in when I'm outside, so my hypothesis was simple: **the more I walk in a day, the more music I listen to.** I tested it with three years of my own data: my iPhone's step counts and my full Spotify history.

**Short answer: no.** Days with more steps don't have more music. Music is on more often in the *hours* I walk, but mostly before and after the walk, not during it. The one exception is the summer of 2025, which I spent in Maryland on a Work and Travel program.

![How often music is on: Maryland vs the rest](figures/maryland_vs_rest.png)

## Data

| Source | What I used | Period |
|---|---|---|
| Apple Health (iPhone, no watch) | step counts | Nov 2023 – Nov 2026 |
| Spotify Extended Streaming History | every play with its time and length | Apr 2019 – Dec 2026 |

The analysis uses the **1,119 days** where both overlap. The raw exports are not in this repo, because they include other health records, IP addresses and every song I played. `data/` only has totals per day and hour, plus one row per walk (date only) saying whether music was on around it. Every column is explained in [`data/README.md`](data/README.md).

## What I found

### 1. More steps in a day doesn't mean more music

There is no trend between daily steps and daily listening (Spearman ρ = −0.01, p = 0.83). It's the same on weekdays and weekends.

![Each dot is one day](figures/steps_vs_minutes_scatter.png)

### 2. But the hours I walk have more music

Maybe I just walk and listen more in the evening? To rule that out, I compared walking hours (100+ steps) with still hours **at the same clock hour**. Walking hours have more music in all 16 hours from 08:00 to 23:00 (Cochran–Mantel–Haenszel test, p < 0.001), and on 77% of days.

![Walking vs still at the same hour](figures/music_share_same_hour.png)

An hour with 0 steps can also mean the phone was on a desk. Keeping only hours with at least 1 step, the gap shrinks from 21 to **13 percentage points** (95% CI 10–15), but walking is still ahead in 16 of 16 hours.

### 3. The music is around the walk, not during it

An hour with 100 steps is mostly not walking, so I looked minute by minute. In those hours music was on (on my phone) in 8% of walking minutes and 14% of minutes with no steps. Across 1,097 walks, music doesn't start when I set off. It drops from about 10% to 3%, and is back half an hour later.

![Music around the start of a walk](figures/music_around_walk_start.png)

### 4. Except in Maryland

That summer I was mostly on my own, with headphones in on the way to work. Music was on in **25%** of my walking minutes, against **5%** for the rest of the three years (the chart at the top). It is only 100 days, so the number is less certain (95% CI 18–33%), but even the low end is far above 5%.

It isn't a summer habit: on the same dates in 2024 and 2026, music was on in 3% and 6% of my walking minutes. It isn't just a few unusual days either: without the 10 days with the most walking music, Maryland is still at 16%.

**So how many steps I take says little about my music. Where I am and what my days look like seems to matter more.** I started this project assuming Maryland was how I always am.

## Limitations

- Steps only count when the phone is on me, and the iPhone saves them in blocks of up to about 10 minutes, so the minute-level numbers are estimates.
- In Maryland I mostly went to work by bike. Cycling doesn't count as steps, so music on the bike ends up in the "no steps" minutes.
- Hours of the same day aren't independent, so the hourly p-values are too optimistic. The confidence intervals resample whole days to allow for this.
- This is one person and no experiment. It shows what goes together, not what causes what. I also noticed the jump in summer 2025 in the data first and then recognised it as Maryland, so that part is an observation, not a test I planned.
- Times are local (Istanbul, and Maryland for that summer). Trips of a few days are left in Istanbul time.

<details>
<summary><b>More checks and charts</b></summary>

**Step quartiles.** The least and most active days have a median of 87 and 91 minutes of music, the two middle groups 120 and 102 (Kruskal–Wallis p < 0.001). Comparing days only within the same three months makes this weaker (p = 0.017), so part of it is timing.

![Listening by step quartile](figures/listening_by_step_quartile.png)

**Cut-offs.** 100 steps for "walking" and 1 minute for "music" are my own choice. With 50, 100 or 200 steps and 1 or 5 minutes, walking hours are ahead in 16 of 16 clock hours every time ([table](data/robustness_thresholds.csv)).

![Music share by hourly steps](figures/music_share_by_hourly_steps.png)

**Time of day.** Average steps and average listening follow a similar curve, which is why I compared the same clock hours.

![Hour of day profile](figures/hour_of_day_profile.png)

**Over the years.** The hourly gap (hours with 1+ steps) grew from 5.0 points in 2024 to 16.1 in 2025 and 20.6 in 2026 ([table](data/gap_by_year.csv)). Minute by minute, walking is only on top in the quarters of the Maryland summer.

![Walking and no-step minutes by quarter](figures/walking_music_by_quarter.png)

</details>

## Repo layout

```
data/      cleaned CSVs and result tables
figures/   charts used above
scripts/
  prepare_steps.py    Health export -> step CSVs
  prepare_spotify.py  Spotify files -> listening CSVs
  prepare_minutes.py  both exports -> minute-level CSVs
  local_time.py       Istanbul / Maryland clock
  analysis.py         all numbers and figures
```

To redo the analysis from the CSVs in `data/`:

```bash
pip install -r requirements.txt
python scripts/analysis.py
```

The `prepare_*` scripts need the raw exports, so they only run on my computer. How to call each one is written at the top of the file.

---

<sub>AI tools (Claude) helped with the code, the analysis and the writing. The question, the data and the story behind it are mine.</sub>
