# Methodology

This describes what the existing 24-phase pipeline actually did, what it can
support, and what the planned platform will do differently. It is written to be
checkable against the files.

## 1. Literature retrieval and curation

1. **Retrieval.** PubMed exports (`data/raw/pubmed_raw_20261226.xml`,
   `data/raw/batch_0.xml`) were parsed into `data/processed/metadata_complete.csv`
   and `metadata_complete_v2.csv` (113 records, 113 unique PMIDs, 94 abstracts).
2. **Extraction.** A heuristic extractor populated four free-text fields
   (`species`, `genes`, `mechanisms`, `antibiotics`) into
   `data/evidence/evidence_extracted_v3.csv`.
3. **Review.** Phase 21 produced sentence-level candidate tables
   (`phase21D_*`, `phase21G_*`) with co-occurrence metrics and review flags.
4. **Adjudication.** Phase 21M assigned priority labels and explicitly recorded
   `validated_edges: 0`.
5. **Experimental extraction.** Phase 21O transcribed reported PCR counts from the
   one full-text source available (PMID 43219936).

Known limitation: extraction is heuristic over abstracts; for 19 records there is
no abstract at all, and full text was available for only a small number of
records. Negation, hedging, and producer-vs-genotype distinctions are handled only
where a phase explicitly coded them.

## 2. Genome and proteome construction

1. `prepare_complete_proteome.py` parses `CP011526.1.gb` and `CP011527.1.gb`,
   extracts every CDS `translation` qualifier, and writes
   `DSM20231_proteins.fasta`.
2. Verified: 2,705 chromosome CDS + 29 plasmid CDS = 2,734 proteins, matching
   `AMR_All_Proteins.faa`.
3. `scripts/build_protein_database.py` (and equivalent BLAST commands) builds a
   local BLASTP database; `AMR_Local_Protein_DB.*` are its indexes.

## 3. Candidate identification (as executed)

1. Proteins were screened locally with BLASTP against a database built from the
   same assembly.
2. Annotations matching resistance-related vocabulary were collected into a
   candidate master (13 proteins).
3. `AMR_Annotation_Audit.csv` and `AMR_Candidate_QC_Audit.csv` record QC
   (translation present, internal stops, duplicates) — all clean.
4. `mecA_CORRECTED_182_RECORD_AUDIT.csv` records 182 hits, all
   `LOW_COVERAGE_UNCONFIRMED`, all against the project's own assembly.

Critical methodological observation: step 1 is an **intra-genome** search. A
protein matched to itself (12 of 13 best hits) or to a paralog in the same
assembly cannot establish that a gene is an AMR gene. Reference-database search
is a separate, still-to-do step.

## 4. mecA reference handling

`mecA_resistance_reference.fasta` is intended to be the N315 `mecA` CDS
(NG_047938.1). As delivered it is 2,207 bp, not divisible by 3, and translates
with internal stops in frame 1; no frame yields a clean PBP2a-length ORF. It is
therefore not fit for use as a query, and the 182-hit audit's `QueryLength` of
2,207 matches this file's nucleotide length — indicating a likely
nucleotide/protein unit error in that audit. This must be resolved before any
reference search is claimed.

## 5. What the current numbers mean

| Number | Meaning |
|---|---|
| 113 | Literature records retrieved and metadata-complete |
| 27 | Records with at least one extracted annotation |
| 1 | Record with both species and gene |
| 2 | PCR-confirmed pairs, both from one paper (PMID 43219936) |
| 3 | Priority-flagged pairs (1× P2, 2× P3) |
| 16 | Curated candidate rows / reconciliation rows |
| 13 | Annotation-based candidate proteins (0 confirmed) |
| 182 | Low-confidence mecA audit rows (0 confirming) |
| 1 | Network edge (abstract-supported, later downgraded to context-only) |
| 0 | Validated network edges |

## 6. Planned methodology (the platform, not yet built)

### Phase A — Canonical evidence model
- Single record table (PMID as key) with provenance and extraction metadata.
- One annotation table with a controlled `evidence_grade`:
  `ABSTRACT_MENTION`, `ISOLATE_DETECTION`, `PHENOTYPE_RESISTANCE`,
  `NEGATIVE_RESULT`, `CONTEXT_ONLY`, `REFERENCE_DB`, `GENOME_ANNOTATION`.
- Data-layer normalisation: case folding, delimiter splitting, synonym tables,
  removal of non-target tokens at source.
- Explicit negation/hedging handling so "not detected" never becomes a positive.
- A written adjudication rule resolving every cross-phase conflict.

### Phase B — Reference-database validation
- Install/use AMRFinderPlus and/or CARD; otherwise build a curated AMR protein
  reference plus a negative-control set of homologous non-AMR proteins.
- Rebuild the mecA reference from NG_047938.1 and verify: length % 3 == 0,
  single ORF, starts with M, expected length (~698–740 aa), no internal stops.
- BLASTP/DIAMOND the 2,734-protein proteome against the reference with explicit
  thresholds; classify each protein as `REFERENCE_HIT_CONFIRMING`,
  `SELF_GENOME_PARALOG_ONLY`, or `NO_MEANINGFUL_HIT`.
- Re-run the mecA search query-vs-proteome (and reverse) with coordinates, and
  replace the 182-row artefact with a thresholded table.

### Phase C — Replicon-resolved genome analysis
- Parse both GenBank files; verify lengths and CDS counts programmatically.
- Per-replicon candidate tables; explicit statement that the 29 plasmid CDS were
  screened and yielded 0 candidates.
- Resolve `Strand`/coordinate defects against GenBank features; add a `strain`
  field separating DSM 20231 (CP011526.1/CP011527.1) from ST228 (NC_0205xx).
- Manual-review queue for outliers (e.g. the 2,478-aa "FmtB").

### Phase D — Mechanism and phenotype classification
- Controlled mechanism scheme (enzymatic inactivation; target alteration/protection;
  efflux; permeability/porin; bypass; unknown).
- Separate tolerance/persistence (biofilm) from resistance mechanism.
- Separate genotype from phenotype; carry denominators (11/12, 9/12, 25 isolates)
  and study design with every prevalence estimate.
- Sum-to-total checks so summary tables cannot disagree.

### Phase E — Dashboard and figures
- Dashboard reads canonical tables only; network edges render only where the grade
  permits, with the grade shown; n < 3 yields an explicit
  "insufficient data for topology metrics" state.
- All figures regenerated from canonical data, with n and grade in captions.

### Phase F — Reproducibility and report
- Single orchestrator (`scripts/run_all.py`), pinned dependencies
  (`requirements-lock.txt`), run manifests with SHA-256 checksums and git commit.
- Versioned results; immutable raw inputs; PRISMA-style flow; explicit
  confirmed / candidate / unknown breakdown; clean-room re-run verification.
