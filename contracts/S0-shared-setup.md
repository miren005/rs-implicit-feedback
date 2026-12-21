---
id: S0
title: Shared setup for every arm (data, split, test target, metrics, seeds)
status: draft
proposition: P1, P2
target: both
config: configs/S0.yaml
approved_by:
approved_on:
---

> Source: Master's workspace plan, decisions accepted 18 Dec 2026. Text marked **[plan]** comes from that plan. Everything under *Open questions* is still undecided.

## Hypotheses this setup serves
- **H1 (P1):** preference within implicit feedback is a spread, not a yes or no. **[plan]**
- **H2 (P2, narrowed):** reading an interaction in the light of the user's earlier interactions improves recommendations. **[plan]**
- **P3 (feedback loops):** parked for IJCNN; thesis future work unless Miren decides otherwise. **[plan]**

## Design principle
Only the training label changes from E1 to E4. Backbone, split and metrics stay identical, so any difference comes from how the implicit signal is read. **[plan]**

## Dataset
- Source: Goodreads (UCSD), with shelved, read, rated and reviewed states and timestamps. **[plan]**
- Goodreads only for IJCNN; a second dataset is added for the thesis. **[plan]**
- Subset: start with one genre subset and a minimum-interactions filter so a run takes minutes, then scale up for the final runs. **[plan]**

## Split and test target
- Time-ordered hold-out per user: each user's last interactions are held out. **[plan]**
- A hit is a held-out book the user rated 4 or 5. Every arm uses this target. **[plan]**
- Labels are built by looking back only: later behaviour may build training labels, never from inside the test period. **[plan]**

## Evaluation
- Metrics: NDCG@10, NDCG@20, Recall@20, HR@10; item coverage as a side measure. **[plan]**
- Seeds: at least 3 per arm, 5 for the final table; report mean and spread. **[plan]**
- Tuning: one hyperparameter search on E1, then the same settings for E2–E4. **[plan]**

## Outputs per run
`results/<arm>/<run-id>/`: config snapshot (arm, hypothesis, dataset version, split, label mapping, every hyperparameter, seed, commit) and `metrics.json` (metrics at each K, coverage, training time, hardware, best epoch, final loss, path to the loss curve). **[plan]**

## Open questions
1. **Genre subset:** which one? The UCSD genre files are children, comics/graphic, fantasy/paranormal, history/biography, mystery/thriller/crime, poetry, romance and young adult.
2. **Minimum-interactions filter:** what threshold for users and for items (k-core)?
3. **Which timestamp orders the split?** The data has `date_added`, `date_updated`, `started_at` and `read_at`, and they can disagree.
4. **How many held out per user?** The plan's example says "last 2". Is there a validation split for early stopping and tuning, such as the next-to-last item?
5. **Held-out items that aren't rated 4–5:** remove them from training as well, or keep them in training?
6. **Users with no 4–5 rating in their hold-out:** drop them from evaluation?
7. **Ranking protocol:** rank against the full catalogue or a sampled set? Your survey argues for full ranking. Should books already in the user's training data be excluded from the ranking?
8. **Backbone model:** the plan says "a standard model from your literature" but doesn't name one. Candidates from your references: MF-BPR, GMF/NeuMF, LightGCN, CDAE.
9. **Framework:** plain PyTorch or a library such as RecBole? What compute is available (laptop CPU or a GPU)?
10. **Tuning:** search space, budget, the metric it selects on (and on which split).
11. **Statistical test** between arms, if any.

## Risks to note (flagged by Claude, for Miren to decide)
- **Test target and labels overlap:** the test target is defined by explicit ratings. Arms whose training labels use ratings (E2, possibly E3 and E4) train on the same signal the test rewards, while E1 does not. That may be exactly your argument, but a reviewer may ask about it, so it is worth stating explicitly in the paper.
- **Run time limits other choices:** keeping a run to minutes on a laptop limits the subset size and the backbone. Decide both before E1's tuning so the settings carry over to E2–E4.

## Revisions
