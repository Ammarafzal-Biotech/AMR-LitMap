# Data Dictionary

AMR-LitMap data is deliberately split by provenance: raw retrieval, curated
literature records, per-phase adjudication working files, and final annotation
outputs. This document describes every table that the QA gate or the dashboard
reads, plus the conventions that must not be broken.

## Conventions

| Convention | Meaning |
|---|---|
| `NA` | Literal string meaning "not stated / not extracted". It is **not** a missing-value code that pandas should coerce — use `keep_default_na=False` when reading. |
| empty field | Not present in that version of the export. Treated as absent, never as zero. |
| multi-value cells | Comma-separated free text. These are **not** normalised in the source tables; splitting and case-folding happen only in `app/dashboard_core.py`. |
| `True`/`False` | Lowercase or uppercase depending on the file; compare case-insensitively. |
| IDs | `PMID` is a string (leading zeros are not significant but preserve as text). `ProteinID` is a GenBank protein accession (e.g. `AKJ16765.1`). `LocusTag` is a genome-local tag (e.g. `AA076_04460`). |

## Literature records

### `data/processed/metadata_complete_v2.csv` — canonical record metadata
One row per PMID. This is the metadata join key for everything else.

| Column | Type | Notes |
|---|---|---|
| `PMID` | string | 113 unique values; primary key |
| `DOI` | string | May be empty |
| `title` | string | Full title |
| `year` | integer | Publication year |
| `journal` | string | Journal or source |
| `abstract` | string | Abstract text; empty for 19 records |

Observed: 113 rows, 113 unique PMIDs, 94 non-empty abstracts.

### `data/evidence/evidence_extracted_v3.csv` — extracted annotations
One row per PMID, four annotation fields.

| Column | Notes |
|---|---|
| `species` | Free text; may be multi-value; `NA` when absent |
| `genes` | Free text; may be multi-value; known false positive `bladder` present |
| `mechanisms` | Free text; includes `biofilm formation` (a tolerance phenotype, not a resistance mechanism) |
| `antibiotics` | Free text; case variants not normalised |
| `PMID`, `DOI` | Join keys |

Observed: 113 rows; 13 species, 6 genes, 5 mechanisms, 11 antibiotic values across 27 records; 1 record has both species and gene.

### `data/exports/reviewed_species_gene_evidence.csv` — reviewed annotations
Same 113 PMIDs plus review columns.

| Column | Notes |
|---|---|
| `species`, `genes`, `mechanisms`, `antibiotics` | Same free-text semantics |
| `gene_review_required` | Flag |
| `study_type` | Study design as recorded |
| `evidence_level` | Evidence tier as recorded |
| `association_status` | Adjudication status |
| `network_eligible` | Whether the row may contribute a network edge |
| `review_required` | Flag |

This file disagrees with `evidence_extracted_v3.csv` on populated counts (14/6/6/12 vs 13/6/5/11) and has no stated precedence rule. Treat it as a working review artefact, not the canonical table.

### `data/exports/phase21D_species_gene_evidence.csv` — sentence-level candidates
| Column | Notes |
|---|---|
| `PMID`, `title`, `DOI` | Record identity |
| `candidate_species`, `candidate_genes` | Terms extracted from the abstract |
| `title_similarity` | Title/abstract similarity score (e.g. 0.392 for a weak link) |
| `species_sentences`, `gene_sentences`, `linked_sentences` | Source sentence spans |
| `species_gene_same_sentence` | Whether co-occurrence is within one sentence |
| `evidence_status` | e.g. `SPECIES_ONLY`, `GENE_ONLY` |
| `manual_review` | Human review required flag |

### `data/exports/phase21G_biological_evidence.csv` — biological relation check
Adds `species_detected`, `genes_detected`, `same_sentence_pairs`, `adjacent_sentence_pairs`, `evidence_snippets`, `evidence_status`, `manual_review`, `biological_relationship_confirmed`.

`biological_relationship_confirmed` is `False` for every current row. That is the correct, honest state: co-occurrence has not been confirmed as a biological relationship.

### `data/exports/phase21O_validated_candidates.csv` — experimental evidence
| Column | Notes |
|---|---|
| `Species`, `Gene` | Case as reported (note `intI1` is written lowercase here) |
| `Method` | e.g. `PCR` |
| `Positive`, `Total` | Counts; prevalence must equal Positive/Total |
| `Prevalence` | Percentage string |
| `Evidence`, `DOI`, `Status` | `DIRECT_PCR_EVIDENCE` for the current rows |

Current content: 2 rows, both from PMID 43219936 — `mecA` 11/12 (91.67%) and `intI1` 9/12 (75%). Arithmetic verified by the QA gate.

### `data/exports/phase21M_priority_audit/phase21M_species_gene_priority.csv` — adjudication priorities
| Column | Notes |
|---|---|
| `species`, `gene` | Pair |
| `priority` | One of `P1_DIRECT_EXPERIMENTAL_EVIDENCE`, `P2_PRODUCER_LABEL_REQUIRES_GENOTYPE_CONFIRMATION`, `P3_CONTEXT_ONLY_NOT_VALIDATED` |
| `evidence_records` | Number of supporting records |
| `direct_assay_candidates` | Rows with a direct assay |
| `producer_unresolved` | "Producer" wording not resolved to genotype |
| `cooccurrence_only` | Rows that are co-occurrence only |
| `negation_review` | Rows needing negation review |
| `PMIDs` | Supporting PMIDs |
| `next_action` | Required follow-up |

Current: 3 rows (1× P2, 2× P3). No P1 rows, consistent with `validated_edges: 0`.

