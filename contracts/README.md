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

`EXP-001-short-name.md`, numbered in order of creation. IDs are never reused.

## Starting a new contract

Copy `_template.md`, fill in what you know, and leave the rest blank. Blanks become questions. Claude does not fill them in.
