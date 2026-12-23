# D0 data profile: Goodreads poetry

Run `20261222-112718`, commit `3ebadf2`, config `configs/D0.yaml`, 791.3 s. Descriptive only: no interpretation.

## 1. Counts

| quantity | count |
|---|---|
| users | 377,799 |
| books (in interactions) | 36,514 |
| books (metadata file) | 36,514 |
| interactions (user-book rows) | 2,734,350 |
| review records (reviews file) | 154,555 |
| review records with non-empty text | 154,392 |

## 1. Interactions per user and per book

| statistic | interactions per user | interactions per book |
|---|---|---|
| min | 1.0 | 1.0 |
| p25 | 1.0 | 5.0 |
| median | 3.0 | 12.0 |
| p75 | 6.0 | 35.0 |
| p90 | 15.0 | 104.0 |
| p99 | 72.0 | 935.6 |
| max | 2,924.0 | 76,107.0 |
| mean | 7.2 | 74.9 |

## 2. Minimum-interactions filter (k-core, users and books alike)

Iterative: users and books with fewer than k interactions are removed until none remain. All shelf rows count as interactions.

| k | users | books | interactions | share of interactions kept | rounds |
|---|---|---|---|---|---|
| 5 | 125,955 | 26,320 | 2,234,384 | 0.8172 | 7 |
| 10 | 61,672 | 17,724 | 1,756,718 | 0.6425 | 11 |
| 20 | 24,096 | 9,502 | 1,142,734 | 0.4179 | 11 |

## 3. Timestamps: missing and invalid

Valid range: 2006-01-01 to 2017-12-31 (assumption in configs/D0.yaml).

| timestamp | empty | unparseable | outside valid range | valid | share valid |
|---|---|---|---|---|---|
| date_added | 0 | 0 | 41 | 2,734,309 | 1.0000 |
| date_updated | 0 | 0 | 0 | 2,734,350 | 1.0 |
| started_at | 2,416,528 | 4 | 880 | 316,938 | 0.1159 |
| read_at | 2,309,891 | 6 | 21,485 | 402,968 | 0.1474 |

## 3. Timestamps: order agreement

For each pair, the first is expected to come after the second.

| pair (A vs B) | both present | A before B | A equals B | A after B | share A before B |
|---|---|---|---|---|---|
| started_at vs date_added | 316,938 | 116,643 | 68,112 | 132,183 | 0.3680 |
| read_at vs date_added | 402,968 | 100,938 | 877 | 301,153 | 0.2505 |
| read_at vs started_at | 268,482 | 47 | 24,640 | 243,795 | 0.0002 |
| date_updated vs date_added | 2,734,309 | 2,433 | 1,251,302 | 1,480,574 | 0.0009 |
| date_updated vs read_at | 402,968 | 27,346 | 161,653 | 213,969 | 0.0679 |

## 4. Interactions over time (by year; monthly counts in the CSV and figure)

| year | interactions (date_added) |
|---|---|
| 2006 | 105 |
| 2007 | 44,198 |
| 2008 | 71,152 |
| 2009 | 78,885 |
| 2010 | 91,283 |
| 2011 | 163,362 |
| 2012 | 305,177 |
| 2013 | 369,400 |
| 2014 | 362,239 |
| 2015 | 374,769 |
| 2016 | 470,184 |
| 2017 | 403,555 |

## 5. Candidate global cutoff dates

Cutoffs on `date_added` (S0 Q3 still open). Interactions with no valid date_added are excluded.

| quantile | cutoff | train interactions | train users | train books | test interactions | test users | test books | users in both | books in both | share of test interactions rated 4-5 | users in both with a 4-5 test interaction | share of users in both with a 4-5 test interaction |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.7000 | 2016-01-28 | 1,914,016 | 294,669 | 32,813 | 820,293 | 164,098 | 29,236 | 80,969 | 25,535 | 0.2172 | 34,796 | 0.4297 |
| 0.8000 | 2016-09-15 | 2,187,447 | 324,781 | 34,391 | 546,862 | 127,392 | 25,868 | 74,375 | 23,745 | 0.2049 | 28,868 | 0.3881 |
| 0.9000 | 2017-03-22 | 2,460,878 | 353,053 | 35,606 | 273,431 | 81,215 | 20,845 | 56,470 | 19,937 | 0.1957 | 18,805 | 0.3330 |

## 6. Ratings

