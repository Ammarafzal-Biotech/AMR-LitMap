# Internal QA register — UNRES-001 to UNRES-012

Internal only. This register is intentionally not rendered by the public dashboard.

Entries: 12. Generated from the verified project data; do not publish as research results.

| ID | Issue | Status | Severity | Detail | Impact | Next step |
|----|-------|--------|----------|--------|--------|-----------|
| UNRES-001 | mecA presence/absence in DSM 20231 | OPEN_BLOCKED | high | No reference-database search; reference FASTA invalid; no network. | Cannot confirm or exclude mecA. | Verified reference CDS + thresholded search |
| UNRES-002 | mecA_CORRECTED_182_RECORD_AUDIT.csv (108 rows with QueryCoverage > 1.0) | OPEN_BLOCKED | high | Values >1.0 are impossible for a single local alignment; needs a re-run of the search. | Audit artefact cannot support any claim. | Re-run search with corrected reporting |
| UNRES-003 | 10 zero-byte outputs and 5 header-only CSVs | OPEN_PARTIAL | medium | Documented in PHASEA_empty_outputs_register.csv; nucleotide CDS outputs and independent verification formats not produced. | No nucleotide-level or independent verification evidence. | Implement extractor + verification run |
| UNRES-004 | AMR_Candidate_Gene_Master_FIXED.csv has 12 rows (AKJ18188.1 missing) | RESOLVED_PHASEA | low | Restored in AMR_Candidate_Gene_Master_PHASEA_13.csv; old file left untouched. | None for new work; legacy file still inconsistent. | Mark old file superseded |
| UNRES-005 | Two summary CSVs sum to 12 against a 13-row master | RESOLVED_PHASEA | low | PHASEA summaries are identical and sum to 13; legacy files remain. | Legacy summaries misleading if used. | Mark superseded |
| UNRES-006 | AKJ18246.1 BestHit definitional difference | RESOLVED_PHASEB | low | Top hit (self) vs best non-self hit; documented in PHASEB_AKJ18246_1_discrepancy.csv. | None once both columns are used. | Carry BestNonSelfHit in all exports |
| UNRES-007 | AMR_Local_BLASTP.tsv lacks a header row | OPEN | low | First line is data; column semantics undocumented. | Parsing risk for downstream tooling. | Regenerate with header |
| UNRES-008 | Two application entry points (root app.py vs app/app.py) | OPEN | medium | Different feature sets; canonical entry point not decided. | Confusing onboarding; duplicated maintenance. | Designate canonical entry point |
| UNRES-009 | Root 43237902_*abstract.txt contain unrelated paper text | OPEN | medium | Abstract files do not match the CBDV paper; PDF is correct. | Mis-citation risk if abstract files are used. | Archive correct abstract; deprecate root files |
| UNRES-010 | boltzmann_test.py contains a placeholder API-key literal | OPEN | low | Replace with environment lookup before any public push. | Leak risk if pushed as-is. | Harden before push |
| UNRES-011 | biofilm formation coded as a resistance mechanism; bladder in raw genes | OPEN_PARTIAL | medium | v4 normalized table fixes both for new work; raw source tables preserved. | Legacy exports can overstate mechanisms/genes. | Migrate canonical table to v4 |
| UNRES-012 | Two strains conflated in narrative (DSM 20231 vs ST228) | OPEN | medium | CP011526.1/CP011527.1 vs NC_0205xx; no strain field in master tables. | Taxonomic/strains error if merged. | Add strain/accession fields |

## Notes

- mecA presence/absence remains UNRESOLVED; absence is not claimed.
- These entries are development/QA records, not literature evidence or AMR classifications.
- The public dashboard shows limitations only in its Methods/limitations text and the Evidence tab.
