---
id: D0
title: Data profile of the Goodreads poetry subset (descriptive, no modelling)
status: approved
proposition:           # none: supports S0
target: both
config: configs/D0.yaml
approved_by: Miren
approved_on: 2026/12/22
---

> Purpose: produce the facts Miren needs to answer S0's open questions. Describes the data only. No models, no labels, no recommendations: tables and figures for Miren to read and decide from.

## Dataset
- **Source:** UCSD Goodreads (Wan & McAuley), genre files from `https://mcauleylab.ucsd.edu/public_datasets/gdrive/goodreads/byGenre/`. Collected late 2017. Licence: academic use only, no redistribution.
- **Files:** `goodreads_interactions_poetry.json.gz`, `goodreads_reviews_poetry.json.gz`, `goodreads_books_poetry.json.gz`.
- **Stored at:** `<data_root>/raw/` (from `configs/paths.yaml`), untouched. SHA-256 of each file recorded in `data/README.md`.
- **Subset / filtering / split:** none applied in D0. Candidate filters and cutoffs are only *simulated* to show their effect.

## What it measures

| # | Measure | Answers S0 |
|---|---|---|
| 1 | Counts: users, books, interactions, reviews; interactions per user and per book (distribution) | Q2, Q7, Q10 |
| 2 | Effect of minimum-interactions filters (k-core) at candidate thresholds: users, books, interactions left | Q2 |
| 3 | The four timestamps (`date_added`, `date_updated`, `started_at`, `read_at`): how often each is missing or invalid, and how often they disagree in order | Q3 |
| 4 | Interactions over calendar time (per month) | Q4 |
| 5 | Candidate global cutoff dates: interactions, users and books in train and test for each; users present on both sides; share of test interactions rated 4–5 | Q4, Q6 |
| 6 | Ratings: share of interactions rated (`rating` > 0), distribution of 1–5 | Q5, Q6 |
| 7 | Rating date rule: share of training ratings usable at each candidate cutoff (`date_updated` or `read_at` before the cutoff) | rating rule |
| 8 | Label maturity: days from `date_added` to the interaction's next recorded outcome (`started_at`, `read_at`, `date_updated`). Shows how much of the outcome is seen within 5, 10, 20, 30 days | Q12 |
| 9 | **Interaction flows per user-book pair.** Each pair is classed by the combination of states it reached: shelved only; shelved + read; shelved + read + rated; shelved + read + rated + reviewed; and every other combination that occurs (e.g. rated but not marked read, started but not read). Count of pairs per flow, and the number of users and books involved in each. Also checks that each user-book pair appears once (duplicates counted) | H1, E3, E4, E5 |
| 10 | **Timestamp completeness per flow.** For each flow in 9: how many pairs have each timestamp (`date_added`, `started_at`, `read_at`, `date_updated`), and how many have every timestamp that flow could have | H1, E5, Q3 |
| 11 | **Filter and cutoff together** (added 22 Dec): for each k × cutoff, the k-core is computed on the training data only (so the filter uses no test-period information); test keeps only users and books that survive in training. Reports train users, books, interactions; test interactions; and evaluable test users (at least one 4–5★ test book) | Q2, Q4, Q6 |
| 12 | **Prior and post history per training interaction** (added 22 Dec): for each k × cutoff, how many of the same user's training interactions come before and after each interaction (by `date_added`). Distribution, and share of interactions with at least one later interaction within each maturity checkpoint | E5, H2, Q12 |

## Outputs
`results/D0/<run-id>/`: one CSV per measure, a figure for measures 1, 4, 8 and 9, and `summary.md` collecting every table. Committed. Numbers only, no interpretation.

## Code and compute
Python with pandas and matplotlib (`scripts/d0_profile.py`). Runs on the laptop in minutes; no GPU.

## Seeds / repeats
Not applicable (deterministic).

## Open questions
1. **Candidate k-core thresholds** to simulate: proposed 5, 10, 20 (users and books alike). Miren: Accept
2. **Candidate cutoff dates** to simulate: proposed the dates at which 70%, 80% and 90% of interactions have happened. Miren: Accept
3. **Maturity checkpoints:** proposed 5, 10, 20, 30, 60, 90 days (your S0 grid plus longer, to see where it levels off). Miren: Accept
4. **What counts as "reviewed":** proposed non-empty review text. On Goodreads every shelf entry may carry a `review_id` even with no text, so `review_id` alone would overcount. D0 will report both counts so the difference is visible. Miren: Accept

## Revisions
- 2026-12-22: added measures 11 and 12, requested by Miren after the first run. Assumption (Claude's, for Miren to check): the k-core in measure 11 is computed on training data only, to avoid using test-period information.
