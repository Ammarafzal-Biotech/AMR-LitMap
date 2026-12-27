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

### Added (Phase A, 2026-12-27)
- `reports/PHASEA_REPORT.md`, `reports/PHASEA_mecA_reference_repair_attempt.json`
- `data/exports/phase24/AMR_Candidate_Gene_Master_PHASEA_13.csv` (13 rows; AKJ18188.1 restored)
- `data/exports/phase24/AMR_Evidence_Summary_PHASEA.csv` and `AMR_FINAL_CATEGORY_SUMMARY_PHASEA.csv` (identical, generated from the 13-row master, sum to 13)
- `data/exports/phase24/AMR_Candidate_Verification_PHASEA.csv` (13/13 verified against the proteome FASTA)
- `data/evidence/evidence_extracted_v4_normalized.csv` (bladder removed, case-folded, de-duplicated)
- `data/exports/PHASEA_empty_outputs_register.csv` (15 entries)
- `Backups/phaseA_20261227/MANIFEST.json` (SHA-256 snapshots, verified)
- `scripts/validate_repo.py`: `check_phasea()` (PA-xxx checks)

### Blocked
- mecA reference repair from NCBI: no outbound network (getaddrinfo failed). Original untouched; recorded in `reports/PHASEA_mecA_reference_repair_attempt.json`.

### Fixed
- `.gitignore`: removed BOM, removed duplicate blocks, no longer excludes
  curated CSVs/figures/GenBank/FASTA sources, added regenerable BLAST-index
  exclusions and explicit "do not ignore" policy.
- Added `.gitattributes` (line endings, binary marking).
