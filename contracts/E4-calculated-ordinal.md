---
id: E4
title: Calculated ordinal mapping (levels fitted from training data)
status: draft
proposition: P1
target: both
config: configs/E4.yaml
approved_by:
approved_on:
---

> Source: Master's workspace plan, 18 Dec 2026. Inherits **S0**, using E1's tuned hyperparameters.

## Hypothesis
Whether a measured spread beats an assumed one. **[plan]** Serves H1.

## Labels
The same levels as E3, but with weights fitted from the training data, e.g. how often each implicit state goes with a high rating. **[plan]**

## Outputs
In addition to the S0 outputs: E4's fitted levels compared with E3's assumed ones. **[plan]** This comparison is a result in itself.

## Open questions
1. **Fitting rule:** P(rating ≥ 4 | state), mean rating per state, or something else? Per user, or global?
2. **States without ratings** (e.g. to-read): their weight can't be measured from their own ratings. How is it estimated? This is the crux of E4.
3. Is fitting restricted to the training period only? (This follows from the S0 rule that labels are resolved at training time and never use the test period.)
4. Same loss mechanism as E3 (E3 Q2)?

## Revisions
