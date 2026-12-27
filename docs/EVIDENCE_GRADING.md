# Evidence Grading and Adjudication

This is the missing control in the current pipeline: a single, explicit rule that
determines whether a record or a protein may contribute a network edge or be
called confirmed. Until this is applied, every downstream number is ambiguous.

## 1. Record-level grades (literature)

| Grade | Definition | May create an edge? |
|---|---|---|
| `ABSTRACT_MENTION` | Species/gene term appears in an abstract with no reported detection | No |
| `ISOLATE_DETECTION` | Primary article reports detection in named isolates, with method and counts | Yes |
| `PHENOTYPE_RESISTANCE` | Primary article reports phenotypic resistance (e.g. MIC/disk) with method | Yes (phenotype edge) |
| `NEGATIVE_RESULT` | Article reports absence/non-detection | No — never a positive edge |
| `CONTEXT_ONLY` | Gene/species appear as background, motivation, or proposed mechanism | No |
| `REFERENCE_DB` | Record came from a database query (NCBI Gene/Protein), not a study | No |
| `GENOME_ANNOTATION` | Record came from a genome annotation/BLAST run | No (separate genome edge type) |

Rules:
1. An edge requires **both** terms explicitly annotated in the same record **and**
   a grade that permits edges.
2. `NEGATIVE_RESULT` records are retained and counted, never merged into positives.
3. `PRODUCTION`/`producer` wording (e.g. "OXA-48-producing") is
   `P2_PRODUCER_LABEL_REQUIRES_GENOTYPE_CONFIRMATION` until a genotype is shown.
4. Co-occurrence in adjacent sentences is not co-occurrence in one sentence; record
   which one applies.
5. Every edge stores: PMID, DOI, grade, method, counts (Positive/Total), the exact
   snippet, and the extractor/adjudicator version.

## 2. Protein-level classes (genome side)

For each of the 2,734 proteins, against a reference database with stated
thresholds:

| Class | Definition |
|---|---|
| `REFERENCE_HIT_CONFIRMING` | Significant hit to a curated AMR reference with identity/coverage above the pre-registered threshold |
| `SELF_GENOME_PARALOG_ONLY` | Hit only to the same assembly (self or paralog) — no reference support |
| `NO_MEANINGFUL_HIT` | No hit above threshold |

A self-hit is never `REFERENCE_HIT_CONFIRMING`, regardless of identity.

## 3. Thresholds (must be pre-registered, not tuned after seeing results)

- Identity and coverage thresholds depend on the reference and the search tool.
  Record the exact command, database version/date, and parameters.
- For a protein family such as `mecA`, require full-length or near-full-length
  alignment plus identity consistent with the family; short high-identity
  fragments (e.g. 16–58 aa) are not confirmations.
- Report the threshold and the sensitivity analysis (e.g. ±5% identity) rather
  than a single cut-off presented as decisive.

## 4. Adjudication workflow

1. Extract (automatic) → 2. Auto-flag (negation, producer wording, multi-value
parsing, case variants) → 3. Prioritise (P1/P2/P3) → 4. Human review of all P1/P2
and a random sample of P3 → 5. Assign grade → 6. Freeze an immutable snapshot with
a checksum → 7. Derive edges from frozen grades only.

Conflict rule: when two phases disagree, the later, more constrained adjudication
wins **only if** it records why. Otherwise the conflict stays open and is reported
as unresolved. The current `DIRECT_PCR_EVIDENCE` (phase 21O) vs
`P3_CONTEXT_ONLY_NOT_VALIDATED` (phase 21M) conflict for PMID 43219936 / `mecA`
must be resolved explicitly — the PCR counts (11/12) are real, so the likely
correct outcome is `ISOLATE_DETECTION` with a note that the source is an
antibacterial-activity study, but this is a decision for the reviewer, not an
inference by the pipeline.

## 5. What "confirmed" means here

Confirmed means: an explicit experimental method reported in a primary source, or
a reference-database hit meeting pre-registered thresholds. It does not mean
"biologically validated in a wet lab by this project". The repository contains
**zero** confirmed AMR genes and **zero** validated edges as of this audit.
