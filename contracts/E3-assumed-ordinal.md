---
id: E3
title: Assumed ordinal mapping (developer-set levels)
status: approved
proposition: P1
target: both
config: configs/E3.yaml
approved_by: Miren
approved_on: 2026/12/23
---

> Source: Master's workspace plan, 18 Dec 2026. Inherits **S0**, using E1's tuned hyperparameters.

## Hypothesis
The usual research approach: a spread, but one the developer assumes. **[plan]** Serves H1.

## Labels
Ordered levels from fixed rules Miren sets, e.g. to-read < read < read and rated. **[plan]**

## Open questions
1. **The levels:** the exact list, their order and the value of each level. This is yours to set; it is the "assumption" the paper critiques. Miren: Please have a look at the papers ive referenced and see how they've done if it all this dataset and get back to me. Miren: I'd like to create values based on the following findings from the data: The lowest level is just shelved, the second level is read, but read within a certain time period of shelving, the third is read with a longer time period of shelving, the fourth is read before shelving. Increasing levels indicates higher preference. I havent decided the values yet. But those would be the 4 ordinal categories for now. 
2. **How levels enter training:** graded targets (pointwise regression), or ordered pairs (pairwise, e.g. a higher level ranks above a lower one)? Each needs a different loss. Miren: Don't reference random papers without my consent. Used some of the training techniques shown in my referenced papers. If you cant find them, ask me and i will find the exact one. 
3. Do ratings play a part in the levels (e.g. rated 1–2 below read-unrated)? No ratings are explicit signals, these will be used later on in another hypotheses test.

## Revisions
