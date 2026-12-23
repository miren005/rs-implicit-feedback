# Decision log

Every choice Claude asked Miren to make, with the answer. Newest first.

| Date | Decision | Chosen | Why / notes |
|---|---|---|---|
| 2026-12-23 | Python environment | Project venv at `C:\Users\miren\.venvs\rsif` (outside OneDrive), numpy 1.26.4 / pandas 2.2.3 as in D0–D3 | Keeps the global Python untouched (it holds other projects' packages) |
| 2026-12-23 | Compute environment | WSL2 (Ubuntu) for TensorFlow with the RTX 2060 | TensorFlow has no GPU support on native Windows after 2.10. Needs virtualisation enabled in the BIOS first |
| 2026-12-23 | Dev values | Allowed for pipeline testing until the analyses set the real values; recorded in every run, never reported | Dev runs go to `results/<arm>/*-dev/`, which git ignores |
| 2026-12-23 | Framework (S0 Q9) | TensorFlow, optimised for it | Was "TensorFlow preferred, RecBole/PyTorch as fallback" |
| 2026-12-23 | Users with no 4–5 rating in the hold-out (S0 Q6) | Keep them; each arm decides keep or drop in its own config | Replaces "should be removed" |
| 2026-12-23 | S0 approval route | Option 2: approve the structure now; data-dependent values deferred to named analyses (D3, D4) and held as null config parameters | S0 approved by Miren 23 Dec |
| 2026-12-23 | Datasets | Goodreads only for now | Of the survey's shortlist, only Taobao UserBehavior also has timestamped implicit events, and it has no explicit feedback (`docs/dataset-timestamps.md`) |
| 2026-12-23 | Keep only users with at least one rating or review (DD-03) | 818,828 of 876,145 users kept | Evidence and replication in `docs/data-decisions.md` |
| 2026-12-23 | Drop invalid records (DD-01) | Drop the 1,392,541 records that fail any D1 valid-record check | Full entry with data point and replication in `docs/data-decisions.md`. Data-cleaning decisions are logged there from now on |
| 2026-12-21 | First plan | The Master's workspace plan of 18 Dec (E1–E5, E5a, H1, H2) is the first draft of the contracts | Miren will revise and review before tuning |
| 2026-12-21 | Thesis hand-in date | Mon 1 March 2027 | Confirmed by Miren. Older documents say 1 Nov / Oct 2026 |
| 2026-12-21 | Dashboard integration | Dashboard **reads** from this repo; the repo never writes to the dashboard | One source of truth; the dashboard is a consumer only |
| 2026-12-21 | Supervisor meeting notes | `meetings/` folder in this repo | One-stop shop |
| 2026-12-21 | Reference manager | Zotero + Better BibTeX, auto-exporting to `references/library.bib` | Stable citation keys; one bibliography for all papers |
| 2026-12-21 | Repo location | Stays in OneDrive for now | Known risk: OneDrive syncing `.git` can lock files or create conflict copies. Revisit if that happens |
| 2026-12-21 | Repo visibility | Private (GitHub `miren005/rs-implicit-feedback`) | PDFs stay out of git regardless |
| 2026-12-21 | Papers vs code | Overleaf paper repos sit **beside** this repo (not submodules) | Plain git, no submodule friction; generated files carry a code-commit stamp |
| 2026-12-21 | Writing workflow | LaTeX in VS Code, synced to Overleaf via Git (Student plan) | Avoids the Overleaf web editor; supervisors still comment on Overleaf |
| 2026-12-21 | Repo layout | Approved as proposed | |
| 2026-12-21 | Overleaf link | Direct Overleaf Git clone (`git.overleaf.com`), not GitHub sync | Push goes straight to Overleaf; no manual sync clicks |
| 2026-12-21 | Branches | Code repo: work pushed to `dev`, Miren merges to `main`. Paper repos: `main` only (Overleaf supports one branch) | Dashboard reads `dev` |
| 2026-12-22 | When labels are resolved | At training time, from behaviour before and after the interaction up to the training cutoff; never from the test period | Miren's proposition: don't assume immediate retraining. Not leakage, since only pre-cutoff data is used |
| 2026-12-22 | Label maturity | Minimum maturity window u, in **days**, defined once in S0. Run as a **separate sweep**: every arm at the same grid of u values, so arms can be compared per u | Miren wants to see e.g. arms that win at u=10 but lose at u=5. Grid values open (S0 Q12) |
| 2026-12-22 | Immature interactions | Not dropped. Two treatments to test: default label, down-weight | Choosing one on a reason vs reporting both still open (S0 Q13) |
| 2026-12-22 | Train/test split | One global cutoff date (was per-user hold-out in the 18 Dec plan) | Easier for now; single reference for the maturity window; avoids calendar-time leakage across users. Can be revisited |
| 2026-12-22 | Rating dates | A rating is a training label only if `date_updated` (or `read_at`) is before the cutoff | Goodreads is a snapshot; ratings carry no date of their own |
| 2026-12-22 | Reading list | `references/to-read.md`; entries move to Zotero + `notes/` once read | |
| 2026-12-22 | E5 name | "Training-time labelling from prior and post behaviour" (was "Sequential look-back scoring"); file renamed | Matches H2 |
| 2026-12-21 | Data and checkpoint location | Outside the repo and OneDrive; paths set in `configs/paths.yaml` (`data_root`, `artefacts_root`) | Avoids syncing GBs through OneDrive. C: had 24 GB free on 21 Dec |
| 2026-12-21 | Compiling the papers | Overleaf compiles; no local LaTeX install for now | Miren pastes compile errors when needed. Revisit mid-Jan (options: GitHub Actions build, or MiKTeX via winget) when tables and the 6-page limit matter |
