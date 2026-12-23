---
id: E5
title: Training-time labelling from prior and post behaviour (Miren's method), with E5a control
status: draft
proposition: P2
target: both
config: configs/E5.yaml
approved_by:
approved_on:
---

> Source: Master's workspace plan, 18 Dec 2026, updated 22 Dec 2026 to Miren's H2 (`H2-downstream-patterns.md`). Inherits **S0**, including its label-maturity rules.

## Hypothesis
H2: context decides what an interaction means. Each interaction is labelled at training time from the user's behaviour before **and after** it, up to the training cutoff, and then used as its label or weight. Interactions younger than the minimum maturity window (S0) are not yet resolved.

**Evidence:** E5 against E5a (deciding, see H2), and against E4 as context; plus how the gain changes with the evidence window and the maturity window.

## E5a (control, only if needed)
If E5 needs a sequence model as its backbone, run that backbone with plain labels too (E5a). The reported gain then comes from the labelling, not from switching models. **[plan]**

## Outputs
Main comparison plus ablations of the evidence window and the maturity window, 5 seeds in the final runs.

## Open questions
1. **The scoring function:** how prior and post behaviour combine into a label. This is your contribution, so the specification must come from you.
2. **Used as label, or as weight?**
3. **Evidence window:** how far before and after an interaction to look, measured in interactions or in time? Which lengths to ablate?
4. **Maturity window:** E5 runs on the shared S0 sweep grid like every other arm (S0 Q12–14).
5. **Backbone:** the same as E1–E4, or a sequence model (SASRec, BERT4Rec, GRU4Rec)? That choice decides whether E5a is needed.
6. Is tuning shared with E1, or separate for a different backbone?

## Revisions
- 22 Dec 2026 (draft, before approval): renamed from "Sequential look-back scoring"; labels now use prior and post behaviour up to the training cutoff, per Miren.
