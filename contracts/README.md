# Contracts

A contract is the agreed specification of one experiment. Nothing runs without one.

## Lifecycle

| Status | Who sets it | Meaning |
|---|---|---|
| `draft` | Miren or Claude | Being written; open questions listed at the bottom |
| `approved` | **Miren only** | Spec is final; `configs/<id>.yaml` must match it |
| `running` | Claude | Runs in progress under `results/<id>/` |
| `done` | Claude | All runs complete; results exported |

- `scripts/run.py` refuses any contract that is not `approved`.
- Changes after approval go in a dated **Revisions** section at the bottom. Nothing is edited silently, and git history is the audit trail.
- Every results folder records the contract ID, the git commit, a hash of the config and the seed, so any number in the paper traces back to a contract.

## Naming

IDs follow Miren's plan, and an ID is never reused:
- `D0`, `D1`, …: data profiling, descriptive only, run before the setup is fixed.
- `S0`: setup shared by every arm (data, split, test target, metrics, seeds). Every arm inherits it.
- `H1`, `H2`, …: hypothesis analyses that are not training runs.
- `E1`–`E5`, `E5a`, …: experiment arms.

The file name is `<ID>-short-name.md`.

## Starting a new contract

Copy `_template.md`, fill in what you know, and leave the rest blank. Blanks become questions. Claude does not fill them in.
