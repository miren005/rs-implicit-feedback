---
id: E1
title: Baseline, every interaction is a plain positive
status: draft
proposition: P1
target: both
config: configs/E1.yaml
approved_by:
approved_on:
---

> Source: Master's workspace plan, 18 Dec 2026. Inherits everything in **S0**.

## Hypothesis
Control arm: how far the usual reading of implicit feedback gets. **[plan]**

## Labels
Every interaction (shelved, read, rated) is a positive. Books the user never touched are sampled as negatives. **[plan]**

## Tuning
The single hyperparameter search for E1–E4 runs on this arm. **[plan]** Search space and budget: see S0 Q10.

## Open questions
1. Does "every interaction" include reviewed-only and to-read shelving? Is a low rating (1–2) still a positive here?
2. **Negative sampling:** uniform? How many negatives per positive?

## Revisions
