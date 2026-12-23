# Dataset timestamps: what the publishers document (stage 1)

Checked 2026-12-23 for the datasets in the survey's Table 2 (Bitcham 2026, "From Clicks to True Preference" rev3).
This is the web documentation only: nothing was downloaded or measured, except the Goodreads poetry figures, which come from D0.
Measuring the files themselves (stage 2) needs a contract.

Labels:
- **Published**: quoted from the publisher's own page.
- **Secondary**: from a third-party page that reproduces the publisher's text.
- **Interpretation**: Claude's reading, not stated by the publisher.
- **Not stated**: the page was read and does not say.
- **Not read**: the page could not be fetched.

## Summary

| dataset | timestamps per record | what the timestamp marks | explicit feedback | implicit feedback | span |
|---|---|---|---|---|---|
| Goodreads (UCSD) | 4: date_added, date_updated, started_at, read_at | Not stated for any of the four | rating, review | shelve, is_read | Not stated ("collected in late 2017") |
| MovieLens-25M | 1 | The rating (Secondary, TFDS) | rating | none | 1995-01-09 to 2019-11-21 (Secondary) |
| Amazon Reviews 2023 | 1 | "Time of the review (unix time)" (Published) | rating, review | none at user level; verified_purchase flag | May 1996 to Sep 2023 (Published) |
| Amazon Reviews 2018 | 1 (two formats) | "time of the review" (Published) | rating, review | none at user level | May 1996 to Oct 2018 (Published) |
| Steam (UCSD) | Not stated | Not stated | "recommends ("likes")" (Published) | "purchases, plays" (Published) | Not stated |
| Taobao UserBehavior (Tianchi) | 1 | Not read (official page needs JavaScript) | none (Secondary) | pv, cart, fav, buy (Secondary) | 25 Nov to 3 Dec 2017 (Secondary) |
| Yelp Open Dataset (2022) | Not read | Not read (documentation is a PDF inside the 4.35 GB download) | stars, review | tips, check-ins (Not read) | Not read |
| Yelp2018 (LightGCN release) | 0 | Released files hold no timestamp field (Published format) | Not stated | Not stated | Not stated |

## Goodreads (UCSD Book Graph)
- Published: no definitions for date_added, date_updated, started_at, read_at. Only is_read, rating ("0 indicates not provided") and review_text_incomplete carry descriptions. "collected in late 2017"; "only scraped users' public shelves". A more detailed timestamped file is offered on request.
- Interpretation (from how the Goodreads site behaves): date_added = record created; date_updated = last change of any kind, overwritten each time; read_at = finish date, defaults to when the book is marked read, editable; started_at = user-entered start date.
- Measured (D0 poetry, `results/D0/20261222-112718/summary.md`, sections 2, 3, 10):
  - read_at present on 14.7% of records, and only when is_read is true.
  - date_updated equals read_at to the second on 40% of the records that have both.
  - In 49% of read+rated records, date_updated equals date_added.
  - 50% of shelved-only records have date_updated after date_added.

## MovieLens-25M (GroupLens)
- Official README (files.grouplens.org) could not be read: TLS certificate rejected, from the fetch tool and from curl on this laptop.
- Secondary (TensorFlow Datasets catalog, https://www.tensorflow.org/datasets/catalog/movielens):
  - "25,000,095 ratings across 62,423 movies, created by 162,541 users between January 09, 1995 and November 21, 2019"
  - "Each user has rated at least 20 movies."
  - "The ratings are in half-star increments."
  - timestamp: "the timestamp of the ratings, represented in seconds since midnight Coordinated Universal Time (UTC) of January 1, 1970"
- Not stated: whether a re-rating overwrites the earlier rating and timestamp.

## Amazon Reviews 2023 (McAuley Lab)
- Published (https://amazon-reviews-2023.github.io/):
  - timestamp: "Time of the review (unix time)"
  - rating: "Rating of the product (from 1.0 to 5.0)."
  - verified_purchase: "User purchase verification"
  - "Current interactions range from May. 1996 to Sep. 2023"
  - "Fine-grained Timestamp: Interaction timestamp at the second or finer level"
  - Links: "(user-item / bought together graphs)"
- Not stated: the unit of timestamp (seconds or milliseconds); time zone; edited or duplicate reviews.
- Interpretation: the sample record's `sort_timestamp` has 13 digits, which looks like milliseconds. That field is not in the documented field table.

## Amazon Reviews 2018 (Ni, Li & McAuley)
- Published (https://cseweb.ucsd.edu/~jmcauley/datasets/amazon_v2/):
  - "unixReviewTime - time of the review (unix time)"
  - "reviewTime - time of the review (raw)"
  - "overall - rating of the product"
  - "Current data includes reviews in the range May 1996 - Oct 2018."
  - Ratings-only files: "(item,user,rating,timestamp) tuples"
  - also_buy and also_view are product-to-product links in the metadata, not user logs.
- Not stated: the meaning of `verified`; time zone; whether duplicates were removed. The page asks users to report "Duplicate items which have same reviews".

## Steam (UCSD, Kang & McAuley; Pathak et al.)
- Published (https://cseweb.ucsd.edu/~jmcauley/datasets.html#steam_data):
  - "These datasets contain reviews from the Steam video game platform, and information about which games were bundled together."
  - Metadata listed: "reviews", "purchases, plays, recommends ("likes")", "product bundles", "pricing information".
  - Files: v1 reviews and user-items (Australian users); v2 reviews; v2 item metadata; bundles.
- Not stated: any field names, any timestamp, the time span, how users were collected.

## Taobao UserBehavior (Alibaba Tianchi, dataId 649)
- Not read: https://tianchi.aliyun.com/dataset/649 renders only with JavaScript.
- Secondary (data loaders and papers):
  - columns: user ID, item ID, category ID, behaviour type, timestamp;
  - behaviour types pv (view), cart, fav, buy;
  - 25 Nov to 3 Dec 2017;
  - no ratings or reviews.
- Not confirmed: timestamp unit and time zone; how users were sampled.

## Yelp Open Dataset (Yelp2022 in the survey)
- Published landing page (https://business.yelp.com/data/resources/open-dataset/): the download "contains 1 PDF and 5 JSON files"; "Documentation is included."
- Not read: the field documentation. The old documentation URL redirects, and the PDF sits inside the 4.35 GB archive.

## Yelp2018 (LightGCN release)
- Published (https://github.com/kuandeng/LightGCN):
  - "We provide three processed datasets: Gowalla, Yelp2018 and Amazon-book."
  - train.txt: "userID\t a list of itemID" (no timestamp field).
  - Statistics from the log: 31,668 users; 38,048 items; 1,561,406 interactions.
- Not stated: the source Yelp release, how the data was built, the k-core filter, or the rating threshold.
- The NGCF repository (https://github.com/xiangwang1223/neural_graph_collaborative_filtering) provides only Gowalla and Amazon-book.
