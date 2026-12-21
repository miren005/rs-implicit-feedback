---
id: E3
title: Assumed ordinal mapping (developer-set levels)
status: draft
proposition: P1
target: both
config: configs/E3.yaml
approved_by:
approved_on:
---

> Source: Master's workspace plan, 18 Dec 2026. Inherits **S0**, using E1's tuned hyperparameters.

## Hypothesis
The usual research approach: a spread, but one the developer assumes. **[plan]** Serves H1.

## Labels
Ordered levels from fixed rules Miren sets, e.g. to-read < read < read and rated. **[plan]**

## Open questions
1. **The levels:** the exact list, their order and the value of each level. This is yours to set; it is the "assumption" the paper critiques.
2. **How levels enter training:** as per-interaction loss weights (confidence, as in Hu et al. 2008), graded targets (pointwise regression), or ordered pairs (pairwise, e.g. a higher level ranks above a lower one)? Each needs a different loss.
3. Do ratings play a part in the levels (e.g. rated 1–2 below read-unrated)?

## Revisions
