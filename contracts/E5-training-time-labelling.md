---
id: E5
title: Sequential look-back scoring (Miren's method), with E5a control
status: draft
proposition: P2
target: both
config: configs/E5.yaml
approved_by:
approved_on:
---

> Source: Master's workspace plan, 18 Dec 2026. Inherits **S0**.

## Hypothesis
H2: context decides what an interaction means. Each interaction is scored from the user's earlier interactions and how those turned out, then used as its label or weight. **[plan]**

**Evidence:** E5 against E4 and E5a, plus how the gain changes with the length of the look-back window. **[plan]**

## E5a (control, only if needed)
If E5 needs a sequence model as its backbone, run that backbone with plain labels too (E5a). The reported gain then comes from look-back scoring, not from switching models. **[plan]**

## Outputs
Main comparison plus a look-back window-length ablation, 5 seeds in the final runs. **[plan]**

## Open questions
1. **The scoring function:** how earlier interactions and "how those turned out" combine into a score. This is your contribution, so the specification must come from you.
2. **Used as label, or as weight?**
3. **Window:** the lengths to ablate, measured in interactions or in time?
4. **Backbone:** the same as E1–E4, or a sequence model (SASRec, BERT4Rec, GRU4Rec)? That choice decides whether E5a is needed.
5. Is tuning shared with E1, or separate for a different backbone?

## Revisions
