"""How long people waited, by area, treatment and hospital.

Every function takes one row per group (area, specialty, hospital, kind of wait) with a count
of people in each weekly band: column 0 is "up to 1 week", column 1 "1 to 2 weeks", and so on.
Column 104 is "more than 104 weeks". `kind` is one of:
  admitted      finished waiting this month, with a hospital admission
  nonadmitted   finished waiting this month, without one (mostly outpatients)
  waiting       still waiting at the end of the month
"""
from __future__ import annotations

import numpy as np
import pandas as pd

WEEKS = list(range(105))
FINISHED = ["admitted", "nonadmitted"]
MIN_PEOPLE = 1000  # smaller groups are left out: their middle wait jumps around


def percentile(counts, share: float = .5) -> float:
    """The wait, in weeks, that this share of people were at or under.

    Assumes people are spread evenly within each week, so the answer can fall between whole weeks.
    """
    counts = np.asarray(counts, float)
    if counts.sum() == 0:
        return float("nan")
    target, running = share * counts.sum(), counts.cumsum()
    week = int(np.searchsorted(running, target))
    before = running[week - 1] if week else 0
    return week + (target - before) / counts[week]


def within(counts, weeks: int = 18) -> float:
    """The share of people whose wait was no longer than this many weeks."""
    counts = np.asarray(counts, float)
    return counts[:weeks].sum() / counts.sum()


def middle_wait(df: pd.DataFrame, by: str, kinds=FINISHED, smallest: int = MIN_PEOPLE) -> pd.Series:
    """The middle wait of each area, specialty or hospital, longest first."""
    bands = df[df.kind.isin(kinds)].groupby(by)[WEEKS].sum()
    bands = bands[bands.sum(axis=1) >= smallest]
    return bands.apply(percentile, axis=1).sort_values(ascending=False)


def same_mix_wait(df: pd.DataFrame, kinds=FINISHED, smallest: int = MIN_PEOPLE) -> pd.Series:
    """Each area's middle wait if it treated the same mix of specialties as England.

    An area can look slow only because it treats more of the slow specialties. This gives every
    area England's mix. A specialty an area didn't treat is left out of that area's sum.
    """
    done = df[df.kind.isin(kinds)]
    england = done.groupby("specialty")[WEEKS].sum().sum(axis=1)
    out = {}
    for area, rows in done.groupby("area"):
        bands = rows.groupby("specialty")[WEEKS].sum()
        people = bands.sum(axis=1)
        if people.sum() < smallest:
            continue
        bands, people = bands[people > 0], people[people > 0]
        out[area] = percentile(bands.div(people, axis=0).mul(england[bands.index], axis=0).sum())
    return pd.Series(out).sort_values(ascending=False)


def spread(waits: pd.Series) -> float:
    """How many times longer the wait is in a slow group (90th percentile) than a fast one (10th)."""
    return waits.quantile(.9) / waits.quantile(.1)


def still_slow(before: pd.Series, after: pd.Series) -> tuple[int, int]:
    """Of the slowest quarter of hospitals before, how many were in the slowest quarter after."""
    both = pd.concat([before, after], axis=1, join="inner", keys=["before", "after"])
    size = len(both) // 4
    return len(set(both.before.nlargest(size).index) & set(both.after.nlargest(size).index)), size


def score(now: pd.DataFrame, year_ago: pd.DataFrame) -> pd.DataFrame:
    """The six predictions in PREDICTIONS.md, scored."""
    national = {k: percentile(now[now.kind.isin(kinds)][WEEKS].sum())
                for k, kinds in {"finished": FINISHED, "waiting": ["waiting"], "admitted": ["admitted"], "nonadmitted": ["nonadmitted"]}.items()}
    areas, specialties = spread(middle_wait(now, "area")), spread(middle_wait(now, "specialty"))
    fair = spread(same_mix_wait(now))
    kept = np.log(fair) / np.log(areas)  # logs, because these are "times longer" figures
    stuck, size = still_slow(middle_wait(year_ago, "hospital"), middle_wait(now, "hospital"))
    rows = [
        ("place_matters", areas >= 1.5, f"{areas:.2f} times longer in a slow area than a fast one"),
        ("treatment_matters_more", specialties > areas, f"{specialties:.2f} times between specialties, {areas:.2f} between areas"),
        ("not_just_the_mix", kept >= .5, f"{kept:.0%} of the gap between areas remains"),
        ("finished_shorter", national["finished"] < national["waiting"],
         f"{national['finished']:.1f} weeks for people who finished, {national['waiting']:.1f} for people still waiting"),
        ("admission_longer", national["admitted"] >= 1.5 * national["nonadmitted"],
         f"{national['admitted']:.1f} weeks with a hospital admission, {national['nonadmitted']:.1f} without"),
        ("slow_stay_slow", stuck > size / 2, f"{stuck} of the {size} slowest hospitals"),
    ]
    return pd.DataFrame(rows, columns=["key", "held", "evidence"])
