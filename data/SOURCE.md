# Where this data came from

**NHS England, [Consultant-led Referral to Treatment waiting times](https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/)**, downloaded 31 December 2026.
Contains public sector information licensed under the Open Government Licence v3.0.

| Saved as | From | SHA-256 of the original |
|---|---|---|
| `oct26.csv.gz` | Full CSV data file, October 2026 | `c68be28685fe9546813b61724a587063eb9da1ba2ffc60bd3b18b33327019860` |
| `oct25.csv.gz` | Full CSV data file, October 2025 | `e12eb4af906f30fa70c8de494ea8fe8a563156e3d0631e47d0df4dc0f2f41fb8` |
| `history.csv` | England time series, April 2007 to October 2026 | `37a18db3af92f1e4ff7b8a39196831eef564dfe0f3592452a6e0b182953194a0` |

The monthly files have one row per area, hospital, specialty and `kind` of wait, with the number of people in each weekly band (`0` is up to 1 week, `104` is more than 104 weeks). They hold counts only, nothing about any individual.

- `kind`: `admitted` and `nonadmitted` finished waiting that month; `waiting` were still waiting at the end of it.
- `area` is the local NHS area (sub-ICB location) that pays for the care. It is blank for national bodies such as military health.
- `england` is False for patients with no English commissioner. NHS England's own totals leave them out.
