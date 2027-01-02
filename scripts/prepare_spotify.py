"""Turn Spotify's Extended Streaming History into daily and hourly listening time.

Usage:
    python scripts/prepare_spotify.py "path/to/Spotify Extended Streaming History"

The raw JSON files include IP addresses and every track I played, so they stay
out of the repo. Only listening minutes per day / hour are written to data/.

Notes
- `ts` in the export is the moment a track *stopped*, in UTC. The start time is
  ts - ms_played. Times are converted to my local time (see local_time.py).
- A play that runs over an hour boundary is split between the two hours.
- "phone" = plays on my phone (iOS / Android phone). Tablet and desktop plays
  are counted in the total but not in phone minutes, because I only carry the
  phone while walking.
- Podcasts are included in the total (they are a tiny share).
"""
import csv
import glob
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from local_time import to_local

OUT = Path(__file__).resolve().parent.parent / "data"


def is_phone(platform):
    p = (platform or "").lower()
    if "tablet" in p:
        return False
    return p.startswith("ios") or p.startswith("android")


def main(folder):
    files = sorted(glob.glob(str(Path(folder) / "Streaming_History_Audio_*.json")))
    rows = [r for f in files for r in json.load(open(f, encoding="utf-8"))]

    daily_min = defaultdict(float)
    daily_phone = defaultdict(float)
    daily_plays = defaultdict(int)
    hourly_min = defaultdict(float)
    hourly_phone = defaultdict(float)

    for r in rows:
        ms = r["ms_played"]
        if ms <= 0:
            continue
        end = datetime.strptime(r["ts"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        start = end - timedelta(milliseconds=ms)
        phone = is_phone(r["platform"])

        # count a "play" only if it lasted at least 30 s (Spotify's own rule)
        if ms >= 30_000:
            daily_plays[to_local(start).date().isoformat()] += 1

        # walk through the play hour by hour
        t = start
        while t < end:
            next_hour = (t + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
            chunk_end = min(next_hour, end)
            minutes = (chunk_end - t).total_seconds() / 60
            local = to_local(t)
            d, h = local.date().isoformat(), local.hour
            daily_min[d] += minutes
            hourly_min[(d, h)] += minutes
            if phone:
                daily_phone[d] += minutes
                hourly_phone[(d, h)] += minutes
            t = chunk_end

    OUT.mkdir(exist_ok=True)
    with open(OUT / "daily_listening.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "minutes", "phone_minutes", "plays"])
        for d in sorted(daily_min):
            w.writerow([d, round(daily_min[d], 1), round(daily_phone[d], 1), daily_plays[d]])

    with open(OUT / "hourly_listening.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "hour", "minutes", "phone_minutes"])
        for d, h in sorted(hourly_min):
            w.writerow([d, h, round(hourly_min[(d, h)], 1), round(hourly_phone[(d, h)], 1)])

    print(f"{len(rows)} plays, {len(daily_min)} days, {min(daily_min)} -> {max(daily_min)}")


if __name__ == "__main__":
    main(sys.argv[1])
