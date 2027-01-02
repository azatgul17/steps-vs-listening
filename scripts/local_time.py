"""Clock time where I actually was.

Both exports can be read as exact moments, but to talk about "mornings" or
"evenings" they need my local time. I live in Istanbul and spent the summer of
2025 in Maryland (Work and Travel), 7 hours behind. The switch dates are the
first play in the US and the first play back in Türkiye in the Spotify export.
Short trips of a few days are left in Istanbul time.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

HOME = ZoneInfo("Europe/Istanbul")
MARYLAND = ZoneInfo("America/New_York")
US_START = datetime(2025, 6, 6, 16, 16, tzinfo=timezone.utc)
US_END = datetime(2025, 9, 15, 3, 58, tzinfo=timezone.utc)


def to_local(t):
    """t: datetime with a time zone -> the same moment on my local clock."""
    return t.astimezone(MARYLAND if US_START <= t < US_END else HOME)
