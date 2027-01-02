"""Do I listen to more music on days I walk more?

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

# Spearman only sees a steady up or down trend, so also test for *any* difference
# between the four groups, and compare the middle half with the two outer groups
kw, p = stats.kruskal(*[g.minutes for _, g in df.groupby("step_group", observed=True)])
middle = df.step_group.isin(["Lower-middle", "Upper-middle"])
print(f"Any difference between the 4 groups, Kruskal-Wallis: H={kw:.1f} (p={p:.2g})")
print(f"Median minutes: middle half {df[middle].minutes.median():.0f}, outer groups {df[~middle].minutes.median():.0f}")

# Same test after ranking each day only against days from the same 3 months,
# because both my steps and my listening drift over the years
period = df.date.dt.to_period("Q")
group_in_period = pd.qcut(df.groupby(period).steps.rank(pct=True), 4, labels=False)
minutes_rank = df.groupby(period).minutes.rank(pct=True)
kw, p = stats.kruskal(*[g for _, g in minutes_rank.groupby(group_in_period)])
print(f"  within the same 3 months: H={kw:.1f} (p={p:.2g})")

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

rho_h, p_h = stats.spearmanr(wake.steps, wake.minutes)
print(f"Hourly (08-23) steps vs minutes: Spearman rho={rho_h:.3f} (p={p_h:.2g})")

# Is it just that I both walk and listen more in the evening?
# Compare walking (100+ steps) and still (<100) hours *within the same clock hour*.
wake = wake.assign(walking=wake.steps >= 100, music=wake.minutes > 1)
by_hour = wake.groupby(["hour", "walking"]).music.mean().unstack() * 100
print(by_hour.round(1).to_string())
print(f"Clock hours where walking hours have more music: {(by_hour[True] > by_hour[False]).sum()} of {len(by_hour)}")

# Cochran-Mantel-Haenszel test, stratified by clock hour
num = var = 0.0
for _, s in wake.groupby("hour"):
    n = len(s)
    n1, m1 = s.walking.sum(), s.music.sum()
    a = (s.walking & s.music).sum()
    num += a - n1 * m1 / n
    var += n1 * (n - n1) * m1 * (n - m1) / (n * n * (n - 1))
cmh = num ** 2 / var
print(f"CMH chi2={cmh:.1f} (p={stats.chi2.sf(cmh, 1):.2g})")

# Same comparison inside each day, so day-level things (weather, exams...) cancel out
per_day = wake.groupby(["date", "walking"]).music.mean().unstack().dropna()
diff = (per_day[True] - per_day[False]) * 100
w_stat, w_p = stats.wilcoxon(diff)
print(f"Days with both kinds of hours: {len(diff)}; median difference {diff.median():.1f} pp; "
      f"walking hours had more music on {(diff > 0).mean() * 100:.0f}% of days; Wilcoxon p={w_p:.2g}")

# Robustness: does the result depend on the cut-offs I picked?
# "walking" = at least N steps in the hour, "music" = more than M minutes of Spotify
base = h[h.hour.between(8, 23)]
rows = []
for min_steps in (50, 100, 200):
    for min_minutes in (1, 5):
        t = base.assign(walking=base.steps >= min_steps, music=base.minutes > min_minutes)
        bh = t.groupby(["hour", "walking"]).music.mean().unstack()
        pdy = t.groupby(["date", "walking"]).music.mean().unstack().dropna()
        rows.append({
            "walking if steps >=": min_steps,
            "music if minutes >": min_minutes,
            "walking hours w/ music %": round(t[t.walking].music.mean() * 100, 1),
            "still hours w/ music %": round(t[~t.walking].music.mean() * 100, 1),
            "clock hours walking ahead": f"{(bh[True] > bh[False]).sum()}/{len(bh)}",
            "days walking ahead %": round((pdy[True] > pdy[False]).mean() * 100),
        })
robust = pd.DataFrame(rows)
robust.to_csv(DATA / "robustness_thresholds.csv", index=False)
print(robust.to_string(index=False))

# Was the phone just lying on a desk? An hour with 0 steps can mean I sat still or
# that the phone wasn't on me. Repeat the comparison using only hours with at least
# 1 step, when the phone was definitely with me for part of the hour.
# The interval resamples whole days, because hours of one day aren't independent.
def clock_hour_gap(t, n_boot=2000, seed=210):
    """Walking minus still, in percentage points, averaged over clock hours."""
    day = t.date.factorize()[0]
    counts = np.zeros((day.max() + 1, 16, 2, 2))  # day, clock hour, walking, (hours, hours with music)
    idx = (day, t.hour.to_numpy() - 8, t.walking.to_numpy().astype(int))
    np.add.at(counts, idx + (0,), 1)
    np.add.at(counts, idx + (1,), t.music.to_numpy().astype(int))

    def gap(c):
        share = c[..., 1] / c[..., 0]
        return np.average(share[:, 1] - share[:, 0], weights=c[..., 0].sum(axis=1)) * 100

    rng = np.random.default_rng(seed)
    boot = [gap(counts[rng.integers(0, len(counts), len(counts))].sum(axis=0)) for _ in range(n_boot)]
    return gap(counts.sum(axis=0)), *np.percentile(boot, [2.5, 97.5])


rows = []
for name, t in [("all waking hours", wake), ("only hours with 1+ steps", wake[wake.steps > 0])]:
    est, lo, hi = clock_hour_gap(t)
    bh = t.groupby(["hour", "walking"]).music.mean().unstack()
    rows.append({
        "hours used": name,
        "n hours": len(t),
        "walking hours w/ music %": round(t[t.walking].music.mean() * 100, 1),
        "still hours w/ music %": round(t[~t.walking].music.mean() * 100, 1),
        "gap at same clock hour (pp)": round(est, 1),
        "95% CI low": round(lo, 1),
        "95% CI high": round(hi, 1),
        "clock hours walking ahead": f"{(bh[True] > bh[False]).sum()}/{len(bh)}",
    })
phone = pd.DataFrame(rows)
phone.to_csv(DATA / "phone_with_me_check.csv", index=False)
print(phone.to_string(index=False))

# Inside the hour: is music on while I'm actually walking, or just around it?
# (built from the raw exports by prepare_minutes.py)
def day_bootstrap(table, stat, n_boot=2000, seed=210):
    """Estimate and 95% CI for stat(sums), resampling whole days."""
    daily = table.groupby("date").sum().to_numpy(dtype=float)
    rng = np.random.default_rng(seed)
    boot = [stat(daily[rng.integers(0, len(daily), len(daily))].sum(axis=0)) for _ in range(n_boot)]
    return stat(daily.sum(axis=0)), *np.percentile(boot, [2.5, 97.5], axis=0)


mins = pd.read_csv(DATA / "hourly_minutes.csv")
cols = ["date", "walking_min", "walking_music_min", "no_step_min", "no_step_music_min"]
for name, stat in [("walking minutes (60+ steps)", lambda x: x[1] / x[0] * 100),
                   ("minutes with no steps", lambda x: x[3] / x[2] * 100),
                   ("difference (pp)", lambda x: (x[1] / x[0] - x[3] / x[2]) * 100)]:
    est, lo, hi = day_bootstrap(mins[cols], stat)
    print(f"Music on, {name}, in hours with 100+ steps: {est:.1f} (95% CI {lo:.1f} to {hi:.1f})")

# only compare minutes of the *same* hour: hours with at least 5 minutes of each kind
both = mins[(mins.walking_min >= 5) & (mins.no_step_min >= 5)]
gap_same_hour = pd.DataFrame({
    "date": both.date, "hours": 1,
    "gap": both.walking_music_min / both.walking_min - both.no_step_music_min / both.no_step_min,
})
est, lo, hi = day_bootstrap(gap_same_hour, lambda x: x[1] / x[0] * 100)
print(f"  same hour, walking minus no steps ({len(both)} hours): {est:.1f} pp (95% CI {lo:.1f} to {hi:.1f})")

walks = pd.read_csv(DATA / "walk_starts.csv")
walks.insert(1, "n", 1)
offsets = np.array([int(c) for c in walks.columns[2:]])
around, around_lo, around_hi = day_bootstrap(walks, lambda x: x[1:] / x[0] * 100)
print(f"Music on around the start of {len(walks)} walks:")
print("  " + "  ".join(f"{o:+d} min: {v:.0f}%" for o, v in zip(offsets, around)))

# Is it the same every year? (2023 has only 57 days, so it is left out)
rows = []
for year, t in wake[(wake.steps > 0) & (wake.date.dt.year >= 2024)].groupby(wake.date.dt.year):
    est, lo, hi = clock_hour_gap(t)
    rows.append({"year": year, "days": t.date.nunique(),
                 "walking hours w/ music %": round(t[t.walking].music.mean() * 100, 1),
                 "still hours w/ music %": round(t[~t.walking].music.mean() * 100, 1),
                 "gap at same clock hour (pp)": round(est, 1),
                 "95% CI low": round(lo, 1), "95% CI high": round(hi, 1)})
yearly = pd.DataFrame(rows)
yearly.to_csv(DATA / "gap_by_year.csv", index=False)
print("Hours with 1+ steps, by year:")
print(yearly.to_string(index=False))

# My summer in Maryland (Work and Travel) against everything else
in_us = mins.date.between("2025-06-07", "2025-09-14")
rows = []
for name, t in [("Maryland, summer 2025", mins[in_us]), ("Rest of the time", mins[~in_us])]:
    row = {"where": name, "days": t.date.nunique()}
    for key, stat in [("walking", lambda x: x[1] / x[0] * 100),
                      ("no_steps", lambda x: x[3] / x[2] * 100),
                      ("diff", lambda x: (x[1] / x[0] - x[3] / x[2]) * 100)]:
        row[key], row[key + "_lo"], row[key + "_hi"] = np.round(day_bootstrap(t[cols], stat), 1)
    rows.append(row)
place = pd.DataFrame(rows)
place.to_csv(DATA / "maryland_vs_rest.csv", index=False)
print("Music on, walking minutes vs minutes with no steps:")
print(place.to_string(index=False))

# Is that just a summer thing, or a few unusual days?
rows = []
for year in (2024, 2025, 2026):
    t = mins[mins.date.between(f"{year}-06-07", f"{year}-09-14")]
    rows.append({"same dates in": year,
                 "walking": round(t.walking_music_min.sum() / t.walking_min.sum() * 100, 1),
                 "no_steps": round(t.no_step_music_min.sum() / t.no_step_min.sum() * 100, 1)})
summers = pd.DataFrame(rows)
summers.to_csv(DATA / "same_dates_each_summer.csv", index=False)
print(summers.to_string(index=False))
us_days = mins[in_us].groupby("date")[["walking_min", "walking_music_min"]].sum()
rest = us_days.sort_values("walking_music_min").iloc[:-10]
print(f"Maryland without its 10 days with the most walking music: "
      f"{rest.walking_music_min.sum() / rest.walking_min.sum() * 100:.0f}% of walking minutes")

# and the same comparison, every three months
quarter = pd.PeriodIndex(mins.date, freq="Q")
rows = []
for name, t in mins[cols].groupby(quarter):
    if name.year < 2024:
        continue
    row = {"quarter": f"{name.year} Q{name.quarter}"}
    for key, stat in [("walking", lambda x: x[1] / x[0] * 100),
                      ("no_steps", lambda x: x[3] / x[2] * 100),
                      ("diff", lambda x: (x[1] / x[0] - x[3] / x[2]) * 100)]:
        row[key], row[key + "_lo"], row[key + "_hi"] = np.round(day_bootstrap(t, stat), 1)
    rows.append(row)
quarterly = pd.DataFrame(rows)
quarterly.to_csv(DATA / "walking_minutes_by_quarter.csv", index=False)
print("Music on, walking minutes vs minutes with no steps:")
print(quarterly.to_string(index=False))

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
ax.set_ylim(0, q.median_minutes.max() * 1.15)  # room for the label on the tallest bar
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

# 5. same clock hour, walking vs still
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(by_hour.index, by_hour[True], color=BLUE, linewidth=2, marker="o", markersize=5)
ax.plot(by_hour.index, by_hour[False], color=ORANGE, linewidth=2, marker="o", markersize=5)
ax.text(23.3, by_hour[True].iloc[-1], "walking\n(100+ steps)", color=TEXT, va="center")
ax.text(23.3, by_hour[False].iloc[-1], "still\n(<100 steps)", color=TEXT, va="center")
ax.set_title("Hours with music, walking vs. still, at the same time of day")
ax.set_ylabel("% of hours with >1 min of Spotify")
ax.set_xticks(range(8, 24, 2))
ax.set_xticklabels([f"{h:02d}:00" for h in range(8, 24, 2)])
ax.set_xlim(7.5, 25.5)
ax.set_ylim(0, 55)
fig.tight_layout()
fig.savefig(FIG / "music_share_same_hour.png", dpi=150)
plt.close(fig)

# 6. around the start of a walk
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.fill_between(offsets, around_lo, around_hi, color=BLUE, alpha=0.15, linewidth=0)
ax.plot(offsets, around, color=BLUE, linewidth=2, marker="o", markersize=5)
ax.axvline(0, color=TEXT2, linewidth=1, linestyle="--")
ax.text(0.7, 17, "walk starts", color=TEXT2, va="center")
ax.set_title(f"Music before and after I start walking ({len(walks):,} walks)")
ax.set_ylabel("% of walks with music on")
ax.set_xlabel("Minutes from the start of the walk (band = 95% CI)")
ax.set_ylim(0, 18)
ax.set_xticks(range(-30, 31, 10))
fig.tight_layout()
fig.savefig(FIG / "music_around_walk_start.png", dpi=150)
plt.close(fig)

# 7. walking minutes vs minutes with no steps, every three months
fig, ax = plt.subplots(figsize=(8, 4.5))
x = np.arange(len(quarterly))
for key, color in [("walking", BLUE), ("no_steps", ORANGE)]:
    ax.fill_between(x, quarterly[key + "_lo"], quarterly[key + "_hi"], color=color, alpha=0.15, linewidth=0)
    ax.plot(x, quarterly[key], color=color, linewidth=2, marker="o", markersize=5)
ax.text(x[-1] + 0.25, quarterly.walking.iloc[-1], "walking\n(60+ steps/min)", color=TEXT, va="center")
ax.text(x[-1] + 0.25, quarterly.no_steps.iloc[-1], "no steps", color=TEXT, va="center")
q_names = list(quarterly.quarter)
ax.axvspan(q_names.index("2025 Q2") - 0.25, q_names.index("2025 Q3") + 0.25, color=GRID, alpha=0.6, linewidth=0, zorder=0)
ax.text(q_names.index("2025 Q2") + 0.5, 28.6, "Maryland", color=TEXT2, ha="center", va="bottom")
ax.set_title("Music while walking vs. not, every three months")
ax.set_ylabel("% of minutes with music on")
ax.set_xticks(x)
ax.set_xticklabels([q.replace(" ", "\n") if q.endswith("Q1") else q[-2:] for q in quarterly.quarter])
ax.set_xlim(-0.4, len(x) + 1.6)
ax.set_ylim(0, 31)
fig.tight_layout()
fig.savefig(FIG / "walking_music_by_quarter.png", dpi=150)
plt.close(fig)

# 8. Maryland vs the rest: who listens while walking?
fig, ax = plt.subplots(figsize=(8, 4.2))
for i, (key, color, label) in enumerate([("walking", BLUE, "walking"), ("no_steps", ORANGE, "no steps")]):
    pos = np.arange(len(place))[::-1] + (i - 0.5) * 0.36
    err = [place[key] - place[key + "_lo"], place[key + "_hi"] - place[key]]
    bars = ax.bar(pos, place[key], width=0.34, color=color, yerr=err, ecolor=TEXT2, capsize=3, label=label)
    for x_, v, hi in zip(pos, place[key], place[key + "_hi"]):
        ax.text(x_, hi + 0.8, f"{v:.0f}%", ha="center", color=TEXT)
ax.set_xticks(np.arange(len(place))[::-1])
ax.set_xticklabels([f"{w}\n({d:,} days)" for w, d in zip(place["where"], place.days)])
ax.set_title("How often music is on, walking vs. no steps")
ax.set_ylabel("% of minutes with music on")
ax.set_ylim(0, place.walking_hi.max() + 5)
ax.grid(axis="x", visible=False)
ax.legend(frameon=False, loc="upper left")
fig.tight_layout()
fig.savefig(FIG / "maryland_vs_rest.png", dpi=150)
plt.close(fig)
print("figures written")
