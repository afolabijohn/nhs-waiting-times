"""NHS England waiting times data: read the published files once, then use the saved copy.

Source: NHS England, Consultant-led Referral to Treatment waiting times.
Contains public sector information licensed under the Open Government Licence v3.0.
"""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

import openpyxl
import pandas as pd

from waits.analysis import WEEKS

DATA = Path(__file__).parent.parent / "data"
UPLOADS = "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/"
FILES = {
    "oct26": UPLOADS + "2026/12/Full-CSV-data-file-Oct26-ZIP-4M-OxlPCI.zip",
    "oct25": UPLOADS + "2025/12/Full-CSV-data-file-Oct25-ZIP-4M-SrRW6y.zip",
    "history": UPLOADS + "2026/12/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Oct26-XLS-140K-OxlPCI.xlsx",
}
KINDS = {"Part_1A": "admitted", "Part_1B": "nonadmitted", "Part_2": "waiting"}  # 2A and 3 are not used
LABELS = {"Commissioner Org Code": "area", "Commissioner Org Name": "area_name", "Provider Org Code": "hospital", "Provider Org Name": "hospital_name",
          "Treatment Function Name": "specialty", "RTT Part Type": "kind"}


def read_month(path: Path) -> pd.DataFrame:
    """One month's full extract as one row per area, hospital, specialty and kind of wait.

    `area` is blank for national bodies (military health, prisons, specialised services),
    which aren't places people live. Their patients still count towards England.
    `england` is False for patients with no English commissioner. NHS England's own totals
    leave them out, and so does this project.
    """
    with zipfile.ZipFile(path) as z:
        name, = z.namelist()
        raw = pd.read_csv(z.open(name), low_memory=False)
    raw = raw[raw["RTT Part Type"].isin(list(KINDS))]
    bands = [c for c in raw.columns if c.startswith("Gt ")]
    if [int(re.match(r"Gt (\d+)", c).group(1)) for c in bands] != WEEKS:
        raise ValueError("The weekly columns are not 0 to 104 in order")
    raw[bands] = raw[bands].fillna(0).astype(int)

    total = raw["Treatment Function Code"] == "C_999"  # a total row for each hospital and area
    keys = ["RTT Part Type", "Provider Org Code", "Commissioner Org Code"]
    parts, totals = (raw[m].groupby(keys)[bands].sum() for m in (~total, total))
    if not parts.equals(totals):
        raise ValueError("The specialties do not add up to the published totals")

    out = raw[~total].rename(columns=LABELS | dict(zip(bands, WEEKS))).copy()
    out["kind"] = out.kind.map(KINDS)
    out["england"] = out.area != "NONC"  # NONC: no English commissioner, such as patients from Wales
    local = out.area_name.str.contains(r"\bICB\b|INTEGRATED CARE BOARD", na=False)
    out["area"], out["area_name"] = out.area.where(local), out.area_name.where(local)
    out["specialty"] = out.specialty.str.replace(r" Services?$", "", regex=True)
    out = out[[*LABELS.values(), "england", *WEEKS]]
    return out[out[WEEKS].sum(axis=1) > 0].reset_index(drop=True)


HISTORY = {  # (heading, sub-heading) in the workbook -> our name
    ("Incomplete RTT pathways", "Median wait (weeks)"): "waiting_middle",
    ("Incomplete RTT pathways", "92nd percentile (weeks)"): "waiting_92nd",
    ("Incomplete RTT pathways", "% within 18 weeks"): "within_18",
    ("Incomplete RTT pathways", "Total waiting (mil) with estimates for missing data"): "waiting_list",
    ("Completed admitted (unadjusted) RTT pathways", "Median wait (weeks)"): "admitted_middle",
    ("Completed non-admitted RTT pathways", "Median wait (weeks)"): "nonadmitted_middle",
}


def read_history(path: Path) -> pd.DataFrame:
    """England's published monthly figures. "-" and empty months become blank."""
    rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)["Full Time Series"].iter_rows(values_only=True))
    head = next(i for i, r in enumerate(rows) if r and "Month" in r)
    month, columns, group = rows[head].index("Month"), {}, None
    for j, sub in enumerate(rows[head + 1]):
        group = rows[head][j] or group
        if (group, sub) in HISTORY:
            columns[HISTORY[group, sub]] = j
    if len(columns) != len(HISTORY):
        raise ValueError(f"Columns not found: {set(HISTORY.values()) - set(columns)}")
    dated = [r for r in rows[head + 2:] if len(r) > month and hasattr(r[month], "year")]
    out = pd.DataFrame([{"month": f"{r[month]:%Y-%m}", **{k: r[j] for k, j in columns.items()}} for r in dated])
    out[list(columns)] = out[list(columns)].apply(pd.to_numeric, errors="coerce")
    return out.dropna(subset=list(columns), how="all").reset_index(drop=True)


def load(month: str, england_only: bool = True) -> pd.DataFrame:
    df = pd.read_csv(DATA / f"{month}.csv.gz")
    df = df[df.england] if england_only else df
    return df.rename(columns={str(w): w for w in WEEKS})


def load_history() -> pd.DataFrame:
    return pd.read_csv(DATA / "history.csv")