### `data/exports/phase21M_priority_audit/phase21M_summary.json` — phase manifest
Contains `articles`, `evidence_records`, `species_gene_pairs`, retrieval-status counts, adjudication counts, `priority_pairs`, and `validated_edges` (0). Use this as the phase's self-declared outcome.

## Genome and annotation outputs

### `data/exports/phase23/CP011526.1.gb` and `CP011527.1.gb`
GenBank flat files for *S. aureus* subsp. *aureus* DSM 20231: chromosome 2,755,072 bp / 2,705 CDS; plasmid 27,490 bp / 29 CDS. These are the source of the 2,734-protein proteome.

### `data/exports/phase23/mecA_resistance_reference.fasta`
Single-record FASTA intended as the N315 `mecA` (PBP2a) CDS. **Known defect:** the sequence is 2,207 bp, not divisible by 3, and contains internal stop codons in frame 1; it is not a clean CDS and must not be used as a BLAST query. See `docs/REPRODUCIBILITY.md`.

### `data/exports/phase23/phase23_genomic_locations.csv`
| Column | Notes |
|---|---|
| `Gene_ID`, `Gene_Name`, `Description`, `Organism`, `Taxonomy_ID` | NCBI Gene identifiers |
| `Chromosome_Accession` | e.g. `NC_020533.1` (ST228), **not** DSM 20231 |
| `Gene_Start`, `Gene_Stop` | Coordinates |
| `Strand` | **Empty on every row** — a defect |
| `Status` | `GENOMIC_LOCATION_RETRIEVED` |

### `data/exports/phase23/phase23_manual_verification.csv`
Manual disposition of one locus: `mecA` / *S. aureus* / `AA076_04890` / `AKJ16851.1`, product "Competence negative regulator MecA", `AMR_Interpretation = NOT_RESISTANCE_mecA`, `Include_in_AMR_Count = False`. This is a correct negative determination and should be surfaced as a first-class result.

### `data/exports/phase24/AMR_FINAL_INTEGRATED_MASTER.csv`
The candidate table: 13 rows, all from `CP011526.1`.

| Column | Notes |
|---|---|
| `ProteinID` | GenBank protein accession (primary key) |
| `Genome` | Source genome |
| `Product`, `Category` | Annotation and curated category |
| `LocusTag`, `Start`, `End`, `Strand` | Coordinates |
| `ProteinLength` | Amino acids |
| `TranslationPresent`, `InternalStop`, `DuplicateProtein` | QC flags |
| `LocalBLASTHits`, `BestHit`, `Identity`, `AlignmentLength`, `Coverage`, `Evalue` | Local BLAST result |
| `EvidenceStatus` | Every row reads "Annotation-based candidate; independent AMR reference validation pending" |

All 13 are pending; **0 are confirmed**.

### `data/exports/phase24/AMR_Candidate_Gene_Master_FIXED.csv`
12 rows (`Product`, `Gene`, `LocusTag`, `ProteinID`, `Location`). `AKJ18188.1` is missing relative to the 13-row master — a tracked discrepancy.

### `data/exports/phase24/AMR_Evidence_Summary.csv` / `AMR_FINAL_CATEGORY_SUMMARY.csv`
`Category`, `Count`. These two files disagree (labels and counts; sums to 12 vs 13 rows). They must be generated from one query.

### `data/exports/phase24/mecA_CORRECTED_182_RECORD_AUDIT.csv`
| Column | Notes |
|---|---|
| `Gene`, `Subject` | `Subject` is the project's own assembly (`gb|CP011526.1|` / `gb|CP011527.1|`) |
| `Identity`, `AlignmentLength`, `QueryLength`, `QueryCoverage`, `Evalue`, `BitScore` | BLAST metrics |
| `Classification` | 182/182 `LOW_COVERAGE_UNCONFIRMED` |

108 rows report `QueryCoverage > 1.0` (max 2.628), which is not possible for a single local alignment — a reporting defect.

### `data/exports/phase24/AMR_BLASTP_Best_Hits.csv`
Per-query best hit. 12 of 13 rows are self-hits (`CP011526.1_<query>`); one (`AKJ18246.1` → `AKJ17109.1`, 60.59% identity) is an intra-genome paralog. Self-hits are not evidence of AMR function.

### `data/exports/phase22/phase22_species_gene_matches.csv`
NCBI Gene retrievals: `Gene_ID`, `Gene_Name`, `Description`, `Organism`, `Taxonomy_ID`, `Gene_Match`, `Species_Match`, `Status` (`RETRIEVED_REQUIRES_MANUAL_REVIEW`). Reference-database retrievals, **not** literature evidence. These come from ST228 accessions, not DSM 20231.

## Network and derived artefacts

| File | Contents |
|---|---|
| `results/network_analysis_v3/species_gene_network.graphml` | The only non-trivial network: 2 nodes, 1 edge (`Staphylococcus aureus` — `mecA`) |
| `results/network_analysis/{species_gene,gene_mech,mech_abx}_network.graphml` | Empty graphs (0 nodes, 0 edges) |
| `results/network_analysis/*_metrics.csv` | Header only (`degree, weighted_degree, betweenness`) — no nodes to score |
| `results/phase5/species_gene_matrix.csv` | Header only (`species`) |
| `data/exports/phase18_network_edges.csv` | 1 edge row, validation status `ABSTRACT_SUPPORTED` |
| `data/exports/phase19C_validated_edges.csv` | Header only — zero validated edges |

## Deliberately excluded from version control
Large regenerable BLAST index files (`*.psq`, `*.phr`, `*.pin`, `*.nsq`, `*.ntf`, etc.) and the `AgentScientist/` tooling tree. Source FASTA/GenBank files are tracked.
