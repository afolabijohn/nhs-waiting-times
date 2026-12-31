"""The saved data gives NHS England's published figures, and the README quotes the saved results."""
import json
from pathlib import Path

import pandas as pd
import pytest

from waits.analysis import WEEKS, percentile, score, within
from waits.data import load, load_history

ROOT = Path(__file__).parent.parent
OUT, README = ROOT / "results", (ROOT / "README.md").read_text()
S = json.loads((OUT / "summary.json").read_text())


@pytest.fixture(scope="module")
def months():
    return {"2026-10": load("oct26"), "2025-10": load("oct25")}


@pytest.mark.parametrize("month", ["2026-10", "2025-10"])
def test_england_matches_the_published_figures(months, month):
    published = load_history().set_index("month").loc[month]
    bands = months[month].groupby("kind")[WEEKS].sum()
    assert percentile(bands.loc["waiting"]) == pytest.approx(published.waiting_middle, abs=1e-6)
    assert percentile(bands.loc["waiting"], .92) == pytest.approx(published.waiting_92nd, abs=1e-6)
    assert percentile(bands.loc["admitted"]) == pytest.approx(published.admitted_middle, abs=1e-6)
    assert percentile(bands.loc["nonadmitted"]) == pytest.approx(published.nonadmitted_middle, abs=1e-6)
    assert within(bands.loc["waiting"]) == pytest.approx(published.within_18, abs=1e-6)


def test_data_shape(months):
    for d in months.values():
        assert not d.duplicated(["area", "hospital", "specialty", "kind"]).loc[d.area.notna()].any()
        assert d.area.nunique() == 106 and d.specialty.nunique() == 23 and (d[WEEKS] >= 0).all().all()


def test_saved_predictions_are_up_to_date(months):
    saved, fresh = pd.read_csv(OUT / "predictions.csv"), score(months["2026-10"], months["2025-10"])
    assert saved.held.tolist() == fresh.held.tolist() and saved.evidence.tolist() == fresh.evidence.tolist()


def test_readme_quotes_the_results():
    e, areas, spec = S["england"], pd.read_csv(OUT / "areas.csv"), pd.read_csv(OUT / "specialties.csv").set_index("specialty")
    done, queue, ago = e["finished"], e["waiting"], e["finished_a_year_ago"]
    full = areas[~areas.patchy]
    fast, slow = full.iloc[0], full.iloc[-1]
    checks = pd.read_csv(OUT / "robustness.csv").set_index("version").area_gap
    quotes = [
        f"about {done['middle']:.0f} weeks", f"within {done['quarter']:.0f} weeks", f"more than {done['three_quarters']:.0f} weeks", f"more than {done['nine_in_ten']:.0f} weeks",
        f"{fast['name']}, {fast.middle_wait:.1f} weeks", f"{slow['name']}, {slow.middle_wait:.1f} weeks",
        f"{S['area_gap']:.2f} times", f"{S['same_mix_gap']:.2f} times", f"{S['queue_area_gap']:.2f} times",
        f"Oral surgery is {spec.middle_wait['Oral Surgery']:.1f} weeks", f"dermatology {spec.middle_wait['Dermatology']:.1f}",
        f"{e['waiting_a_year_ago']['middle']:.1f} to {queue['middle']:.1f} weeks", f"{ago['middle']:.1f} to {done['middle']:.1f}",
        f"{ago['over_52']:.1%} to {done['over_52']:.1%}", f"{queue['within_18']:.0%} of people in the queue",
        f"{checks['Use the 36 wider NHS areas (ICBs)']:.2f} times", f"{S['waiting_list'] / 1e6:.1f} million",
        *S["patchy_areas"],
    ]
    for q in quotes + pd.read_csv(OUT / "predictions.csv").evidence.tolist():
        assert q in README, q
    assert S["last_met_92"] == "2016-02" and "February 2016" in README and len(S["missing_hospitals"]) == 6
    assert areas.iloc[-1]["name"] == "Greater Preston" and areas.iloc[-1].patchy


def test_only_the_place_prediction_depends_on_a_choice():
    c = pd.read_csv(OUT / "robustness.csv").set_index("version")
    keys = pd.read_csv(OUT / "predictions.csv").key
    changed = {(v, k) for v in c.index for k in keys if c.loc[v, k] != c.loc["Main", k]}
    assert changed == {("Use the 36 wider NHS areas (ICBs)", "place_matters")}


def test_page_data_matches_the_results():
    page, areas = json.loads((OUT / "explainer.json").read_text()), pd.read_csv(OUT / "areas.csv").set_index("name")
    assert len(page["areas"]) == 106
    for a in page["areas"]:
        people, middle, twenty, nine_in_ten = a["waits"]["all"]
        row = areas.loc[a["name"]]
        assert people == row.finished and middle == pytest.approx(row.middle_wait, abs=.006) and a["same"] == pytest.approx(row.same_mix_wait, abs=.006)
        assert twenty == sorted(twenty) and twenty[9] - .1 <= middle <= twenty[10] + .1 and twenty[17] <= nine_in_ten <= twenty[18]
