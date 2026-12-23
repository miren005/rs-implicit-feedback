# Data cleaning decisions

The restrictions Miren applies to the Goodreads interactions, in the order they are applied. Each entry links the decision to the data point it rests on, the exact file that holds that result, and what is needed to reproduce it. Written for the paper and thesis methods sections.

Pass 1 covers logical restrictions (records that cannot be true, and the time window). Pass 2 covers size reductions such as k-core and sampling.

Full interactions file: `goodreads_interactions_dedup.json.gz`, SHA-256 `962EEB0D…3ED9` (full hash in `data/README.md`). It has 228,648,342 rows, 876,145 users and 2,360,650 books.

| # | Pass | Date | Decision (Miren) | Rows before → after |
|---|---|---|---|---|
| DD-01 | 1 | 2026-12-23 | Drop invalid records | 228,648,342 → 227,255,801 (−1,392,541, 0.61%) |
| DD-02 | 1 | (pending D2) | Year window | |
| DD-03 | 1 | 2026-12-23 | Keep only users with at least one rating or review | users 876,145 → 818,828 (−57,317, 6.5%); rows 228,648,342 → 227,542,258 (−1,106,084, 0.48%); see entry for bounds after DD-01 |

---

## DD-01: Drop invalid records

- **Decided by:** Miren, 2026-12-23.
- **Decision:** drop every interaction record that fails one or more of the valid-record checks. The records are dropped, not the users.
- **Reason (Miren, verbatim):** "As you've said there about 1 million invalid records, lets drop those for those reasons." The reasons are the four checks below: dates that cannot be true or that contradict each other.
- **Checks** (contract D1, Q4). A record is valid if all of these hold:
  1. every date field that is present (`date_added`, `date_updated`, `started_at`, `read_at`) parses and lies between 2006-01-01 00:00:00 and 2017-12-31 23:59:59 UTC;
  2. `read_at` is not before `started_at`, when both are present;
  3. `date_updated` is not before `date_added`;
  4. a rated record (rating > 0) is marked read.
- **Data point:**

  | quantity | count |
  |---|---|
  | interactions | 228,648,342 |
  | valid records | 227,255,801 |
  | invalid records (fail at least one check) | 1,392,541 (0.61%) |
  | fail check 1: date range | 1,189,279 |
  | fail check 2: read before started | 3,770 |
  | fail check 3: updated before added | 203,278 |
  | fail check 4: rated but not read | 0 |

  A record can fail more than one check, so the four rows add up to slightly more than the invalid total.
- **Result file:** `results/D1/20261222-130145/01_full_totals.csv`, also section 1 of `results/D1/20261222-130145/summary.md`.
- **To reproduce:**
  - Contract: `contracts/D1-users-all-genres.md` (approved 2026-12-22).
  - Config: `configs/D1.yaml`, SHA-256 `5262F320…9E49`.
  - Code: `scripts/d1_users.py`, SHA-256 `361830C6…9053`, together with `scripts/d0_profile.py`, SHA-256 `373EEDBE…1BD4`.
  - Input: the full interactions file above, at `<data_root>/raw/` (`configs/paths.yaml`).
  - Command: `python scripts/d1_users.py`. The run took 8,458 s on the laptop.
  - Environment: Python 3.12, pandas 2.2.3, numpy 1.26.4, PyYAML.
  - `run.json` stamps commit `3ebadf2`, but the D1 script was not yet committed at that point. The file hashes above pin the exact code; this entry will be updated with the commit that contains them once it is pushed.
- **Open:** check 1 removes a whole record when any one of its four dates is out of range. For example, a record with a valid `date_added` and a `read_at` of 1950 is dropped, including its shelving event. D2 measure 3 breaks the 1,189,279 failures down by which date column failed, so this can be confirmed or revised.

## DD-03: Keep only users with explicit feedback

- **Decided by:** Miren, 2026-12-23.
- **Decision:** remove every user who has no explicit interaction, meaning not one rating (rating > 0) and not one review (non-empty `review_text_incomplete`). All of that user's records are removed.
- **Reason (Miren, verbatim):** "I can confirm my hypotheses against and users that dont have explicit data available. So we must remove all of them."
- **Definitions:** rated and reviewed as in contract D1 (Q2, Q3). A review with no rating counts as explicit: 283,912 user-book pairs are shelved and reviewed but neither read nor rated (D1 section 2).
- **Method of evidence retrieval:**
  1. D1 (`scripts/d1_users.py`) streamed the full interactions file and wrote one row per user, with that user's count of interactions, read, rated, reviewed, valid records (DD-01 checks) and per-genre rows. Output: `<data_root>/processed/D1_users.csv.gz`.
  2. `scripts/d1_explicit_users.py` reads that table, labels a user explicit if rated > 0 or reviewed > 0, and sums each group's per-user counts. It makes no further pass over the raw files.
- **Data point:**

  | group | users | interactions | read | rated | reviewed | valid (DD-01) |
  |---|---|---|---|---|---|---|
  | all users | 876,145 | 228,648,342 | 112,131,203 | 104,551,549 | 16,219,149 | 227,255,801 |
  | kept | 818,828 (93.5%) | 227,542,258 (99.5%) | 112,028,651 | 104,551,549 | 16,219,149 | 226,154,811 |
  | removed | 57,317 (6.5%) | 1,106,084 (0.5%) | 102,552 | 0 | 0 | 1,100,990 |

- **Interaction with DD-01:** the D1 table counts all records. If invalid records are dropped first, a kept user could lose their only explicit record. Bounds:
  - 817,955 users are certain to keep a valid rating or review (no invalid records, or more ratings or reviews than invalid records);
  - 873 users are at risk, with 219,303 valid records between them;
  - so the true number kept after DD-01 is between 817,955 and 818,828.
- **Order of application:** DD-01, then DD-02 (year window), then DD-03. A year window can remove a user's only explicit records, so the final DD-03 count is recomputed on the records left after DD-01 and DD-02. The figures above are the evidence for the decision, not the final dataset size.
- **Result files:** `results/D1/20261223-081056-explicit/01_explicit_split.csv` (table above), `02_dd01_bounds.csv` (bounds), `03_kept_per_user.csv` and `04_per_genre.csv` (kept users per genre), and `summary.md`.
- **To reproduce:**
  - Input: `D1_users.csv.gz`, SHA-256 `5FA6598C…0C68` (full hash in `run.json`), produced by D1 run `results/D1/20261222-130145` (replication under DD-01).
  - Code: `scripts/d1_explicit_users.py`, SHA-256 `B063FE6B…3FED`, together with `scripts/d0_profile.py`, SHA-256 `373EEDBE…1BD4`.
  - Config: `configs/D1.yaml`, SHA-256 `5262F320…9E49`.
  - Command: `python scripts/d1_explicit_users.py`. It runs in seconds.
  - Environment: Python 3.12.10, pandas 2.2.3.

## DD-02: Year window

To be filled in from contract D2 once Miren decides.
