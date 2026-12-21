---
id: E2
title: Binary labels from explicit ratings
status: draft
proposition: P1
target: both
config: configs/E2.yaml
approved_by:
approved_on:
---

> Source: Master's workspace plan, 18 Dec 2026. Inherits **S0**, using E1's tuned hyperparameters.

## Hypothesis
Whether a clean yes or no beats treating everything as a yes. **[plan]** Serves H1.

## Labels
Positive only where the user rated the book highly; all other interactions are negatives. **[plan]**

## Open questions
1. What counts as "highly": 4–5 (the same as the test target), or 5 only?
2. Unrated interactions (to-read, read-but-unrated): negatives, or left out?
3. Are untouched books also sampled as negatives, as in E1?
4. See S0's risk note: this arm's label is the test target's signal.

## Revisions
