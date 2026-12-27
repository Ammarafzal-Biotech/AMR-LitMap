# Contributing to AMR-LitMap

Thanks for helping. This project is a scientific evidence pipeline, so the most
important contribution rule is simple: **do not turn a candidate into a
claim.**

## Ground rules

1. **Preserve source data.** Never edit or delete files under `data/raw/`,
   `data/evidence/References/`, or the GenBank/FASTA inputs. Add new files
   alongside them; if a correction is needed, add a new versioned file and a
   note explaining the change.
2. **No fabrication.** Every row in every evidence table must be traceable to a
   PMID, an accession, or a named computation. If a value is unknown, write
   `unknown` or leave it empty — never invent a number or a gene name.
3. **Annotation is not confirmation.** A BLAST or annotation match is a
   *candidate*. Only an explicit reference-database hit with stated thresholds,
   or an experimental method stated in the source, may be labelled confirmed.
4. **No self-hits as evidence.** A protein matched to itself (or to another
   contig of the same assembly) is a paralog observation, not a reference hit.
5. **One source of truth.** Update the canonical table
   (`data/evidence/evidence_extracted_v3.csv` or a new `data/canonical/`
   table), not a copy. Add a note in `CHANGELOG.md`.
6. **Keep the QA gate green** (or explicitly explain any warning you add):
   `python scripts/validate_repo.py`

## Workflow

1. Create a branch: `git switch -c docs/your-change` or `fix/your-change`.
2. Make your change. Add a row to `CHANGELOG.md` under *Unreleased*.
3. Run `python scripts/validate_repo.py` and `python -m compileall scripts app`.
4. Commit with a message of the form `area: short description` (e.g.
   `data: add evidence-grade column to master table`).
5. Open a PR describing: what changed, why, which files, and how you verified
   it. Include the exact command output for any count you mention.

## Reporting a data problem

If you find a false positive (e.g. a body-site term in a gene column), a
self-hit, or a file that is empty but presented as complete, please open an
issue with: file path, row/PMID, expected vs actual, and the evidence. Do not
silently edit the original record.

## Code style

- Python: PEP 8, type hints on public functions, no hardcoded absolute paths
  (use `pathlib` and an optional `--root` argument).
- Windows and POSIX paths must both work; the current codebase contains hardcoded
  `D:\AMR-LitMap` paths, which is a known issue tracked in `docs/AUDIT_SUMMARY.md`.
