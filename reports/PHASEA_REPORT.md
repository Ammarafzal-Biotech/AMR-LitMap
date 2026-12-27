# Phase A — Data Consistency Repair (partial)

Date: 2026-12-27
Scope: Phase A only. No push, no remote, no publish. Original research files were not modified.

## Outcome

4 of 5 requested items completed. 1 blocked by the environment: this host has no
outbound network (DNS resolution failed), so the mecA reference could not be
re-fetched from NCBI. Nothing was fabricated to work around it.

## Backup (before any change)

`Backups/phaseA_20261227/` (and an identical `backups/phaseA_20261227/`) contains
snapshots of every file touched or referenced, with `MANIFEST.json` recording
size and SHA-256. All copies were re-hashed and verified byte-identical.

Files backed up: evidence_extracted_v3.csv, reviewed_species_gene_evidence.csv,
mecA_resistance_reference.fasta, AMR_FINAL_INTEGRATED_MASTER.csv,
AMR_Candidate_Gene_Master_FIXED.csv, AMR_Evidence_Summary.csv,
AMR_FINAL_CATEGORY_SUMMARY.csv, mecA_CORRECTED_182_RECORD_AUDIT.csv.

## Completed

1. AKJ18188.1 recovered
   `data/exports/phase24/AMR_Candidate_Gene_Master_PHASEA_13.csv` — 13 rows,
   includes AKJ18188.1 with a `PhaseA_Note` recording that it was missing from
   the 12-row FIXED master. Gene symbol left empty on purpose (not invented).

2. Reconciled summaries
   `AMR_Evidence_Summary_PHASEA.csv` and `AMR_FINAL_CATEGORY_SUMMARY_PHASEA.csv`
   are generated from the same 13-row master, are identical, and sum to 13.
   This removes the previous 12-vs-13 drift by construction.

3. All 13 candidates verified
   `AMR_Candidate_Verification_PHASEA.csv` — 13/13 present in
   AMR_Candidate_Proteins.fasta and in the 2,734-protein proteome; lengths match
   the master; 0 internal stops; coordinates valid (0 < start < end <= 2,755,072).
   12/13 BLASTP best hits are self-hits. One documented inconsistency: for
   AKJ18246.1 the master's BestHit is a self-hit while
   AMR_BLASTP_Best_Hits.csv reports AKJ17109.1 (60.591% identity, 98% coverage).
   Recorded as PA-010, not silently overwritten.

4. Data-layer normalization
   `data/evidence/evidence_extracted_v4_normalized.csv` — 113 rows, `bladder`
   removed, case-folded for mechanisms/antibiotics, de-duplicated, same column
   layout so it is a drop-in replacement for the dashboard's input.
   Note: gene count drops 6 -> 5 because the only gene in that row was `bladder`;
   that is the intended correction, not lost data.

5. Empty-output register
   `data/exports/PHASEA_empty_outputs_register.csv` — 15 entries covering the 10
   zero-byte files and 5 header-only CSVs, each with explanation, expected
   producer, action, whether it blocks QA, and phase.

6. Reference repair attempt recorded
   `reports/PHASEA_mecA_reference_repair_attempt.json` — result
   BLOCKED_BY_NETWORK (getaddrinfo failed). The original
   `mecA_resistance_reference.fasta` is untouched and still not a clean CDS
   (2,207 bp, 108 internal stops in frame 1).

## Deliberately not modified

All original outputs, including the 12-row FIXED master, the two old summary CSVs,
the 182-row mecA audit, and the broken reference FASTA. Fixes are additive
versioned files; originals remain available for audit and rollback.

## QA gate

`python scripts/validate_repo.py` -> exit 0, PASS: 0 errors, 12 warnings, 25 info.
`--strict` -> exit 1 (warnings treated as errors), which is the intended target
state once the remaining items close.

Remaining warnings triage:

- Active blockers: REPRO-013/014 (reference still not a clean CDS; blocked by
  network, not by code), CAN-012 (108 rows with impossible QueryCoverage > 1.0;
  needs a re-run of the mecA search, not a text edit).
- Superseded by new Phase A files: CAN-006 (AKJ18188.1), CAN-008/CAN-009
  (summary drift).
- Historical/intentional: VAL-001 (validated edges deliberately 0), EMPTY-001/002
  (empty outputs, now registered), LIT-021 (`bladder` in the preserved source
  table; fixed in v4).
- Cosmetic/documented: PA-010 (master vs BLAST table BestHit for one row).

## Next steps (need your go-ahead)

1. Provide network access (or the verified FASTA) to complete the reference repair;
   then re-run the gate and strict mode.
2. Re-run the mecA search to replace the 182-row artefact and clear CAN-012.
3. Decide whether the PHASEA files should become canonical (then the old files are
   marked superseded rather than merely coexisting).
