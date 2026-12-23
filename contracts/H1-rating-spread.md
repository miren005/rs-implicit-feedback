---
id: H1
title: How explicit ratings spread across each implicit state (descriptive analysis)
status: approved
proposition: P1
target: both
config: configs/H1.yaml
approved_by: Miren
approved_on: 2026/12/22
---

> Source: Master's workspace plan, 18 Dec 2026. Inherits data and filters from **S0**.

## Hypothesis
A measurable distribution exists along a spectrum from negative to positive user sentiment within implicit feedback in recommender systems.

**Falsified if:** User sentiment can be classified into a discrete set of categories through assumptions and and through a blanket approach.

**Falsification tests** (thresholds provisional, to be set by Miren):

| Test | Question | Statistic | Falsified if |
|---|---|---|---|
| A. Spread within positives | Do implicitly "positive" interactions carry a range of sentiment, or only high ratings? | Share of rated interactions at 1–3★ (also report rating entropy) | > 90% of rated interactions are 4–5★ |
| B. Difference between states | Do the implicit states carry different strengths of preference? | Chi-square test with Cramér's V (also report Kruskal–Wallis and pairwise Mann–Whitney) | Cramér's V < 0.1 |

Effect size, not p-value, decides: with millions of rows almost any difference is significant.

## What it produces
A measurable and finite relationship between user implicit actions and preferences that is non-binary without developer assumptions.

## Open questions
1. **Define the implicit states.** 
   format: implicit vs explicit
   - reading status vs ratings
   - reading status vs reviews
   - shelves vs ratings
   - shelves vs reviews
2. **Population:** training data only, start with poetry genre as a baseline/control
3. **Figure form:** Table, raw values and per-user normalised. 
4. **Falsification criterion:** tests A and B above, with provisional thresholds (90%, V = 0.1). Miren to confirm the final values.

## Revisions
