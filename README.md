# Steps vs. Listening

**Do I listen to more music on days I walk more?**

I almost always have headphones in when I'm outside, so I expected the days I walk a lot to also be the days I listen to a lot of music. This project checks that against three years of my own data: the step counts my iPhone has been recording and my full Spotify listening history.

## Data

| Source | What I used | Period |
|---|---|---|
| Apple Health (iPhone, no watch) | step counts, summed per day and per hour | Nov 2023 – Nov 2026 |
| Spotify Extended Streaming History | every play with its timestamp and length, turned into minutes per day and per hour | Apr 2019 – Dec 2026 |

The analysis uses the **1,119 days** where both sources overlap (5 Nov 2023 – 28 Nov 2026).

The raw exports are not in this repo. The Health export is ~170 MB and has other health records in it, and the Spotify files include IP addresses and every song I played. The scripts in `scripts/` turn them into the small CSVs in `data/`, which only hold totals per day and hour.

## First results

**At the day level, no.** Days with more steps don't have more listening (Spearman ρ = −0.02, p = 0.53). It's the same on weekdays and weekends, and the same if I only count plays on my phone.

![Each dot is one day](figures/steps_vs_minutes_scatter.png)

Splitting the days into four equal groups by steps, the most-walking and least-walking days both come out at a median of 87 minutes. The middle groups listen a bit more.

![Listening by step quartile](figures/listening_by_step_quartile.png)

**At the hour level, yes.** Looking only at waking hours (08:00–23:59), music is playing in 41% of hours where I took 500+ steps, compared with 16% of hours where I barely moved (<100 steps).

![Music share by hourly steps](figures/music_share_by_hourly_steps.png)

So walking doesn't seem to add music to my day. It changes *when* I listen: the music moves to the hours I'm on my feet. The daily curves of steps and listening have almost the same shape.

![Hour of day profile](figures/hour_of_day_profile.png)

### Things to keep in mind
- Steps are only counted when the phone is on me. An hour with <100 steps can also mean the phone was on a desk, and then I'm probably not listening on it either. That could make the hourly gap look bigger than it really is.
- Time of day affects both walking and listening. Leaving out the night hours helps, but it doesn't fully remove that effect.

## Next steps
- [ ] Compare exam weeks and holidays using Sabancı's academic calendar
- [ ] Check whether *what* I listen to (artists, skips, shuffle) changes on walking hours
- [ ] Control for hour of day and weekday properly (e.g. a regression)
- [ ] Hypothesis tests for the hourly result

## Repo layout

```
data/       cleaned daily / hourly CSVs + daily_merged.csv
figures/    charts used above
scripts/
  prepare_steps.py     Apple Health export.xml  -> data/daily_steps.csv, hourly_steps.csv
  prepare_spotify.py   Spotify JSON files       -> data/daily_listening.csv, hourly_listening.csv
  analysis.py          merges both, prints the numbers, draws the figures
```

## Running it

```bash
pip install -r requirements.txt
python scripts/prepare_steps.py path/to/apple_health_export/export.xml
python scripts/prepare_spotify.py "path/to/Spotify Extended Streaming History"
python scripts/analysis.py
```

DSA 210 course project, Sabancı University, Fall 2026.
