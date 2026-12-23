---
id: D3
title: Timestamp audit (pass 1, logical restrictions)
status: approved
proposition:           # none: supports S0 (data restrictions) and E3 (level thresholds)
target: both
config: configs/D3.yaml
approved_by: Miren
approved_on: 2026/12/23
---

/urpose: show how far each Goodreads timestamp can be trusted for time-based analysis and modelling before /nything is filtered on it.
It answers four questions:
- Should read records with no `read_at` be kept or dropped?
- Where should E3's level-2/3 time threshold sit?
- Is "read before shelving" (E3 level 4) real, or an artefact of bulk imports?
- Are the timestamps in user time or server time?

Descriptive only, no modelling. No filter follows from D3 by itself: any filter becomes a DD-xx decision by Miren.

## Dataset
- **Source:** UCSD Goodreads full de-duplicated interactions file, `goodreads_interactions_dedup.json.gz` (SHA-256 in `data/README.md`), at `<data_root>/raw/`.
- **Restrictions already applied:** DD-01 (invalid records dropped). DD-02 is not applied, because the year window is not set yet. Every measure is also broken down by year of `date_added`, so the effect of any window can be read off.
- **Breakdown by DD-03:** every table reports all valid records, and the subset kept by DD-03 (users with at least one rating or review).

## What the timestamps mean
Published (UCSD): no definitions for any of the four date fields. Only `is_read`, `rating` and `review_text_incomplete` are described. See `docs/dataset-timestamps.md`.

Claude's interpretation, from how the Goodreads site behaves, not published:

| column | interpretation |
|---|---|
| `date_added` | Record created (book first shelved), on the system clock |
| `date_updated` | Last change of any kind to the record, overwritten each time |
| `read_at` | Finish date. Set when the book is marked read; the user can edit or clear it |
| `started_at` | Start date, entered by the user |

D3 measures how these fields behave. It does not prove what they mean.

## What it produces
`results/D3/<run-id>/`, committed. A `summary.md`, one CSV per table, the figures, and `run.json` with config, code and input hashes.

1. **Coverage by flow.** For each of the eight D1 flows: the share of records with a valid `started_at`, a valid `read_at`, and both. This is the full-file version of D0 section 10.
2. **`read_at` fill rate per user.** Among users with at least one read record, the share of their read records that have `read_at`. Reported as:
   - the distribution (deciles, and a histogram);
   - the number of users and read records in each fill-rate band (bands in Q3);
   - the number of rated records in each band, so the cost to ground truth of keeping only high-fill users is visible.
3. **Order between timestamps, by flow.** Count before / same second / same day / after for these pairs:
   - `read_at` vs `date_added`;
   - `started_at` vs `date_added`;
   - `read_at` vs `started_at`;
   - `date_updated` vs `date_added`;
   - `date_updated` vs `read_at`.

   This is the full-file version of D0 section 3, with "same day" added.
4. **Gap distributions** (in days), for these gaps:
   - `read_at − date_added`, split into negative (read before shelving) and positive;
   - `started_at − date_added`;
   - `read_at − started_at` (reading duration).

   Reported as quantiles (1, 5, 10, 25, 50, 75, 90, 95, 99) and a log-scale histogram. This is the evidence for E3's level-2/3 threshold.
5. **Same-second bursts.** A burst is several records from one user with the same `date_added` to the second (definition in Q2). Reported:
   - the number of bursts by size band;
   - the share of records in bursts;
   - the number of users with at least one burst;
   - bursts per year.

   For the records where `read_at` is before `date_added` (E3 level 4), the share that sit inside bursts. This tests the bulk-import explanation.
6. **One-action records.** By flow, the share where `date_updated` equals `date_added` to the second. In the poetry subset this was 49% of read+rated records.
7. **UTC offsets.** For each date column, the distribution of the written offset (for example −0700 or −0800).
   - If almost every value is −0700 or −0800, the timestamps are probably in server time (US Pacific), not the user's local time.
   - That matters for time-of-day and seasonality analysis, and for D2's "local date_added" periods.
8. **Figure:** example user timelines. A few users are drawn at random with a fixed seed (Q4). Each user's records are plotted on one time axis, with a marker per timestamp field. This is the visual explanation of the four fields that Miren asked for.

## Code and compute
- **Code:** `scripts/d3_timestamps.py`, reusing D1's parser and checks.
- **Pass 1:** one pass over the full file (about 2.5 hours on the laptop, as D2). It writes a compact intermediate file of integer timestamps per record to `C:/data/rsif-runs/D3/`. That file is not committed; it is about 5–7 GB on disk.
- **Pass 2:** the per-user measures (2 and 5) read the intermediate file, so they are correct even if a user's records are spread through the raw file.
- **No laptop sleep during the run.**

## Open questions
1. **Population:** all DD-01-valid records with a DD-03 breakdown (proposed)? Or only DD-03 kept users? Miren: Go with all valid DD-01 records with DD-03 breakdown.
2. **Burst definition:** same user and identical `date_added` second (proposed)? Also report same-minute bursts? Size bands proposed: 1, 2–9, 10–99, 100+. Miren: Let's just report same second, cause same minute maybe misleading. If same second ends up at zero, we would notice something.
3. **Fill-rate bands (measure 2):** proposed 0%, 1–24%, 25–49%, 50–74%, 75–99%, 100%. Miren: Happy.
4. **Example timelines (measure 8):** include them? If yes, how many users (proposed 6)? Drawn at random, or one from each fill-rate band? Miren: Draw 8 please.
5. **Same-day rule (measure 3):** compare calendar days in the written offset (proposed), or in UTC? Miren: Go with proposed.

## Revisions
