# Backbones, negative sampling and loss in the survey's references

For E1 Q2 (negative sampling) and S0 Q8 (backbone). Covers **only** the references of *From Clicks to True Preference* rev3 (numbers as in that paper). No other papers are added here. This is a record of what the papers state; the choice is Miren's.

Compiled 2026-12-23 by Claude.

## How to read this

- **Source labels.** **V** = read verbatim. **S** = taken from a machine summary of a part of the page that was not read verbatim; treat it as less reliable. **A** = abstract only. **—** = not read.
- **Versions.** ACM returned 403 for every ACM DOI, so most papers were read from their arXiv versions. The citation stays the published paper; the arXiv text may differ from it in details.
- **"not stated"** means the text that was read does not give it. It does not mean the paper lacks it.

## Summary table

| Ref | Paper | Read | Backbone (own method → base models) | Negative sampling (method, ratio) | Loss | Datasets (Goodreads?) | Evaluation | Framework |
|---|---|---|---|---|---|---|---|---|
| [1] | MixGCF, KDD'21 | V, author-hosted PDF | MixGCF sampler on **LightGCN, NGCF, PinSage** | Synthesised hard negatives from M candidates, M ∈ {8,16,32,64}; baselines RNS (uniform), DNS, IRGAN, AdvIR, MCNS. BPR with one negative per positive (§1) | **BPR** (§2.1, Eq. 4) | Alibaba, Yelp2018, Amazon (no) | Recall@20, NDCG@20, **all-ranking** | PyTorch |
| [5] | Pan et al., CIKM'23 | V (§1–3.1), S (rest); arXiv 2308.13249v2 | Own multi-task sequential model (self-attention); A/B control only | **Uniform** from unobserved items; ratio not stated | Per-task logloss, λ-weighted sum (§2.4.1); "can be replaced by … BPR" | Kuaishou production (no) | Online A/B only; no offline metrics | not stated |
| [6] | ADT (Wang et al.), WSDM'21 | V; arXiv 2006.04153v2 | T-CE / R-CE on **GMF, NeuMF, CDAE** | Sampled unobserved interactions (Alg. 1); ratio not stated | **BCE**, truncated or reweighted (§3.3) | Adressa, Amazon-book, Yelp (no) | Recall@K, NDCG@K (K 50/100; 3/20 Adressa), **full ranking** | not stated |
| [8] | Gong & Zhu, SIGIR'22 | V (§1–4.1.3), S (rest); arXiv 2205.06058v1 | Own model on CAR (session attention); baselines GRU4Rec, SASRec, SRGNN, STAMP and others | **Impression-based**: unclicked shown articles; \|Ne\| = 20 (S); random sampling as an ablation | Cross-entropy + λ-weighted negative term (§3.5) | Adressa, Globo, MIND (no) | HR@k, NDCG@k, K = 20 (S); time-based split | not stated |
| [12] | Wang, Xia, Yang, Entropy 2025 | V; publisher (MDPI) | Debiasing on **MF**; baselines WMF, BPR, Rel-MF, IPS, DR | Baselines: **random** missing pairs as negatives; ratio not stated. Own: SVDD exposure sampling, ratio 1.0 (tuned 0.6–1.4) | Robust IPS/DR objective (§4.4.2) | Coat, Yahoo! R3, KuaiRec (no) | MSE, AUC, NDCG@5/10 | PyTorch 2.6 |
| [13] | Yang et al., WSDM'24 | V (part), S; arXiv 2312.07036v1 | DRO on **SASRec, GRU4Rec** | No sampling: **all non-positive items** (\|I\|−1) | **BCE** (Eq. 1) + DRO term | ZhihuRec, Tenrec (S) (no) | Recall, NDCG @5/10/20 (S) | not stated |
| [17] | Xuan et al., CIKM'25 | V (first ~40%), S; arXiv 2304.07487v3 | Group-specific ratios on **MF, LightGCN** | Compares 8 samplers (RNS uniform, PNS popularity, DNS, DENS, AHNS, DNS(M,N), AdaSIR, MixGCF). "typically select **one negative** item per positive" (V); K ∈ {1,4,8,16} (S) | **BPR** (V, §2) | Amazon Beauty, ML-1M, Book Crossing, Yelp 2022 (no) | NDCG@20, Recall@20, **full ranking**; 70/10/20 split | PyTorch |
| [19] | DUMN, RecSys'21 | V (§1–3.6), S; arXiv 2107.05474v1 | Own DUMN; baselines DIN, DIEN, DeepFM, Wide&Deep and others | One item drawn per feedback sequence for contrast pairs (S); ratio not stated | Logistic (BCE) + triplet (§3.6) | Alibaba/Taobao + industrial (S) (no) | AUC; temporal split (S) | TensorFlow (S) |
| [22] | ICLRec, WWW'22 | V (part), S; arXiv 2202.02519v1 | Own model on a Transformer encoder; baselines BPR-MF, GRU4Rec, Caser, **SASRec**, BERT4Rec and others | **One random negative per time step** (§3.2, V) | BCE (Eq. 3) + contrastive (S) | Amazon Sports/Beauty/Toys, Yelp (S) (no) | HR, NDCG @5/20, **full ranking** (S) | PyTorch (S) |
| [25] | KGIN, WWW'21 | V (part), S; arXiv 2102.07057v1 | Own KG-based GNN; baselines MF, CKE, KGAT and others | **Random** non-adopted item (S); ratio not stated | **BPR** (Eq. 15, V) | Amazon-Book, Last-FM, Alibaba-iFashion (S) (no) | Recall@20, NDCG@20, full ranking (S) | PyTorch (S) |
| [26] | AgentCF, WWW'24 | V (part), S; arXiv 2310.09233v1 | LLM agents, no gradient training; baselines **BPR**, **SASRec**, Pop, BM25, LLMRank | **Popular** item as the negative; one per positive (S) | none for own method; BPR for the baseline | Amazon CDs, Office (100-user subsets) (no) | NDCG@1/5/10, **sampled** (1 positive + 9 negatives); leave-one-out | RecBole (baselines) |
| [10] | Xu et al. (DUIP), SPIE'25 | V; arXiv 2501.10871v1 | LSTM + LLM; session baselines (NARM, STAMP and others) | not stated | not stated | ML-1M, Amazon Games, Amazon Bundle (no) | HR@1/5, NDCG@1/5; chronological 80/10/10 | not stated |
| [20] | Krauth et al., TORS'25 | V (part), S; arXiv 2207.01616v2 | Simulation: **MF (ALS)** | None for training | Weighted least squares / log-likelihood | RecLab simulations, ML-100k (no) | RMSE, NDCG | not stated |
| [15] | Abdollahpouri et al., UMAP'21 | V (part), S; arXiv 2103.06364v1 | Re-ranking on **RankALS** | not reported | not stated | Last.fm, ML-1M (no) | Precision, popularity measures; top 10 of 100 | not stated |
| [4] | Kalimeris et al., KDD'21 | A | Theory and simulation on **MF**; one live video system | not stated | not stated | not stated | not stated | not stated |
| [16] | Gong et al., IEEE CAI'26 | V (part), S; arXiv 2601.05590v1 | Unbiased learning-to-rank (web search), not user–item | none | Pairwise/listwise ULTR loss + MI penalty (S) | Yahoo! LETOR, MSLR-WEB30K (no) | NDCG@3/5/10, ERR | not stated |
| [18] | Yadav et al., SIGIR'21 | V (part), S; arXiv 1911.08054v2 | Learning-to-rank (linear, MLP), not user–item | none | IPS-weighted policy gradient (S) | MSLR, German Credit (no) | DCG, disparity | not stated |
| [2] | Oladejo, IEEE Access'26 | A | Uplift learners (S-/T-/X-learner, causal forest), not a recommender backbone | not applicable | many-objective optimisation | Hillstrom (no) | Wilcoxon and Friedman tests | not stated |
| [3] | Li et al., CHI'25 | V; arXiv 2502.09869v1 | User study (34 interviews); no model | — | — | — | — | — |

