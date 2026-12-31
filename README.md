# How long will I really wait for NHS treatment, and does it depend on where I live?

**[Read the plain-English explanation, and look up your own area and treatment](https://afolabijohn.github.io/waiting.html)**

**For half the people who finished waiting in October 2026, it took about 10 weeks or less. And yes, it depends on where you live, but it depends even more on what you need treated.**

## Results

From `python run_analysis.py`; the full tables are in [`results/results.md`](results/results.md). A wait runs from referral until treatment starts, or until it is decided that none is needed. "Middle" means half waited less and half waited more.

- **Waits vary enormously.** A quarter of people finished within 3 weeks. Another quarter took more than 25 weeks, and one in ten took more than 43 weeks.
- **Where you live matters.** The middle wait is 1.67 times longer in a slow area than in a fast one. Of the areas with full data, the fastest is Newcastle Gateshead, 5.2 weeks, and the slowest is North East Essex, 16.0 weeks.
- **It isn't just because areas treat different things.** Give every area England's mix of specialties and the gap barely shrinks, to 1.60 times.
- **What you need matters more.** Oral surgery is 19.3 weeks and dermatology 6.2.

### The headline figure answers a different question

The official target counts people **still in the queue**: 92% should have waited no more than 18 weeks. In October 2026 it was 66% of people in the queue, and it was last met in February 2016. The list is 7.4 million waits long. But people in the queue haven't finished waiting, so their waits so far can't say how long the whole thing takes.

- The queue hides some of the gap between places: 1.44 times, against 1.67 for people who finished.
- Over the last year the two moved in opposite directions. The middle wait in the queue fell, from 13.3 to 12.1 weeks, while for people who finished it rose slightly, from 9.9 to 10.3.
- That isn't necessarily bad news: treating people who have waited longest pushes the second figure up. Waits of over a year fell from 6.5% to 4.3% of people who finished.

### Predictions

I wrote six predictions in [`PREDICTIONS.md`](PREDICTIONS.md), with the code that scores them, and committed both before opening the data.

| Prediction | Outcome |
|---|---|
| The wait is at least 1.5 times longer in slow areas than fast ones | Held: 1.67 times longer in a slow area than a fast one |
| The gap between specialties is bigger than between areas | Held: 3.00 times between specialties, 1.67 between areas |
| At least half the gap between areas isn't explained by what they treat | Held: 91% of the gap between areas remains |
| People who finished waited less than people in the queue have so far | Held: 10.3 weeks for people who finished, 12.1 for people still waiting |
| Needing an admission makes the wait at least 1.5 times longer | Did not hold: 13.4 weeks with a hospital admission, 9.6 without |
| More than half of the slowest hospitals are still slowest a year later | Held: 26 of the 37 slowest hospitals |

## Do the answers depend on my choices?

I re-ran everything four other ways: without areas that have missing hospitals, with patients from outside England, with NHS trusts only, and with bigger areas. Only one outcome changes. **Using the 36 wider NHS areas instead of 106 local ones shrinks the place gap to 1.48 times, just under my 1.5 line.** Bigger areas average out their fast and slow parts.

## Limitations

- **Some hospitals are missing.** Six NHS trusts in the October 2025 file are not in the October 2026 one, including Nottingham, Plymouth and Northampton, and Sheffield's main trust is in neither. Figures for Bradford District and Craven, Nottingham and Nottinghamshire, Sheffield, Devon, Northamptonshire and Greater Preston cover only some of their patients. Greater Preston has the longest middle wait of all, which is why it isn't called the slowest above.
- **It isn't a forecast.** These are people who finished in one month. Someone referred today may wait more or less.
- **"Finished" includes people told they need no treatment**, and leaves out people who gave up or went private before their wait was recorded as ending.
- **It doesn't say why.** Staffing, demand and how ill people are aren't in this data. The same-mix check covers specialties, not how complex each case is.
- **England only, one month.** Some areas changed in April 2026, so areas aren't compared between years.
- **It counts waits, not people.** Someone waiting for two things is counted twice.

## How it works

- `download_data.py` saves the NHS files to `data/` ([details](data/SOURCE.md)). Everything else reads that copy.
- `waits/data.py` reads the files, and stops if the specialties don't add up to the published totals.
- `waits/analysis.py` finds the middle wait from the weekly counts, gives areas the same mix of specialties, and scores the predictions.
- `run_analysis.py` writes every number above to `results/`.
- `tests/` checks the calculations on made-up numbers, that England's figures match NHS England's published ones in both years, and that this README quotes the saved results.

## Running it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_analysis.py      # uses the saved data
.venv/bin/python -m pytest -q
.venv/bin/python download_data.py     # optional: fetch the same files again
```

## Data

Source: NHS England. Contains public sector information licensed under the Open Government Licence v3.0.