Rated interactions: 1,229,059 (44.9%). Among rated: 1★ 1.7%, 2★ 5.2%, 3★ 19.4%, 4★ 33.0%, 5★ 40.8%.

| rating | interactions | share of all |
|---|---|---|
| not rated (0) | 1,505,291 | 0.5505 |
| 1 stars | 20,497 | 0.0075 |
| 2 stars | 64,084 | 0.0234 |
| 3 stars | 237,942 | 0.0870 |
| 4 stars | 405,565 | 0.1483 |
| 5 stars | 500,971 | 0.1832 |

## 7. Rating date rule: training ratings usable at each cutoff

Rule from S0: a rating counts as a training label only if date_updated or read_at is before the cutoff.

| quantile | cutoff | rated training interactions | share with date_updated before cutoff | share with read_at before cutoff | share usable (either) | usable ratings |
|---|---|---|---|---|---|---|
| 0.7000 | 2016-01-28 | 986,218 | 0.9434 | 0.2190 | 0.9608 | 947,589 |
| 0.8000 | 2016-09-15 | 1,075,575 | 0.9568 | 0.2426 | 0.9712 | 1,044,589 |
| 0.9000 | 2017-03-22 | 1,155,495 | 0.9711 | 0.2681 | 0.9811 | 1,133,707 |

## 8. Label maturity: days from date_added to a later recorded outcome

"Share within k days" is among interactions that have that outcome. Interactions with no later outcome are not in those shares; their number is all interactions minus column 2.

| outcome | interactions with an outcome after date_added | share of all interactions | median days | share within 5 days | share within 10 days | share within 20 days | share within 30 days | share within 60 days | share within 90 days |
|---|---|---|---|---|---|---|---|---|---|
| started_at | 132,183 | 0.0483 | 11.8 | 0.4411 | 0.4869 | 0.5461 | 0.5847 | 0.6597 | 0.7084 |
| read_at | 301,153 | 0.1101 | 7.2 | 0.4565 | 0.5372 | 0.6210 | 0.6714 | 0.7505 | 0.7942 |
| date_updated | 1,480,574 | 0.5415 | 0.0003 | 0.6702 | 0.6927 | 0.7182 | 0.7350 | 0.7661 | 0.7866 |
| earliest of the three | 1,481,123 | 0.5417 | 0.0002 | 0.6997 | 0.7226 | 0.7482 | 0.7645 | 0.7939 | 0.8128 |

## 9. Interaction flows per user-book pair

States: read = `is_read`; rated = rating > 0; reviewed = non-empty review text (contract Q4). Every pair is shelved. Duplicate user-book pairs found: 0. Pairs with a review_id but no review text: 2,579,958; pairs with non-empty review_text_incomplete: 155,414.

| flow | pairs | users | books | share of pairs |
|---|---|---|---|---|
| shelved only | 1,417,514 | 240,468 | 31,122 | 0.5184 |
| shelved + read | 81,057 | 45,349 | 15,388 | 0.0296 |
| shelved + read + rated | 1,081,387 | 254,718 | 30,345 | 0.3955 |
| shelved + read + rated + reviewed | 147,672 | 45,724 | 35,337 | 0.0540 |
| shelved + read + reviewed | 3,494 | 2,191 | 2,599 | 0.0013 |
| shelved + reviewed | 3,226 | 1,850 | 2,443 | 0.0012 |

## 10. Timestamp completeness per flow

