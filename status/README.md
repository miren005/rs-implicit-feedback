# status/

`masters-status.json` is a read-only summary of this repo for the life dashboard. The dashboard reads it; nothing here writes to the dashboard.

Regenerate with `python scripts/update_status.py`. Every value is computed from the repo. `null` means "not computable yet", never a guess.

| Field | Meaning | Source |
|---|---|---|
| `updated` | When the file was written (UTC) | clock |
| `commit` | Git commit the numbers were computed from | `git rev-parse HEAD` |
| `contracts` | Count of contracts by status (draft / approved / running / done) | front matter in `contracts/` |
| `arms_done`, `arms_total` | E-contracts marked done, and all E-contracts | `contracts/` |
| `runs_done` | Finished runs: folders in `results/` holding a `metrics.json` | `results/` |
| `runs_total` | Planned runs. `null` until approved contracts fix seeds per arm | approved contracts |
| `refs` | Entries in the bibliography | `references/library.bib` |
| `paper_pages`, `thesis_pages` | PDF page counts. `null` while papers compile on Overleaf only | compiled PDFs |
