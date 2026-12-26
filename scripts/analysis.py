"""First look: do I listen to more music on days I walk more?

Usage:
    python scripts/analysis.py

Reads the cleaned CSVs in data/, writes data/daily_merged.csv and the figures
in figures/, and prints the numbers used in the README.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
DATA, FIG = ROOT / "data", ROOT / "figures"
FIG.mkdir(exist_ok=True)

BLUE, ORANGE = "#257de0", "#f47230"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.titlesize": 13,
    "axes.titleweight": "bold", "axes.titlecolor": TEXT, "axes.titlelocation": "left",
})

# ---------- daily ----------
steps = pd.read_csv(DATA / "daily_steps.csv", parse_dates=["date"])
listen = pd.read_csv(DATA / "daily_listening.csv", parse_dates=["date"])

# Only the period covered by both sources. The first and last step days are
# partial (export started / ended mid-day), so they are dropped.
start = steps.date.min() + pd.Timedelta(days=1)
end = min(steps.date.max(), listen.date.max()) - pd.Timedelta(days=1)
days = pd.DataFrame({"date": pd.date_range(start, end)})
df = (days.merge(steps, on="date", how="left")
          .merge(listen, on="date", how="left"))
# a day missing from Spotify means I listened 0 minutes
df[["minutes", "phone_minutes", "plays"]] = df[["minutes", "phone_minutes", "plays"]].fillna(0)
df = df.dropna(subset=["steps"])
df["weekday"] = df.date.dt.day_name()
df["is_weekend"] = df.date.dt.dayofweek >= 5
df.to_csv(DATA / "daily_merged.csv", index=False, date_format="%Y-%m-%d")

print(f"Days analysed: {len(df)}  ({df.date.min().date()} -> {df.date.max().date()})")
print(f"Median steps/day: {df.steps.median():.0f}   median listening: {df.minutes.median():.0f} min")

for col in ["minutes", "phone_minutes"]:
    r, p = stats.pearsonr(df.steps, df[col])
    rho, p2 = stats.spearmanr(df.steps, df[col])
    print(f"steps vs {col:14s} Pearson r={r:.3f} (p={p:.2g})  Spearman rho={rho:.3f} (p={p2:.2g})")

for wk, g in df.groupby("is_weekend"):
    rho, p = stats.spearmanr(g.steps, g.minutes)
    print(f"  {'weekend' if wk else 'weekday'}: n={len(g)} Spearman rho={rho:.3f} (p={p:.2g})")

# step quartiles
df["step_group"] = pd.qcut(df.steps, 4, labels=["Lowest 25%", "Lower-middle", "Upper-middle", "Highest 25%"])
q = df.groupby("step_group", observed=True).agg(
    step_range=("steps", lambda s: f"{s.min():,.0f}-{s.max():,.0f}"),
    days=("steps", "size"),
    median_minutes=("minutes", "median"),
    mean_minutes=("minutes", "mean"),
)
print(q.round(1).to_string())

# low vs high quartile test
low = df.loc[df.step_group == "Lowest 25%", "minutes"]
high = df.loc[df.step_group == "Highest 25%", "minutes"]
u, p = stats.mannwhitneyu(high, low, alternative="greater")
print(f"Highest vs lowest quartile, Mann-Whitney (greater): p={p:.2g}")

# ---------- hourly ----------
hs = pd.read_csv(DATA / "hourly_steps.csv", parse_dates=["date"])
hl = pd.read_csv(DATA / "hourly_listening.csv", parse_dates=["date"])
grid = pd.MultiIndex.from_product([df.date, range(24)], names=["date", "hour"]).to_frame(index=False)
h = (grid.merge(hs, on=["date", "hour"], how="left")
         .merge(hl, on=["date", "hour"], how="left")
         .fillna(0))
h["walking"] = pd.cut(h.steps, [-1, 99, 499, np.inf], labels=["<100 steps", "100-499", "500+ steps"])
hw = h.groupby("walking", observed=True).agg(
    hours=("steps", "size"),
    listening_share=("minutes", lambda m: (m > 1).mean() * 100),
    mean_minutes=("minutes", "mean"),
)
print(hw.round(1).to_string())
# only waking hours (08-23) so sleep doesn't drive the difference
wake = h[h.hour.between(8, 23)]
hw2 = wake.groupby("walking", observed=True).agg(
    hours=("steps", "size"),
    listening_share=("minutes", lambda m: (m > 1).mean() * 100),
    mean_minutes=("minutes", "mean"),
)
print("Waking hours only (08:00-23:59):")
print(hw2.round(1).to_string())

profile = h.groupby("hour").agg(steps=("steps", "mean"), minutes=("minutes", "mean"))

# ---------- figures ----------
# 1. scatter
fig, ax = plt.subplots(figsize=(8, 5))
ax.scatter(df.steps / 1000, df.minutes, s=14, color=BLUE, alpha=0.35, linewidths=0)
x = np.linspace(df.steps.min(), df.steps.max(), 100)
slope, inter = np.polyfit(df.steps, df.minutes, 1)
ax.plot(x / 1000, inter + slope * x, color=TEXT, linewidth=2)
rho = stats.spearmanr(df.steps, df.minutes)[0]
ax.set_title("Each dot is one day")
ax.set_xlabel("Steps (thousands)")
ax.set_ylabel("Minutes of Spotify")
ax.text(0.99, 0.97, f"Spearman ρ = {rho:.2f}, n = {len(df)} days", transform=ax.transAxes,
        ha="right", va="top", color=TEXT2)
fig.tight_layout()
fig.savefig(FIG / "steps_vs_minutes_scatter.png", dpi=150)
plt.close(fig)

# 2. quartile bars
fig, ax = plt.subplots(figsize=(8, 4.5))
labels = [f"{g}\n({r} steps)" for g, r in zip(q.index, q.step_range)]
bars = ax.bar(labels, q.median_minutes, color=BLUE, width=0.6)
for b, v in zip(bars, q.median_minutes):
    ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.0f} min", ha="center", color=TEXT)
ax.set_title("Median listening time by how much I walked")
ax.set_ylabel("Minutes of Spotify per day")
ax.grid(axis="x", visible=False)
fig.tight_layout()
fig.savefig(FIG / "listening_by_step_quartile.png", dpi=150)
plt.close(fig)

# 3. hour-of-day profile: two small panels, same x, no dual axis
fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 5.5), sharex=True)
a1.plot(profile.index, profile.steps, color=BLUE, linewidth=2)
a1.set_title("Average steps per hour")
a2.plot(profile.index, profile.minutes, color=ORANGE, linewidth=2)
a2.set_title("Average Spotify minutes per hour")
a2.set_xticks(range(0, 24, 3))
a2.set_xticklabels([f"{h:02d}:00" for h in range(0, 24, 3)])
fig.tight_layout()
fig.savefig(FIG / "hour_of_day_profile.png", dpi=150)
plt.close(fig)

print("figures written")

# 4. waking hours: share of hours with music, by how much I walked that hour
fig, ax = plt.subplots(figsize=(8, 4.2))
bars = ax.bar(hw2.index.astype(str), hw2.listening_share, color=BLUE, width=0.55)
for b, v, n in zip(bars, hw2.listening_share, hw2.hours):
    ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.0f}%", ha="center", color=TEXT)
ax.set_title("Hours with music, by steps taken in that hour (08:00-23:59)")
ax.set_ylabel("% of hours with >1 min of Spotify")
ax.set_xlabel("Steps in the hour")
ax.set_ylim(0, 55)
ax.grid(axis="x", visible=False)
fig.tight_layout()
fig.savefig(FIG / "music_share_by_hourly_steps.png", dpi=150)
plt.close(fig)
