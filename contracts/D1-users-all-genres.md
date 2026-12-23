---
id: D1
title: Users across all Goodreads genres (interaction counts per type, valid records)
status: approved
proposition:           # none: supports S0 (profile scope)
target: both
config: configs/D1.yaml
approved_by: Miren
approved_on: 2026/12/22
---

> Purpose: show how much of each user's activity lies outside a single genre, so Miren can decide whether user profiles and E5 histories should use all genres. Descriptive only, no modelling.

## Dataset
- **Source:** UCSD Goodreads (Wan & McAuley), collected late 2017. Academic use only, no redistribution.
- **Files:** the eight genre interaction files (`byGenre/goodreads_interactions_<genre>.json.gz`, about 10.5 GB) and, if Q1 is (b), the full `goodreads_interactions_dedup.json.gz` (11 GB).
- **Stored at:** `<data_root>/raw/`. SHA-256 recorded in `data/README.md`.
- **Processing:** each file is read in chunks, one at a time, so RAM stays bounded.

## What it produces
1. **Users table** (`<data_root>/processed/D1_users.parquet`, not in git): one row per unique user, with
   - total interactions per type: shelved, read, rated, reviewed;
   - counts per flow (as D0 measure 9);
   - valid records (count and share), per the checks below;
   - per-genre interaction counts (one column per genre).
2. **Summary** (`results/D1/<run-id>/`, committed): users per genre, overlap of users between genres (how many genres each user appears in), and for poetry users the share of their activity that is poetry vs other genres. Distribution tables and `summary.md`. Numbers only.
3. **ID check:** whether `user_id` and `book_id` match across genre files and the full file.

## Valid-record checks (proposed, Q4)
A record is valid if all hold:
- every present date parses and lies in 2006-01-01 to 2017-12-31;
- `read_at` is not before `started_at` (when both present);
- `date_updated` is not before `date_added`;
- rated (rating > 0) implies marked read.

Not treated as invalid: `started_at` or `read_at` before `date_added` (25–37% of poetry rows in D0; users shelve books they already read).

## Code and compute
Python, pandas, chunked reading (`scripts/d1_users.py`). Laptop, no GPU. Roughly 1–2 hours, mostly reading compressed files.

## Open questions
1. **Genre overlap:** a book may sit in several genres, so the same user-book row can appear in several files. (a) de-duplicate user-book pairs across genre files while going through them, or (b) take net totals from the full de-duplicated file and use the genre files only for the per-genre breakdown? Proposed: (b).
2. **Interaction types:** shelved, read, rated, reviewed (as D0), plus flow counts? Proposed: yes.
3. **"Reviewed":** non-empty `review_text_incomplete` in the interactions files (D0: 155,414 vs 154,392 with full review text in poetry), avoiding several GB of review downloads? Proposed: yes.
4. **Valid-record checks:** as listed above?

## Revisions
- 2026-12-22 (implementation, no change to what is measured): users table written as `D1_users.csv.gz` instead of parquet (no parquet library installed). Dates parsed by a fixed-layout parser instead of pandas for speed (about 7x); checked identical to pandas on every poetry date. The only differences are 10 dates with years pandas cannot hold (2557, 2558, 1010, 0029), which both treat as invalid. The valid range now includes all of 31 Dec 2017.
- 2026-12-23 (follow-up query, requested by Miren, no new pass over the raw files): `scripts/d1_explicit_users.py` splits the users table into users with and without at least one rating or review, as evidence for DD-03 (`docs/data-decisions.md`). Output: `results/D1/20261223-081056-explicit/`.
