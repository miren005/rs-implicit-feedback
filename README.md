# rs-implicit-feedback

Experiments, results, references and meeting notes for Miren Bitcham's MEng (Industrial), Stellenbosch University: *Exploring Recommender Systems Through Unbiased Classification of Implicit User Feedback*.

| Folder | What's in it |
|---|---|
| `contracts/` | Experiment contracts. Nothing runs without an approved one. Start with `contracts/README.md` |
| `configs/` | One YAML per contract with every tunable parameter |
| `src/rsif/` | Library code (data, models, training, evaluation) |
| `scripts/` | Entry points (`prepare_data`, `run`, `export`) |
| `results/` | Per-run outputs, traceable to contract, commit and config |
| `references/` | Bibliography, reading notes, PDFs (not in git) |
| `meetings/` | Supervisor meeting notes |
| `docs/` | `models.md` (how each model works), `decisions.md` (decision log) |
| `data/` | Dataset provenance; the data itself is not in git |
| `tests/` | Checks on metrics and splits |

Papers live in separate Overleaf-synced repos beside this one (`../ijcnn2027`, `../thesis`).

Environment setup will be added once the first contract fixes the framework and dependencies.
