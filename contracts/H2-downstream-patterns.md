---
id: H2
title: Downstream behaviour and post-sequential patterns as a signal of implicit feedback positivity
status: draft
proposition: P2
target: both
config: configs/H2.yaml
approved_by:
approved_on:
---

> Source: Miren, 22 Dec 2026. Inherits data, split, metrics and seeds from **S0**. Tested through the E-arms (mainly E5 and E5a); this contract fixes what counts as support or refutation.

## Hypothesis
Recommender system performance can be improved through more accurate determination of implicit feedback positivity by analysing and modelling downstream user behaviour and post-sequential interaction patterns.

**Falsified if:**

## What it produces


## Open questions
1. **Downstream vs look-back.** This wording reads an interaction through what the user does *after* it. The 18 Dec plan (S0, E5) reads it through the user's *earlier* interactions, and S0 says labels use look-back only so nothing from the test period leaks into training. Which does H2 mean, or both? If downstream: is it limited to later behaviour inside the training period?
2. **Define "downstream behaviour" and "post-sequential patterns"** on Goodreads, e.g. finishing vs abandoning, time to finish, reviewing, rating, what the user shelves or reads next. Which signals, measured over what window?
3. **Define "more accurate determination of positivity".** Accurate against what reference: explicit ratings where they exist (as in H1), or only through the downstream recommendation metrics?
4. **Comparisons that test it.** E5 vs E5a (same backbone, plain labels) isolates the labelling; E5 vs E1–E4 compares against the other labelling schemes. Which comparison decides H2?
5. **Falsification criterion:** which metric (e.g. NDCG@10 from S0), what minimum gain, and across how many seeds / which significance test?
6. **Population:** same Goodreads subset as S0 and H1 (poetry as baseline)?

## Revisions
