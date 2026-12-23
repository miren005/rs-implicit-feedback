# DD-03 evidence: users with explicit interactions

Run `20261223-081056-explicit`, commit `3ebadf2`. Input: D1 users table `C:\data\goodreads\processed\D1_users.csv.gz` (SHA-256 `5FA6598C2772BF22361EE1CA4A20C1C7806CE0A6B0077C25A63E9EB73AA30C68`). Descriptive only.

## 1. Users with and without explicit interactions (all records, before DD-01)

Counts are sums over users of the D1 per-user columns. 'valid' = records passing the DD-01 checks, so the 'valid' column of the kept row is the number of records left after DD-01 and DD-03, given the kept-user set (see section 2 for how far that set can move under DD-01).

| group | users | interactions | read | rated | reviewed | valid | share of users | share of interactions |
|---|---|---|---|---|---|---|---|---|
| all users | 876,145 | 228,648,342 | 112,131,203 | 104,551,549 | 16,219,149 | 227,255,801 | 1.0 | 1.0 |
| kept: >= 1 rating or review | 818,828 | 227,542,258 | 112,028,651 | 104,551,549 | 16,219,149 | 226,154,811 | 0.9346 | 0.9952 |
| removed: no rating and no review | 57,317 | 1,106,084 | 102,552 | 0 | 0 | 1,100,990 | 0.0654 | 0.0048 |

## 2. Kept users if DD-01 is applied first (bounds)

A user is certain to keep an explicit interaction if they have no invalid records, or more ratings (or more reviews) than invalid records. The exact count needs a pass over valid records only.

| quantity | count |
|---|---|
| upper bound: kept on all records | 818,828 |
| lower bound: certain to keep a valid rating or review | 817,955 |
| at risk: every explicit record could be among the invalid ones | 873 |
| valid records of at-risk users | 219,303 |

## 3. Kept users: explicit and total interactions per user

| statistic | rated | reviewed | interactions |
|---|---|---|---|
| min | 0.0 | 0.0 | 1.0 |
| p25 | 22.0 | 0.0 | 41.0 |
| median | 55.0 | 1.0 | 112.0 |
| p75 | 140.0 | 9.0 | 284.0 |
| p90 | 309.0 | 38.0 | 631.0 |
| p99 | 1,063.0 | 333.0 | 2,454.0 |
| max | 38,884.0 | 21,812.0 | 119,777.0 |
| mean | 127.7 | 19.8 | 277.9 |

## 4. Users per genre file, before and after

Genre rows are all records in that genre file (genre files were not checked for validity).

| genre | users before | users kept | genre rows before | genre rows of kept users |
|---|---|---|---|---|
| children | 542,145 | 534,580 | 10,059,349 | 10,015,717 |
| comics_graphic | 342,415 | 337,959 | 7,347,630 | 7,316,820 |
| fantasy_paranormal | 726,932 | 709,050 | 55,397,550 | 55,194,926 |
| history_biography | 761,215 | 733,471 | 31,479,229 | 31,305,724 |
| mystery_thriller_crime | 676,075 | 662,490 | 24,799,896 | 24,697,597 |
| poetry | 377,799 | 371,663 | 2,734,350 | 2,711,057 |
| romance | 655,454 | 639,077 | 42,792,856 | 42,634,915 |
| young_adult | 644,686 | 630,676 | 34,919,254 | 34,796,925 |
