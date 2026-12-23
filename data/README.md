# Data

The data itself lives **outside the repo and outside OneDrive**, at the `data_root` set in [`configs/paths.yaml`](../configs/paths.yaml):

- `<data_root>/raw/`: downloads, untouched
- `<data_root>/processed/`: filtered subsets and splits, rebuilt by code

This file is the provenance record. For each dataset used by an approved contract:

| Dataset | Source URL | Version / date downloaded | Licence | Files | SHA-256 | Used by |
|---|---|---|---|---|---|---|
| Goodreads poetry (UCSD, Wan & McAuley) | https://mcauleylab.ucsd.edu/public_datasets/gdrive/goodreads/byGenre/ | Collected late 2017; downloaded 2026-12-22 | Academic use only, no redistribution | `goodreads_interactions_poetry.json.gz` (145.0 MB) | `65FB9777F5E482695F0E4B71EF9884F6A7E5AB31C224DABC7AE0C2DCD60E49DE` | D0 |
| | | | | `goodreads_reviews_poetry.json.gz` (47.1 MB) | `F0F1C8D403CB67328C801BDE6AE5C54CCCD937B80979FEFB042DEF044DF82B78` | D0 |
| | | | | `goodreads_books_poetry.json.gz` (26.7 MB) | `11A71D924F245323AF8E0C16D9CC7B6BEEFB18CF155CB58434F8DC120FEBAAAB` | D0 |
| Goodreads full interactions (UCSD) | https://mcauleylab.ucsd.edu/public_datasets/gdrive/goodreads/ | Collected late 2017; downloaded 2026-12-22 | Academic use only, no redistribution | `goodreads_interactions_dedup.json.gz` (10,960.1 MB) | `962EEB0D1564814A7760B274B0CBEDE76DBD24ABCD319F8D8EC5D3C802583ED9` | D1 |
| Goodreads genre interactions (UCSD) | https://mcauleylab.ucsd.edu/public_datasets/gdrive/goodreads/byGenre/ | Collected late 2017; downloaded 2026-12-22 | Academic use only, no redistribution | `goodreads_interactions_children.json.gz` (487.6 MB) | `D8CE59259E45262B3322BD87F5C2A13228CD8BB659332414A05660AED7CD7C71` | D1 |
| | | | | `goodreads_interactions_comics_graphic.json.gz` (369.5 MB) | `B55FBE66C2C802CEFAD5051808724D5074E342D6A4004309595A972702A62F4D` | D1 |
| | | | | `goodreads_interactions_fantasy_paranormal.json.gz` (2,671.1 MB) | `EC6A2444C13AA05B056988AC2671C5D643883C9ACA0D8F9E46E413FC5773FA4B` | D1 |
| | | | | `goodreads_interactions_history_biography.json.gz` (1,592.9 MB) | `C08C7EBE477807556D4F92B75BA146916F2AE49E3ED269E3966FD9CA4CE517CA` | D1 |
| | | | | `goodreads_interactions_mystery_thriller_crime.json.gz` (1,272.8 MB) | `9C3C179CE5E5612CF72DC7AA2E570B49AB655B42A44CB8E9DDD5697393C43C4F` | D1 |
| | | | | `goodreads_interactions_romance.json.gz` (2,186.7 MB) | `3DDE6E1DAE8EBB7384F849E4378F5F294CBD6385ABEAC238AEA2CE7E66E0FAF0` | D1 |
| | | | | `goodreads_interactions_young_adult.json.gz` (1,755.3 MB) | `6D03182383F10E1EEC36AC0A972533806518E2A082089867E3DEB941ED77D6C4` | D1 |
| | | | | `goodreads_interactions_poetry.json.gz` (see above) | | D0, D1 |