### Not read (publisher blocked, no open copy found)
| Ref | Paper | Why it matters here | What is needed |
|---|---|---|---|
| **[24]** | Chen et al., *Revisiting negative sampling vs. non-sampling in implicit recommendation*, TOIS 2023 | The most direct reference for E1 Q2: by its title, it compares negative sampling with using all unobserved items as negatives | PDF through your university library or Zotero |
| [23] | Lin et al., ReCRec, TOIS 2024 | Debiasing implicit feedback | PDF |
| [11] | Kuo & Li, Applied Soft Computing 2023 | Collaborative filtering with ratings and reviews | PDF |

Surveys and guidelines with no experiments of their own were not checked: [7] Chen et al. (bias survey), [9] PRISMA, [14] Carnovalini et al., [21] Jannach & Zanker.

## Counts across the 19 papers read (fully, partly or abstract)

- **Goodreads:** used by none.
- **Base models trained by the recommender papers:**
  - MF or its variants ([4], [6], [12], [17], [20], plus BPR-MF as a baseline in [22] and [26]);
  - LightGCN ([1], [17]);
  - SASRec ([13]; a baseline in [8], [22], [26]);
  - GRU4Rec ([13]; a baseline in [8], [22]);
  - NGCF and PinSage ([1]);
  - GMF, NeuMF and CDAE ([6]).
- **Negative sampling:**
  - uniform or random in [1] (as RNS, and per its §2.1 "most recommendation methods"), [5], [6], [12], [22] and [25];
  - hard or synthesised in [1], and compared in [17];
  - impression-based in [8];
  - popularity-based in [26];
  - all non-positives in [13].
  - **Ratio** where stated: one negative per positive in [1], [17], [22] and [26]; 20 in [8] (S); a sweep of 1, 4, 8 and 16 in [17] (S).
- **Loss:**
  - BPR in [1], [17] and [25] (and the baseline in [26]);
  - binary or cross-entropy in [5], [6], [8], [13], [19] and [22].
- **Evaluation:**
  - full ranking in [1], [6], [17], [22] (S) and [25] (S);
  - sampled ranking (1 positive + 9 negatives) in [26].
- **Framework:**
  - PyTorch in [1], [12], [17], [22] (S) and [25] (S);
  - TensorFlow in [19] (S);
  - RecBole in [26].
