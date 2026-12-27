# Changelog

All notable changes to AMR-LitMap are recorded here. Format: Keep a Changelog.
Versioning: Semantic Versioning.

## [Unreleased]

### Added
- `reports/PROJECT_AUDIT_REPORT.md` — full read-only project audit (inventory,
  evidence cascade, 24 findings, preservation status, six-phase plan).
- `.github/workflows/ci.yml` — CI runs the dependency-free QA gate and a
  syntax check on all Python sources.
- `scripts/bootstrap.py` — idempotent environment/input/tool verification.
- `scripts/run_all.py` — staged, resumable pipeline orchestrator.
- `scripts/validate_repo.py` — dependency-free QA/integrity gate (stdlib only).
- `scripts/fetch_reference_data.py` — re-downloads NCBI accessions
  (CP011526.1, CP011527.1, NG_047938.1) to make the genomic inputs reproducible.
- `docs/DATA_DICTIONARY.md`, `docs/METHODOLOGY.md`,
  `docs/EVIDENCE_GRADING.md`, `docs/REPRODUCIBILITY.md`,
  `docs/GITHUB_WORKFLOW.md`, `docs/AUDIT_SUMMARY.md`.
- `requirements-lock.txt`, `.gitattributes`, corrected `.gitignore`.

### Known defects documented (not silently fixed)
- 10 zero-byte files under `data/exports/phase24/` (all nucleotide CDS outputs
  and all four independent mecA verification formats).
- `phase19C_validated_edges.csv` contains a header and no rows.
- 13 candidate proteins vs 12 rows in `AMR_Candidate_Gene_Master_FIXED.csv`
  (`AKJ18188.1` dropped).
- `AMR_Evidence_Summary.csv` vs `AMR_FINAL_CATEGORY_SUMMARY.csv` disagree
  (efflux candidate 1 vs 2; two category labels).
- `bladder` remains a gene value in the raw evidence table; the filter exists
  only in `app/dashboard_core.py`.
- `biofilm formation` is coded as a resistance mechanism in 5 records.
- Case variants (`methicillin`/`Methicillin`) are un-normalised in source data.
- `phase23_genomic_locations.csv` has empty `Strand` on every row.
- 182/182 rows in `mecA_CORRECTED_182_RECORD_AUDIT.csv` are
  `LOW_COVERAGE_UNCONFIRMED`, all against the project's own assembly.
- `AMR_BLASTP_Best_Hits.csv` reports self-hits (100% identity, e-value 0) as best hits.
- Two application entry points exist: root `app.py` and `app/app.py`.
- Root `43237902_*abstract.txt` contain text from an unrelated paper; the PDF is correct.
- `boltzmann_test.py` contains a placeholder API-key literal (replace with an
  environment variable before public push).

### Fixed
- `.gitignore`: removed BOM, removed duplicate blocks, no longer excludes
  curated CSVs/figures/GenBank/FASTA sources, added regenerable BLAST-index
  exclusions and explicit "do not ignore" policy.
- Added `.gitattributes` (line endings, binary marking).
