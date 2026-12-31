"""The calculations, checked on small made-up numbers where the answer is known."""
import numpy as np
import pandas as pd
import pytest

from waits.analysis import WEEKS, middle_wait, percentile, same_mix_wait, score, spread, still_slow, within


def row(weeks: dict, **labels) -> dict:
    return {"area": "A", "hospital": "H", "specialty": "S", "kind": "admitted", **labels, **{w: weeks.get(w, 0) for w in WEEKS}}


def test_percentile():
    assert percentile([10, 10]) == 1                       # half waited up to a week
    assert percentile([0, 0, 10]) == 2.5                   # all in the third week: halfway through it
    assert percentile([50, 50], .75) == 1.5
    assert np.isnan(percentile([0, 0]))


def test_within_18_weeks_counts_the_18th_week_but_not_the_19th():
    counts = [0] * 105
    counts[17], counts[18] = 3, 1                          # "17 to 18 weeks" and "18 to 19 weeks"
    assert within(counts) == .75


def test_middle_wait_uses_only_finished_waits_and_skips_small_groups():
    df = pd.DataFrame([row({4: 2000}), row({50: 9000}, kind="waiting"), row({9: 10}, area="Tiny")])
    assert middle_wait(df, "area").to_dict() == {"A": 4.5}


def test_same_mix_removes_a_gap_that_is_only_mix():
    # Both areas are equally fast at each specialty; Slow just treats more of the slow one.
    df = pd.DataFrame([row({2: 9000}, area="Fast", specialty="Eyes"), row({30: 1000}, area="Fast", specialty="Bones"),
                       row({2: 1000}, area="Slow", specialty="Eyes"), row({30: 9000}, area="Slow", specialty="Bones")])
    raw, fair = middle_wait(df, "area"), same_mix_wait(df)
    assert raw["Slow"] > 10 * raw["Fast"] and fair["Slow"] == pytest.approx(fair["Fast"])


def test_same_mix_keeps_a_gap_that_is_real():
    df = pd.DataFrame([row({w + d: 1000}, area=a, specialty=s) for a, d in [("Fast", 0), ("Slow", 10)] for s, w in [("Eyes", 2), ("Bones", 6)]])
    fair = same_mix_wait(df)
    assert fair["Slow"] == pytest.approx(fair["Fast"] + 10)


def test_spread_and_still_slow():
    assert spread(pd.Series(np.linspace(10, 20, 11))) == pytest.approx(19 / 11)
    before = pd.Series(range(8), index=list("abcdefgh"))
    after = pd.Series([0, 1, 2, 3, 4, 9, 5, 8], index=list("abcdefgh"))
    assert still_slow(before, after) == (1, 2)             # g and h were slowest; now f and h


def test_score_answers_every_prediction():
    rng = np.random.default_rng(1)
    def tape():
        return pd.DataFrame([row({int(w): 1500 for w in rng.integers(1, 40, 5)}, area=f"A{a}", hospital=f"H{a}", specialty=s, kind=k)
                             for a in range(12) for s in "XYZ" for k in ("admitted", "nonadmitted", "waiting")])
    result = score(tape(), tape())
    written = open("PREDICTIONS.md").read()
    assert len(result) == 6 and result.key.is_unique and all(f"`{k}`" in written for k in result.key)
