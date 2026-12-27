# Reproducibility

## 1. What is tracked in git

- All code (`app/`, `scripts/`, root scripts), documentation (`docs/`, `README.md`),
  and reports (`reports/`).
- Curated tables: `data/processed/*.csv`, `data/evidence/*.csv`,
  `data/exports/**/*.csv`.
- Source assemblies: `data/exports/phase23/*.gb`, `*.fasta` inputs.
- Result figures and GraphML files under `results/`.

Not tracked: `AgentScientist/` and `AgentScientistHome/` (tooling/runtime), regenerable
BLAST indexes, caches, virtualenvs, logs, backups, and secrets.

## 2. Environment

- Python >= 3.10 (audited on 3.14.9).
- Install: `python -m pip install -r requirements.txt`
- Pinned: `requirements-lock.txt` reflects the audited environment
  (pandas 2.3.3, networkx 3.7, matplotlib 3.11.2, numpy 2.5.5, requests 2.34.2, pytest 9.1.1).
- Optional but required for reference searches: BLAST+ 2.17+ (`blastp`,
  `makeblastdb`). `diamond` is optional.
- The dashboard additionally needs `streamlit` and `biopython`.

## 3. One-command reproduction

```bash
python scripts/bootstrap.py          # verify environment, files, integrity
python scripts/run_all.py --stage all
```

Stages: `check` → `proteome` → `validate` → `report`.
`--strict` makes warnings fail (the target state after Phase A).
`--dry-run` shows actions without writing.

## 4. What is verified, and what is not

Verified by `scripts/validate_repo.py` (stdlib-only, runs in CI):
- record counts and PMID uniqueness/joins between metadata and evidence tables;
- prevalence arithmetic in the experimental-evidence table;
- category-sum reconciliation;
- absence of self-hits being reported as confirmations (flagged when present);
- zero-byte and header-only file inventory;
- GenBank CDS counts and proteome size;
- reference-CDS sanity (length % 3, internal stops);
- documentation presence and `.gitignore` sanity.

Not verified (and explicitly reported as not implemented):
- AMRFinderPlus/CARD reference searches (not installed);
- any claim that a candidate is a confirmed AMR gene;
- any network statistic from a one-edge graph.

## 5. Re-fetching the genomic inputs from NCBI

```bash
python scripts/fetch_reference_data.py --dry-run
python scripts/fetch_reference_data.py --force --outdir data/exports/phase23
```

Default is dry-run. Existing files are never overwritten without `--force`.
The script verifies CDS counts (2,705 / 29) and, for the mecA CDS, that it is a
clean ORF (divisible by 3, no internal stops, starts with M). If verification
fails, it refuses to replace the existing file and exits non-zero.

Accessions: `CP011526.1`, `CP011527.1`, `NG_047938.1`.

## 6. Known blocker: the mecA reference file

As delivered, `mecA_resistance_reference.fasta` is 2,207 bp, not divisible by 3,
and contains internal stops in frame 1; no frame gives a clean PBP2a-length ORF.
Do not use it as a BLAST query. Re-fetch NG_047938.1, confirm the CDS coordinates,
and replace it only after verification. Until then, reference-based conclusions
are unsupported.

## 7. Checksums and provenance

`scripts/run_all.py --stage report` writes `results/reproduction_status.json` with
SHA-256 checksums of the three canonical tables, the python version, the git commit
(if any), and explicit `NOT IMPLEMENTED` status for reference validation and
evidence grading. The status file records `confirmed_amr_genes: 0` and
`validated_edge_rows: 0`; it is a status artefact, not a biological claim.

## 8. Clean-room verification

For a reproducibility claim, a second operator should:
1. Clone the repo at a pinned commit.
2. Create a fresh environment from `requirements.txt`.
3. Run `python scripts/run_all.py --stage all`.
4. Confirm `results/reproduction_status.json` counts and checksums match those
   committed with the release.

Any mismatch is a defect, not a rounding difference.
