"""The single source of every number in the README. Writes results/.

    python run_analysis.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from waits.analysis import FINISHED, WEEKS, middle_wait, percentile, same_mix_wait, score, spread, within
from waits.data import load, load_history

OUT = Path(__file__).parent / "results"
MERGED = {"RVJ": "RA7"}  # North Bristol's patients are now reported by the new Bristol trust
# Sheffield Teaching Hospitals (RHQ) is in neither file, so it can't be found by comparing them.
MISSING_BOTH_YEARS = {"03N": "RHQ"}
RENAME = {"U2G6B": "Former Frimley area, now in Thames Valley",  # NHS code change summary, April 2026
          "11N": "Cornwall", "05W": "Stoke-on-Trent"}
SMALL_WORDS = {"And", "Of", "On", "The", "With"}


def people(df: pd.DataFrame, by: str, kinds=FINISHED) -> pd.Series:
    return df[df.kind.isin(kinds)].groupby(by)[WEEKS].sum().sum(axis=1)


def place_names(now: pd.DataFrame, ago: pd.DataFrame) -> pd.DataFrame:
    """Readable names. The 2025 file names each local area; the 2026 one only gives its code and wider NHS area."""
    def title(s: str) -> str:
        words = [w.capitalize() for w in s.split()]
        return " ".join(w.lower() if i and w in SMALL_WORDS else w for i, w in enumerate(words))

    old = ago.dropna(subset=["area"]).drop_duplicates("area").set_index("area").area_name
    new = now.dropna(subset=["area"]).drop_duplicates("area").set_index("area").area_name
    names = {c: RENAME.get(c) or title(old[c].replace("NHS ", "", 1).replace(" (SUB ICB LOCATION)", "")) for c in new.index}
    wider = {c: title(n.replace("NHS ", "", 1).split(" ICB - ")[0]).replace("-on-trent", "-on-Trent") for c, n in new.items()}
    return pd.DataFrame({"name": names, "nhs_area": wider})


def missing_hospitals(now: pd.DataFrame, ago: pd.DataFrame) -> pd.DataFrame:
    """NHS trusts that finished 1,000 or more waits last year and are not in this year's file at all."""
    before = people(ago, "hospital")
    gone = [h for h in before.index if before[h] >= 1000 and h not in set(now.hospital) | set(MERGED)]
    names = ago.drop_duplicates("hospital").set_index("hospital").hospital_name
    return pd.DataFrame([{"hospital": h, "name": names[h], "finished_a_year_ago": int(before[h])} for h in gone if "NHS" in names[h]])


def patchy_areas(ago: pd.DataFrame, missing: pd.DataFrame) -> list[str]:
    """Areas where missing trusts handled at least a fifth of last year's finished waits."""
    share = people(ago[ago.hospital.isin(missing.hospital)], "area") / people(ago, "area")
    return sorted(share[share >= .2].index.tolist() + list(MISSING_BOTH_YEARS))


def explainer(now: pd.DataFrame, areas: pd.DataFrame, history: pd.DataFrame) -> dict:
    """What the web page draws: for every area and treatment, how long 20 typical people waited.

    The 20 people stand for equal slices of everyone who finished: the first waited as long as
    the 2.5% point, the next the 7.5% point, and so on. Groups under 100 people are left out.
    """
    specialties = sorted(now.specialty.unique())
    done = now[now.kind.isin(FINISHED)]

    def waits(rows: pd.DataFrame) -> dict:
        def one(b):
            return [int(b.sum()), round(percentile(b), 2), [round(percentile(b, (i + .5) / 20), 1) for i in range(20)], round(percentile(b, .9), 1)]
        groups = rows.groupby("specialty")[WEEKS].sum()
        return {"all": one(groups.sum())} | {str(specialties.index(k)): one(b) for k, b in groups.iterrows() if b.sum() >= 100}

    places = [{"name": r["name"], "patchy": bool(r.patchy), "same": round(r.same_mix_wait, 2), "waits": waits(done[done.area == r.area])}
              for _, r in areas.sort_values("name").iterrows()]
    past = history.dropna(subset=["within_18"])
    return {"specialties": specialties, "england": waits(done), "areas": places,
            "history": [past.month.tolist(), past.within_18.round(4).tolist()]}


