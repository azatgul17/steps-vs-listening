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
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data"


def main(export_path):
    daily = defaultdict(float)
    hourly = defaultdict(float)

    # iterparse keeps memory low; the file is ~170 MB
    for _, el in ET.iterparse(export_path, events=("end",)):
        if el.tag == "Record" and el.get("type") == "HKQuantityTypeIdentifierStepCount":
            start = el.get("startDate")  # e.g. 2024-03-01 14:05:00 +0300 (local time)
            value = float(el.get("value"))
            daily[start[:10]] += value
            hourly[(start[:10], int(start[11:13]))] += value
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
