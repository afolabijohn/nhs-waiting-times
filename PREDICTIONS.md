# Predictions, written before opening the data

**Question:** how long will I really wait for NHS treatment, and does it depend on where I live?

**Data:** NHS England, Consultant-led Referral to Treatment waiting times, October 2026 and October 2025. When these were written I had read the web pages that list the files, but not opened any of the files.

"Wait" means weeks from referral until treatment starts, or until it is decided that none is needed. Unless it says otherwise, it covers people who **finished** waiting that month. "Middle" means half waited less and half waited more. Groups with fewer than 1,000 people are left out. "Slow" and "fast" compare the 90th and 10th percentile, so one odd place can't decide the result.

| | Prediction | Holds if | Key |
|---|---|---|---|
| 1 | Where you live matters | The middle wait is at least 1.5 times longer in a slow area than in a fast one | `place_matters` |
| 2 | What you need treated matters more | The gap between slow and fast specialties is bigger than the gap between areas | `treatment_matters_more` |
| 3 | Areas aren't slow just because of what they treat | At least half the gap between areas (on a log scale) remains when every area is given England's mix of specialties | `not_just_the_mix` |
| 4 | People who finished waited less than people still in the queue have waited so far | England's middle wait is shorter for people who finished than for people still waiting | `finished_shorter` |
| 5 | Needing a hospital admission means a much longer wait | The middle wait is at least 1.5 times longer with an admission than without | `admission_longer` |
| 6 | Slow hospitals stay slow | More than half of the slowest quarter of hospitals in October 2025 are still in the slowest quarter in October 2026 | `slow_stay_slow` |

The code that scores these is `score()` in `waits/analysis.py`, committed with this file.

## What was already widely known

So these are not claimed as predictions: the standard is that 92% of people waiting should have waited no more than 18 weeks, it has not been met for about ten years, the queue grew sharply after the pandemic, and it is still made up of millions of waits.

## What would make me doubt the answers

- "Finished" includes people who were told they need no treatment, and leaves out anyone who gave up or went private before their wait was recorded as ending.
- People who finished this month are not a forecast for someone referred today.
- Some local NHS areas merged in April 2026, so areas are only compared within October 2026. Only hospitals are compared between years.
