---
id: D2
title: Interactions per year, by interaction type (pass 1, logical restrictions)
status: approved
proposition:           # none: supports S0 (data restrictions)
target: both
config: configs/D2.yaml
approved_by: Miren
approved_on: 2026/12/23
---

/ Purpose: show how interactions are spread across years, so Miren can choose a year window (DD-02 in `docs/data-decisions.md`). A narrow window limits era effects on the modelling. Descriptive only, no modelling.

## Dataset
- **Source:** UCSD Goodreads full de-duplicated interactions file, `goodreads_interactions_dedup.json.gz` (SHA-256 in `data/README.md`), at `<data_root>/raw/`.
- **Columns:**

  | column | type | meaning |
  |---|---|---|
  | `user_id` | string (hash) | user |
  | `book_id` | string | book |
  | `review_id` | string (hash) | ID of the user-book record |
  | `is_read` | bool | marked read |
  | `rating` | int 0–5 | 0 = not rated |
  | `review_text_incomplete` | string | review text, empty if none |
  | `date_added` | timestamp string | shelved |
  | `date_updated` | timestamp string | last change to the record |
  | `read_at` | timestamp string | finished reading, often empty |
  | `started_at` | timestamp string | started reading, often empty |

- **Restriction already applied:** DD-01. Invalid records are dropped before counting.
- **Processing:** chunked reading as in D1, so RAM stays bounded.

## What it produces
`results/D2/<run-id>/`, committed. A `summary.md`, one CSV per table, the figure, and `run.json` with commit, config and file hashes.

1. **Interactions per year (valid records).** One row per year. Columns:
   - all interactions; shelved; read; rated; reviewed (non-empty review text, as D1 Q3);
   - the four flows as D0 measure 9;
   - unique users; unique books;
   - share of all valid interactions, and cumulative share.
2. **The same counts by month** for the whole period (Q2), to show where coverage starts and ends within a year.
3. **Invalid records (DD-01) by which date column failed:** the date-range failures split by `date_added`, `date_updated`, `started_at` and `read_at`.
4. **Figure:** interactions per year by type, for the paper.

## Year definition (Q1)
Proposed: the year of `date_added`, the moment the interaction enters the data. The same field is used as the D0 cutoff timestamp.

## Code and compute
- Code: `scripts/d2_years.py`, reusing D1's parser and checks.
- Compute: one pass over the full file, about 1.5 hours on the laptop.

## Open questions
1. **Which date sets the year:** `date_added` (proposed)? Alternatives: `date_updated`, or `read_at` for read records. Miren: Date Added sets the year
2. **Monthly breakdown (measure 2):** include it? Miren: Yes include the monthly breakdown and quarterly as this will give me a view of seasonality of interactions that i can use later in further analyses
3. **Measure 3 (failures by date column):** include it, so DD-01 can be checked? Miren: Yes

## Revisions
- 2026-12-23 (implementation, after approval): quarterly table added (Miren, Q2). All eight flows from D1 are reported, not only D0's four, because the full file has 283,912 reviewed-but-not-read pairs. Period = date_added as written (the user's recorded offset). `run.json` now records the input file's SHA-256 and the SHA-256 of every script and config used, so a result can be reproduced even before its code is committed.