def table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols), *("| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False))])


def main() -> None:
    OUT.mkdir(exist_ok=True)
    now, ago, history = load("oct26"), load("oct25"), load_history()
    if set(MISSING_BOTH_YEARS.values()) & (set(now.hospital) | set(ago.hospital)):
        raise ValueError("A hospital listed as missing from both files is in one of them")
    preds, missing = score(now, ago), missing_hospitals(now, ago)
    patchy = patchy_areas(ago, missing)

    areas = pd.DataFrame({"middle_wait": middle_wait(now, "area"), "same_mix_wait": same_mix_wait(now), "finished": people(now, "area")})
    areas = place_names(now, ago).join(areas, how="inner").rename_axis("area").reset_index()
    areas["patchy"] = areas.area.isin(patchy)
    areas = areas.sort_values("middle_wait").reset_index(drop=True)
    specialties = pd.DataFrame({"middle_wait": middle_wait(now, "specialty"), "with_admission": middle_wait(now, "specialty", ["admitted"]),
                                "without": middle_wait(now, "specialty", ["nonadmitted"]), "finished": people(now, "specialty")})
    specialties = specialties.rename_axis("specialty").reset_index().sort_values("middle_wait")
    names = pd.concat([now, ago]).drop_duplicates("hospital").set_index("hospital").hospital_name
    hospitals = pd.DataFrame({"a_year_ago": middle_wait(ago, "hospital"), "now": middle_wait(now, "hospital")}).dropna()
    hospitals = hospitals.assign(name=names).rename_axis("hospital").reset_index().sort_values("now")

    wider = lambda d: d.assign(area=d.area_name.str.split(" ICB - ").str[0])
    versions = {
        "Main": (now, ago),
        "Leave out areas with missing hospitals": (now[~now.area.isin(patchy)], ago),
        "Include patients with no English commissioner": (load("oct26", False), load("oct25", False)),
        "Use the 36 wider NHS areas (ICBs)": (wider(now), ago),
        "Only NHS trusts, no private clinics": tuple(d[d.hospital_name.str.contains("NHS")] for d in (now, ago)),
    }
    checks = []
    for version, (a, b) in versions.items():
        s = score(a, b).set_index("key")
        checks.append({"version": version, "areas": len(middle_wait(a, "area")), "area_gap": round(spread(middle_wait(a, "area")), 2),
                       **{k: "Held" if h else "Did not hold" for k, h in s.held.items()}})
    checks = pd.DataFrame(checks)

    bands = {k: now[now.kind.isin(kinds)][WEEKS].sum() for k, kinds in {"finished": FINISHED, "waiting": ["waiting"], "admitted": ["admitted"], "nonadmitted": ["nonadmitted"]}.items()}
    bands["finished_a_year_ago"], bands["waiting_a_year_ago"] = (ago[ago.kind.isin(k)][WEEKS].sum() for k in (FINISHED, ["waiting"]))
    latest = history.iloc[-1]
    summary = {
        "england": {k: {"people": int(b.sum()), "quarter": round(percentile(b, .25), 3), "middle": round(percentile(b), 3), "three_quarters": round(percentile(b, .75), 3),
                        "nine_in_ten": round(percentile(b, .9), 3), "within_18": round(within(b), 6), "over_52": round(1 - within(b, 52), 6)} for k, b in bands.items()},
        "area_gap": round(spread(areas.middle_wait), 3), "same_mix_gap": round(spread(areas.same_mix_wait), 3),
        "queue_area_gap": round(spread(middle_wait(now, "area", ["waiting"])), 3), "specialty_gap": round(spread(specialties.middle_wait), 3),
        "patchy_areas": areas[areas.patchy].name.tolist(), "missing_hospitals": missing.name.tolist(),
        "last_met_92": history[history.within_18 >= .92].month.max(),
        "waiting_list": int(latest.waiting_list), "latest_month": latest.month,
        "peak_month": history.month[history.waiting_list.idxmax()], "peak_list": int(history.waiting_list.max()),
    }
    areas.round(3).to_csv(OUT / "areas.csv", index=False)
    specialties.round(3).to_csv(OUT / "specialties.csv", index=False)
    hospitals.round(3).to_csv(OUT / "hospitals.csv", index=False)
    missing.to_csv(OUT / "missing_hospitals.csv", index=False)
    preds.to_csv(OUT / "predictions.csv", index=False)
    checks.to_csv(OUT / "robustness.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")

    (OUT / "explainer.json").write_text(json.dumps(explainer(now, areas, history), separators=(",", ":")) + "\n")

    md = ["# Results", "", "Source: NHS England, October 2026. Waits in weeks. Unless stated, for people who finished waiting that month.", ""]
    england = pd.DataFrame(summary["england"]).T.rename_axis("group").reset_index()
    for title, t in [("England", england), ("Fastest areas", areas.head(10)), ("Slowest areas", areas.tail(10)[::-1]), ("Areas with missing hospitals", areas[areas.patchy]),
                     ("Specialties", specialties), ("Hospitals that sent no data", missing),
                     ("Predictions (written before the data was opened; see PREDICTIONS.md)", preds.assign(held=preds.held.map({True: "Held", False: "Did not hold"}))),
                     ("Do the answers survive other reasonable choices?", checks)]:
        md += [f"## {title}", "", table(t.round(2)), ""]
    (OUT / "results.md").write_text("\n".join(md))
    print("\n".join(md))
    print(json.dumps({k: v for k, v in summary.items() if k != "england"}, indent=1))


if __name__ == "__main__":
    main()
