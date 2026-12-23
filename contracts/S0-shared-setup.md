---
id: S0
title: Shared setup for every arm (data, split, test target, metrics, seeds)
status: approved
proposition: P1, P2
target: both
config: configs/S0.yaml
approved_by: Miren
approved_on: 2026/12/23
---

> Source: Master's workspace plan, decisions accepted 18 Dec 2026. Text marked **[plan]** comes from that plan. Everything under *Open questions* is still undecided.

## Hypotheses this setup serves
- **H1 (P1):** preference within implicit feedback is a spread, not a yes or no. **[plan]**
- **H2 (P2):** labelling an interaction from the user's behaviour before and after it (up to the training cutoff) improves recommendations. See `H2-downstream-patterns.md`.
- **P3 (feedback loops):** parked for IJCNN; thesis future work unless Miren decides otherwise. **[plan]**

## Design principle
Only the training label changes from E1 to E4. Backbone, split and metrics stay identical, so any difference comes from how the implicit signal is read. **[plan]**

## Dataset
- Source: Goodreads (UCSD), with shelved, read, rated and reviewed states and timestamps. **[plan]**
- Goodreads only for IJCNN; a second dataset is added for the thesis. **[plan]**
- Subset: start with one genre subset and a minimum-interactions filter so a run takes minutes, then scale up for the final runs. **[plan]**

## Split and test target
- **Global time split:** one cutoff date for all users. Interactions before it are training, after it are test. (Replaces the plan's per-user hold-out, 22 Dec: one cutoff gives the maturity window a single reference point and stops shared quantities, such as popularity and E4's fitted weights, seeing calendar-time future. Can be revisited.)
- A hit is a held-out book the user rated 4 or 5. Every arm uses this target. **[plan]**
- Labels are resolved at training time: each training interaction is labelled from all of the user's behaviour up to the training cutoff, including behaviour after that interaction. Nothing from the test period is used.
- **Rating date rule:** Goodreads is a late-2017 snapshot, so a rating carries no date of its own. A rating may be used as a training label only if the interaction's `date_updated` (or `read_at`) is before the cutoff; otherwise the rating may have been given after the cutoff and is treated as unknown.

## Label maturity
- **Minimum maturity window:** an interaction needs at least this much time between it and the training cutoff before its label counts as resolved. Interactions near the cutoff have had less time to show their outcome.
- **Unit:** days.
- Defined once here so every arm uses the same definition and the same values.
- **Separate sweep, not part of tuning:** every arm is run at each maturity value in a shared grid (e.g. u = 5, 10, … days), so arms can be compared at each value. The aim is to see results such as "E2 and E3 are best at u = 10 but worst at u = 5", for Miren to analyse.
- **Immature interactions** (younger than u): two treatments to test, (a) default label and (b) down-weighted. Not dropped. Both are run and the results decide (Q13).
- Related work to check: Chapelle, "Modeling Delayed Feedback in Display Advertising", KDD 2014 (labels that mature over time). On the reading list.

## Evaluation
- Metrics: NDCG@10, NDCG@20, Recall@20, HR@10; item coverage as a side measure. **[plan]**
- Seeds: at least 3 per arm, 5 for the final table; report mean and spread. **[plan]**
- Tuning: one hyperparameter search on E1, then the same settings for E2–E4. **[plan]**

## Outputs per run
`results/<arm>/<run-id>/`: config snapshot (arm, hypothesis, dataset version, split, label mapping, every hyperparameter, seed, commit) and `metrics.json` (metrics at each K, coverage, training time, hardware, best epoch, final loss, path to the loss curve). **[plan]**

## Decisions (Miren)
Numbers refer to the original open questions.
1. **Genre subset:** We will start with poetry as a baseline and expand as necessary
3. **Which timestamp orders the split?** Date Added
6. **Users with no 4–5 rating in their hold-out:** keep those held-out items. Each experiment decides on its own whether to keep or drop them (a per-arm config parameter). (Miren, 23 Dec; replaces "should be removed")
9. **Framework:** TensorFlow. Optimise for TensorFlow. (Miren, 23 Dec; was "tensorflow preferred, recbole or pytorch if tensorflow can't be used")
10. **Tuning:** to be done on e1 and then shared or to be determined after first iterations.
13. **Immature interactions:** run both and let the results decide
14. **Seeds in the sweep:** 3

## Deferred parameters (option 2, Miren 23 Dec)
The structure above is fixed. These values are decided later, each from the analysis named. Until then each is a parameter in `configs/S0.yaml` with no default value, and code refuses to run a final experiment while one is unset.

| # | parameter | decided from |
|---|---|---|
| 2 | Minimum-interactions filter | Pass-2 analysis on poetry after DD-01/02/03 (D4, to be drafted) |
| 4 | Cutoff date and validation split | DD-02 (D2), then D4 |
| 5 | Held-out items not rated 4–5 | D4 (how held-out items split by flow and rating) |
| 7 | Ranking protocol (full or sampled) | D4 (item count after cleaning) |
| 8 | Backbone model | Miren, after data analysis |
| 11 | Statistical test | Miren, after data analysis |
| 12 | Maturity grid (start 5, 10, 20, 30 days) | D3 gap distributions |

## Risks to note (flagged by Claude, for Miren to decide)
- **Test target and labels overlap:** the test target is defined by explicit ratings. Arms whose training labels use ratings (E2, possibly E3 and E4) train on the same signal the test rewards, while E1 does not. That may be exactly your argument, but a reviewer may ask about it, so it is worth stating explicitly in the paper. Miren: Noted. 
- **Run time limits other choices:** keeping a run to minutes on a laptop limits the subset size and the backbone. Miren: Let's just monitor this.

## Revisions
- 2026-12-23: Open questions split into Decisions and Deferred parameters (option 2), so S0 can be approved with its data-dependent values assigned to analyses. Q6 changed to keep held-out items, per-arm choice. Q9 set to TensorFlow. Requested by Miren; approval is Miren's.
