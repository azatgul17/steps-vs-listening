"""Turn the Apple Health export into daily and hourly step counts.

Usage:
    python scripts/prepare_steps.py path/to/apple_health_export/export.xml

The raw export is large and contains other health records, so it stays out of
the repo. Only the step totals are written to data/.
"""
import csv
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from local_time import to_local

OUT = Path(__file__).resolve().parent.parent / "data"


def main(export_path):
    daily = defaultdict(float)
    hourly = defaultdict(float)

    # iterparse keeps memory low; the file is ~170 MB
    for _, el in ET.iterparse(export_path, events=("end",)):
        if el.tag == "Record" and el.get("type") == "HKQuantityTypeIdentifierStepCount":
            # Apple writes every time in the phone's current zone, e.g. 2024-03-01 14:05:00 +0300
            start = to_local(datetime.strptime(el.get("startDate"), "%Y-%m-%d %H:%M:%S %z"))
            day = start.date().isoformat()
            value = float(el.get("value"))
            daily[day] += value
            hourly[(day, start.hour)] += value
        el.clear()

    OUT.mkdir(exist_ok=True)
    with open(OUT / "daily_steps.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "steps"])
        for d in sorted(daily):
            w.writerow([d, round(daily[d])])

    with open(OUT / "hourly_steps.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "hour", "steps"])
        for d, h in sorted(hourly):
            w.writerow([d, h, round(hourly[(d, h)])])

    print(f"{len(daily)} days, {min(daily)} -> {max(daily)}")


if __name__ == "__main__":
    main(sys.argv[1])
