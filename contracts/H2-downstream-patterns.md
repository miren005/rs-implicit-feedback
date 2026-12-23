---
id: H2
title: Downstream behaviour and post-sequential patterns as a signal of implicit feedback positivity
status: approved
proposition: P2
target: both
config: configs/H2.yaml
approved_by: Miren
approved_on: 2026/12/22
---

> Source: Miren, 22 Dec 2026. Inherits data, split, metrics and seeds from **S0**. Tested through the E-arms (mainly E5 and E5a); this contract fixes what counts as support or refutation.

## Hypothesis
Recommender system performance can be improved through more accurate determination of implicit feedback positivity by analysing and modelling downstream user behaviour and post-sequential interaction patterns.

**Falsified if:** Using prior and post user behaviour to label implicit interactions has no positivite impact on recommender system performance

**Falsification test** (thresholds provisional, to be set by Miren):

| | Choice |
|---|---|
| Deciding comparison | E5 vs E5a: same sequence backbone, only the labels differ, so any gain comes from the labelling |
| Secondary (context, does not decide) | E5 vs the best of E1–E4; the backbone likely differs, so a gain may partly come from the model |
| Primary metric | NDCG@10 (S0 headline). Recall@20 and HR@10 reported, not deciding |
| Seeds | 5, reported as mean ± std |
| Significance | Paired Wilcoxon signed-rank test on per-user NDCG@10 (same test users, E5 vs E5a) |
| Falsified if | E5's mean NDCG@10 is not at least 2% (relative) above E5a's, **or** the Wilcoxon test is not significant at p < 0.05 |

Minimum gain, not p-value alone, decides: with thousands of test users almost any difference is significant.

## What it produces


## Open questions
1. **Downstream vs look-back.** Look at both prior and post interactions in analysis to label the preference of any given implicit interaction where available.
2. **Define "downstream behaviour" and "post-sequential patterns"** Prior behaviour is the presence of preference signals through explicit interactions (or a pattern of implicit interactions) prior to the current interaction, and visa versa for post-sequential patterns. What are the interactions of users post a certain action on similar content.
3. **Define "more accurate determination of positivity".** Accurate against the reference of existing approaches to assuming user preference at the point of labelling an implicit interaction. Measured by typical recommender system performance metrics such as F1, Recall, Precision @K, NDCG, Hit Rate @K. K will be determined based on data size.
4. **Comparisons that test it.** E5 vs E5a decides; E5 vs best of E1–E4 is secondary (see falsification test).
5. **Falsification criterion:** see falsification test above, with provisional thresholds (2% relative gain, p < 0.05). Miren to confirm the final values. The significance test should match S0 open question 11, so all arms use the same one.
6. **Population:** same Goodreads subset as S0 and H1 (poetry as baseline)

## Revisions