Counts are valid timestamps (measure 3). "Expected": date_added for every pair; started_at and read_at as well for pairs marked read (Claude's definition, for Miren to check).

| flow | pairs | date_added | date_updated | started_at | read_at | date_updated after date_added | expected timestamps | pairs with all expected | share with all expected |
|---|---|---|---|---|---|---|---|---|---|
| shelved only | 1,417,514 | 1,417,484 | 1,417,514 | 0 | 0 | 709,516 | date_added | 1,417,484 | 1.0000 |
| shelved + read | 81,057 | 81,057 | 81,057 | 66,185 | 38,325 | 71,155 | date_added, started_at, read_at | 25,889 | 0.3194 |
| shelved + read + rated | 1,081,387 | 1,081,376 | 1,081,387 | 173,818 | 249,581 | 546,822 | date_added, started_at, read_at | 167,530 | 0.1549 |
| shelved + read + rated + reviewed | 147,672 | 147,672 | 147,672 | 74,740 | 112,020 | 146,711 | date_added, started_at, read_at | 73,196 | 0.4957 |
| shelved + read + reviewed | 3,494 | 3,494 | 3,494 | 2,195 | 3,042 | 3,436 | date_added, started_at, read_at | 1,867 | 0.5343 |
| shelved + reviewed | 3,226 | 3,226 | 3,226 | 0 | 0 | 2,934 | date_added | 3,226 | 1.0 |

## 11. Filter and cutoff together

k-core computed on training data only; test keeps users and books that survive in training (assumption, see D0 Revisions).

| k | quantile | cutoff | train users | train books | train interactions | test interactions | test users | evaluable test users (at least one 4-5 test book) |
|---|---|---|---|---|---|---|---|---|
| 5 | 0.7000 | 2016-01-28 | 89,291 | 21,458 | 1,505,378 | 250,137 | 36,286 | 16,626 |
| 5 | 0.8000 | 2016-09-15 | 101,585 | 23,272 | 1,744,089 | 212,013 | 36,662 | 15,008 |
| 5 | 0.9000 | 2017-03-22 | 113,781 | 24,858 | 1,985,687 | 129,437 | 30,773 | 10,543 |
| 10 | 0.7000 | 2016-01-28 | 41,258 | 13,547 | 1,140,027 | 165,104 | 19,830 | 9,503 |
| 10 | 0.8000 | 2016-09-15 | 47,902 | 15,073 | 1,339,744 | 143,930 | 20,781 | 8,933 |
| 10 | 0.9000 | 2017-03-22 | 54,710 | 16,365 | 1,543,287 | 89,515 | 18,476 | 6,538 |
| 20 | 0.7000 | 2016-01-28 | 15,141 | 6,792 | 703,092 | 85,570 | 8,239 | 4,055 |
| 20 | 0.8000 | 2016-09-15 | 17,886 | 7,691 | 840,486 | 76,954 | 8,940 | 3,952 |
| 20 | 0.9000 | 2017-03-22 | 20,902 | 8,599 | 987,313 | 49,557 | 8,465 | 3,007 |

## 12. Prior and post history per training interaction

Counts the same user's other training interactions strictly before / after each one by date_added. Ties (same timestamp) count as neither.

| k | quantile | train interactions | median prior | median post | share with no prior | share with no post | share with a later interaction within 5 days | share with a later interaction within 10 days | share with a later interaction within 20 days | share with a later interaction within 30 days | share with a later interaction within 60 days | share with a later interaction within 90 days |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 0.7000 | 1,505,378 | 10.0 | 10.0 | 0.0599 | 0.0595 | 0.6287 | 0.6742 | 0.7227 | 0.7522 | 0.8016 | 0.8296 |
| 5 | 0.8000 | 1,744,089 | 10.0 | 10.0 | 0.0587 | 0.0584 | 0.6155 | 0.6624 | 0.7126 | 0.7435 | 0.7953 | 0.8247 |
| 5 | 0.9000 | 1,985,687 | 11.0 | 11.0 | 0.0577 | 0.0574 | 0.6028 | 0.6512 | 0.7033 | 0.7355 | 0.7896 | 0.8200 |
| 10 | 0.7000 | 1,140,027 | 15.0 | 15.0 | 0.0366 | 0.0363 | 0.6660 | 0.7154 | 0.7673 | 0.7983 | 0.8482 | 0.8753 |
| 10 | 0.8000 | 1,339,744 | 15.0 | 15.0 | 0.0361 | 0.0359 | 0.6519 | 0.7028 | 0.7565 | 0.7889 | 0.8414 | 0.8699 |
| 10 | 0.9000 | 1,543,287 | 15.0 | 15.0 | 0.0358 | 0.0355 | 0.6385 | 0.6909 | 0.7466 | 0.7802 | 0.8351 | 0.8649 |
| 20 | 0.7000 | 703,092 | 23.0 | 23.0 | 0.0219 | 0.0216 | 0.7049 | 0.7586 | 0.8126 | 0.8438 | 0.8914 | 0.9155 |
| 20 | 0.8000 | 840,486 | 24.0 | 24.0 | 0.0216 | 0.0213 | 0.6911 | 0.7468 | 0.8029 | 0.8356 | 0.8858 | 0.9114 |
| 20 | 0.9000 | 987,313 | 24.0 | 24.0 | 0.0215 | 0.0212 | 0.6779 | 0.7350 | 0.7933 | 0.8274 | 0.8802 | 0.9070 |
