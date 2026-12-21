# rs-implicit-feedback: working rules

Miren's MEng (Stellenbosch) on unbiased classification of implicit feedback. This repo is the one-stop shop: experiments, results, references and meetings.

## How we work
- **Contracts first.** Build or run nothing without an approved contract in `contracts/`. Only Miren sets `status: approved`. Ask about blanks rather than filling them in.
- **Miren's ideas lead.** Don't add models, baselines, metrics or directions Miren hasn't asked for. Flag risks and relevant literature, then let Miren decide.
- **Full transparency.** Every tunable parameter lives in `configs/`. Every model is explained in `docs/models.md`. Every decision goes in `docs/decisions.md`.
- **Results, not interpretation.** Produce tables, figures and logs. Analysis and discussion are Miren's.
- Commit only when Miren asks.

## Layout
- `contracts/`: experiment specs (source of truth)
- `configs/`: one YAML per contract
- `src/rsif/`: code
- `scripts/`: entry points
- `results/`: per-run outputs (metrics committed, artefacts not)
- `references/`: `library.bib` (Zotero), notes, PDFs (not in git)
- `meetings/`: supervisor notes
- `docs/`: models, decisions
- Paper repos (Overleaf) sit beside this repo: `../ijcnn2027`, `../thesis`

## Dashboard
The life dashboard (OneDrive › Claude Tasks) reads this repo. Never write to the Claude Tasks folder from here.

## Deadlines
- IJCNN 2027: deadline Sun 31 Jan 2027 (time zone unconfirmed). Plan: results frozen Sun 24 Jan, submit Sat 30 Jan. 6 pages, IEEE two-column.
- Thesis hand-in: Mon 1 March 2027 (confirmed by Miren).
