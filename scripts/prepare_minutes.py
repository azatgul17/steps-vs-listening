"""Look inside the hour: is music on during the minutes I'm actually walking?

Usage:
    python scripts/prepare_minutes.py path/to/export.xml "path/to/Spotify Extended Streaming History"

Writes two files to data/ (no song names, no exact times of day for walks):
- hourly_minutes.csv  for each waking hour with 100+ steps: minutes spent walking /
                      with no steps, and how many of those minutes had music
- walk_starts.csv     one row per walk: was music on 30 min before ... 30 min after it began

Notes
- The iPhone stores steps in short blocks (up to ~10 minutes). Steps are spread
  evenly over the block, so a "minute" here is an estimate, not an exact count.
- Walking minute = 60+ steps in that minute. No-step minute = no steps recorded.
- Only plays on my phone count, because that's what I carry while walking.
- A walk = 500+ steps at 30+ steps/min, with pauses of at most 5 minutes, after
  at least 30 minutes without any steps.
"""
import bisect
import csv
import glob
import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from local_time import HOME, to_local
from prepare_spotify import is_phone

OUT = Path(__file__).resolve().parent.parent / "data"
FIRST = datetime(2023, 11, 5, tzinfo=HOME).timestamp()  # same period as analysis.py
LAST = datetime(2026, 11, 29, tzinfo=HOME).timestamp()  # exclusive
OFFSETS = range(-30, 31, 5)


def read_steps(path):
    """Step blocks as (start, end, steps), times in unix seconds."""
    blocks = []
    for _, el in ET.iterparse(path, events=("end",)):
        if el.tag == "Record" and el.get("type") == "HKQuantityTypeIdentifierStepCount":
            a, b = (datetime.strptime(el.get(k), "%Y-%m-%d %H:%M:%S %z").timestamp()
                    for k in ("startDate", "endDate"))
            blocks.append((a, b, float(el.get("value"))))
        el.clear()
    return sorted(blocks)


def read_music(folder):
    """Phone plays merged into non-overlapping (start, end) stretches."""
    plays = []
    for f in glob.glob(str(Path(folder) / "Streaming_History_Audio_*.json")):
        for r in json.load(open(f, encoding="utf-8")):
            if r["ms_played"] > 0 and is_phone(r["platform"]):
                end = datetime.strptime(r["ts"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
                plays.append((end - r["ms_played"] / 1000, end))
    merged = []
    for a, b in sorted(plays):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def split_by_minute(a, b):
    """Yield (minute number, seconds) for the stretch a-b."""
    while a < b:
        m = int(a // 60)
        end = min((m + 1) * 60, b)
        yield m, end - a
        a = end


def main(export_path, spotify_folder):
    blocks = read_steps(export_path)
    music = read_music(spotify_folder)
    OUT.mkdir(exist_ok=True)

    # ---------- every minute ----------
    steps = defaultdict(float)
    for a, b, v in blocks:
        b = max(b, a + 1)
        for m, sec in split_by_minute(a, b):
            steps[m] += v * sec / (b - a)
    playing = defaultdict(float)
    for a, b in music:
        for m, sec in split_by_minute(a, b):
            playing[m] += sec / 60

    with open(OUT / "hourly_minutes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "hour", "walking_min", "walking_music_min", "no_step_min", "no_step_music_min"])
        for start in range(int(FIRST // 60), int(LAST // 60), 60):
            t = to_local(datetime.fromtimestamp(start * 60, timezone.utc))
            minutes = range(start, start + 60)
            if t.hour < 8 or sum(steps.get(m, 0) for m in minutes) < 100:
                continue
            walking = [m for m in minutes if steps.get(m, 0) >= 60]
            still = [m for m in minutes if m not in steps]
            w.writerow([t.date().isoformat(), t.hour,
                        len(walking), round(sum(playing.get(m, 0) for m in walking), 1),
                        len(still), round(sum(playing.get(m, 0) for m in still), 1)])

    # ---------- around the start of each walk ----------
    walks = []
    for a, b, v in blocks:
        if walks and a - walks[-1][1] <= 5 * 60:
            walks[-1][1] = max(walks[-1][1], b)
            walks[-1][2] += v
        else:
            walks.append([a, b, v])
    starts = [s[0] for s in music]

    def music_on(t):
        i = bisect.bisect_right(starts, t) - 1
        return int(i >= 0 and music[i][1] > t)

    n = 0
    with open(OUT / "walk_starts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date"] + [f"{o:+d}" for o in OFFSETS])
        for before, (a, b, v) in zip(walks, walks[1:]):
            t = to_local(datetime.fromtimestamp(a, timezone.utc))
            if (FIRST <= a < LAST and 8 <= t.hour <= 22 and a - before[1] >= 30 * 60
                    and v >= 500 and v / max((b - a) / 60, 1) >= 30):
                w.writerow([t.date().isoformat()] + [music_on(a + o * 60) for o in OFFSETS])
                n += 1
    print(f"{len(blocks)} step blocks, {n} walks")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
