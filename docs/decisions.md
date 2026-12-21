# Decision log

Every choice Claude asked Miren to make, with the answer. Newest first.

| Date | Decision | Chosen | Why / notes |
|---|---|---|---|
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
| 2026-12-21 | Compiling the papers | Overleaf compiles; no local LaTeX install for now | Miren pastes compile errors when needed. Revisit mid-Jan (options: GitHub Actions build, or MiKTeX via winget) when tables and the 6-page limit matter |
