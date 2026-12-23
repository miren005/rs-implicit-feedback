# D1 users across all genres

Run `20261222-130145`, commit `3ebadf2`, config `configs/D1.yaml`, 8,458.2 s. Users table: `C:\data\goodreads\processed\D1_users.csv.gz` (876,145 rows, not in git). Descriptive only: no interpretation.

## 1. Full file totals

Reviewed = non-empty review_text_incomplete (D1 Q3). A record can fail more than one check.

| quantity | count |
|---|---|
| users | 876,145 |
| books | 2,360,650 |
| interactions | 228,648,342 |
| read | 112,131,203 |
| rated | 104,551,549 |
| reviewed | 16,219,149 |
| valid records | 227,255,801 |
| fail_date_range | 1,189,279 |
| fail_read_before_start | 3,770 |
| fail_updated_before_added | 203,278 |
| fail_rated_not_read | 0 |

## 2. Flows across all genres

| flow | pairs | share |
|---|---|---|
| shelved only | 116,233,227 | 0.5083 |
| shelved + reviewed | 283,912 | 0.0012 |
| shelved + rated | 0 | 0.0 |
| shelved + rated + reviewed | 0 | 0.0 |
| shelved + read | 7,289,664 | 0.0319 |
| shelved + read + reviewed | 289,990 | 0.0013 |
| shelved + read + rated | 88,906,302 | 0.3888 |
| shelved + read + rated + reviewed | 15,645,247 | 0.0684 |

## 3. Genre files vs the full file

If the sum of genre rows exceeds the full file, books (and so user-book rows) sit in more than one genre. 'Not in full file' is the ID check.

| genre | rows | users | books | users not in full file | books not in full file |
|---|---|---|---|---|---|
| children | 10,059,349 | 542,145 | 124,082 | 0 | 0 |
| comics_graphic | 7,347,630 | 342,415 | 89,411 | 0 | 0 |
| fantasy_paranormal | 55,397,550 | 726,932 | 258,585 | 0 | 0 |
| history_biography | 31,479,229 | 761,215 | 302,934 | 0 | 0 |
| mystery_thriller_crime | 24,799,896 | 676,075 | 219,234 | 0 | 0 |
| poetry | 2,734,350 | 377,799 | 36,514 | 0 | 0 |
| romance | 42,792,856 | 655,454 | 335,447 | 0 | 0 |
| young_adult | 34,919,254 | 644,686 | 93,398 | 0 | 0 |
| sum of genre files | 209,530,114 |  |  |  |  |
| full file (net) | 228,648,342 | 876,145 | 2,360,650 |  |  |

## 4. Number of genres each user appears in

0 = the user's books are in no genre file.

| genres | users | share |
|---|---|---|
| 0 | 20,090 | 0.0229 |
| 1 | 51,817 | 0.0591 |
| 2 | 51,846 | 0.0592 |
| 3 | 61,823 | 0.0706 |
| 4 | 80,347 | 0.0917 |
| 5 | 116,811 | 0.1333 |
| 6 | 151,582 | 0.1730 |
| 7 | 163,824 | 0.1870 |
| 8 | 178,005 | 0.2032 |

## 5a. Poetry users: activity inside vs outside the genre

377,799 users with at least one poetry interaction. Share is capped at 1 (a book can be in several genres).

| statistic | poetry interactions | all interactions (net) | share that is poetry |
|---|---|---|---|
| min | 1.0 | 1.0 | 0.0001 |
| p25 | 1.0 | 93.0 | 0.0069 |
| median | 3.0 | 207.0 | 0.0156 |
| p75 | 6.0 | 457.0 | 0.0353 |
| p90 | 15.0 | 911.0 | 0.0758 |
| p99 | 72.0 | 3,444.0 | 0.3333 |
| max | 2,924.0 | 119,777.0 | 1.0 |
| mean | 7.2 | 429.3 | 0.0349 |

## 5b. Poetry users also present in other genres

| genre | poetry users present | share |
|---|---|---|
| children | 316,895 | 0.8388 |
| comics_graphic | 219,649 | 0.5814 |
| fantasy_paranormal | 351,031 | 0.9291 |
| history_biography | 370,003 | 0.9794 |
| mystery_thriller_crime | 341,281 | 0.9033 |
| romance | 334,282 | 0.8848 |
| young_adult | 314,828 | 0.8333 |

## 6. Valid share per user (all users in the full file)

| statistic | valid share | interactions per user |
|---|---|---|
| min | 0.0 | 1.0 |
| p25 | 1.0 | 32.0 |
| median | 1.0 | 100.0 |
| p75 | 1.0 | 265.0 |
| p90 | 1.0 | 601.0 |
| p99 | 1.0 | 2,370.0 |
| max | 1.0 | 119,777.0 |
| mean | 0.9955 | 261.0 |
