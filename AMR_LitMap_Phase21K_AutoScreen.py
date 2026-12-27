#!/usr/bin/env python3
"""
AMR-LitMap Phase 21K — automated literature evidence screening
Uses Europe PMC's public REST API and local extracted-text files.
Standard-library only; does NOT overwrite source datasets.
"""

from pathlib import Path
import csv
import json
import re
import time
import urllib.parse
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

ROOT = Path(r"D:\AMR-LitMap")
EXPORTS = ROOT / "data" / "exports"
REFERENCES = ROOT / "data" / "evidence" / "references"
OUT = EXPORTS / "phase21K_automated_screen"
OUT.mkdir(parents=True, exist_ok=True)

# Add PMIDs here if they are not present in the Phase 21I/21J CSV files.
MANUAL_PMIDS = ["43219936"]

# Conservative starter dictionary. Extend this as your project scope requires.
SPECIES = {
    "Staphylococcus aureus": [r"\bStaphylococcus aureus\b", r"\bS\.\s*aureus\b"],
    "Escherichia coli": [r"\bEscherichia coli\b", r"\bE\.\s*coli\b"],
    "Klebsiella pneumoniae": [r"\bKlebsiella pneumoniae\b", r"\bK\.\s*pneumoniae\b"],
    "Pseudomonas aeruginosa": [r"\bPseudomonas aeruginosa\b", r"\bP\.\s*aeruginosa\b"],
    "Enterococcus faecalis": [r"\bEnterococcus faecalis\b", r"\bE\.\s*faecalis\b"],
    "Enterococcus faecium": [r"\bEnterococcus faecium\b", r"\bE\.\s*faecium\b"],
    "Acinetobacter baumannii": [r"\bAcinetobacter baumannii\b", r"\bA\.\s*baumannii\b"],
    "Salmonella enterica": [r"\bSalmonella enterica\b"],
    "Streptococcus pneumoniae": [r"\bStreptococcus pneumoniae\b", r"\bS\.\s*pneumoniae\b"],
}

GENES = {
    "mecA": [r"\bmecA\b"],
    "mecC": [r"\bmecC\b"],
    "vanA": [r"\bvanA\b"],
    "vanB": [r"\bvanB\b"],
    "blaKPC": [r"\bblaKPC(?:-\d+)?\b", r"\bKPC(?:-\d+)?\b"],
    "blaNDM": [r"\bblaNDM(?:-\d+)?\b", r"\bNDM(?:-\d+)?\b"],
    "blaOXA-48-like": [r"\bblaOXA[- ]?48(?:-like)?\b", r"\bOXA[- ]?48(?:-like)?\b"],
    "blaCTX-M": [r"\bblaCTX[- ]?M(?:-\d+)?\b", r"\bCTX[- ]?M(?:-\d+)?\b"],
    "blaTEM": [r"\bblaTEM(?:-\d+)?\b"],
    "blaSHV": [r"\bblaSHV(?:-\d+)?\b"],
    "ermB": [r"\bermB\b"],
    "tetM": [r"\btetM\b"],
    "sul1": [r"\bsul1\b"],
    "intI1": [r"\bintI[- ]?1\b", r"\bclass 1 integron\b"],
    "qnrS": [r"\bqnrS(?:\d+)?\b"],
    "aac(6')-Ib": [r"\baac\(6['’]?\)-Ib\b"],
}

EXPERIMENTAL_CUES = re.compile(
    r"\b(PCR|polymerase chain reaction|qPCR|RT-PCR|sequenc(?:e|ing)|"
    r"whole[- ]genome|genotyp(?:e|ic|ing)|isolates? (?:carried|harbour|harbor|contained|were positive)|"
    r"gene (?:was|were)? ?detected|detected (?:the )?(?:gene|mecA|mecC|vanA|vanB)|"
    r"amplif(?:ied|ication)|positive for)\b", re.I
)
NEGATION = re.compile(
    r"\b(no|not|without|negative for|failed to detect|absence of|not detected)\b", re.I
)
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")


def get_url(url, timeout=35):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "AMR-LitMap/1.0 (academic literature screening; contact: local-user)"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read()


def read_csv_rows(path):
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    except Exception:
        return []


def find_pmids():
    found = set(MANUAL_PMIDS)
    candidate_files = [
        EXPORTS / "phase21I_evidence_adjudication.csv",
        EXPORTS / "phase21J_fulltext_review_queue.csv",
    ]
    for path in candidate_files:
        if not path.exists():
            continue
        for row in read_csv_rows(path):
            for key, value in row.items():
                if key and value and ("pmid" in key.lower() or key.lower() in {"pubmed_id", "publication_id"}):
                    match = re.search(r"\b\d{6,9}\b", str(value))
                    if match:
                        found.add(match.group(0))
    return sorted(found)


def europe_pmc_record(pmid):
    query = urllib.parse.quote(f"EXT_ID:{pmid}")
    url = (
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
        f"?query={query}&format=json&resultType=core"
    )
    data = json.loads(get_url(url).decode("utf-8"))
    results = data.get("resultList", {}).get("result", [])
    return results[0] if results else {}


def europe_pmc_fulltext(pmid):
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmid}/fullTextXML"
    raw = get_url(url)
    root = ET.fromstring(raw)
    text = " ".join(t.strip() for t in root.itertext() if t and t.strip())
    return re.sub(r"\s+", " ", text).strip()


def local_text_fallback(title):
    if not title or not REFERENCES.exists():
        return None, None
    title_terms = {
        x.lower() for x in re.findall(r"[A-Za-z]{4,}", title)
        if x.lower() not in {"with", "from", "against", "using", "study", "analysis"}
    }
    best = (0, None, None)
    for path in REFERENCES.glob("*_extracted.txt"):
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
            head = content[:12000].lower()
            score = sum(1 for term in title_terms if term in head)
            if score > best[0]:
                best = (score, path, content)
        except Exception:
            pass
    # Require several distinctive title terms before assigning a local file.
    minimum = min(5, max(3, len(title_terms) // 3))
    if best[1] is not None and best[0] >= minimum:
        return best[2], str(best[1])
    return None, None


def detect_all(text, dictionary):
    hits = []
    for canonical, patterns in dictionary.items():
        if any(re.search(pattern, text, re.I) for pattern in patterns):
            hits.append(canonical)
    return hits


def analyse_text(pmid, title, source, text):
    sentences = [s.strip() for s in SENTENCE_SPLIT.split(text) if len(s.strip()) > 25]
    rows = []
    for i, sentence in enumerate(sentences):
        species = detect_all(sentence, SPECIES)
        genes = detect_all(sentence, GENES)
        if species and genes:
            for sp in species:
                for gene in genes:
                    cue = bool(EXPERIMENTAL_CUES.search(sentence))
                    neg = bool(NEGATION.search(sentence))
                    status = (
                        "NEGATED_OR_ABSENCE_CONTEXT_REVIEW" if neg else
                        "EXPERIMENTAL_TEXT_SUPPORT_REQUIRES_MANUAL_VALIDATION" if cue else
                        "SAME_SENTENCE_CO_OCCURRENCE_ONLY"
                    )
                    rows.append({
                        "PMID": pmid, "title": title, "species": sp, "gene": gene,
                        "evidence_status": status, "evidence_scope": "same_sentence",
                        "experimental_cue": cue, "possible_negation": neg,
                        "evidence_text": sentence[:1800], "source": source
                    })
        # Adjacent sentence context is deliberately lower-confidence.
        if i + 1 < len(sentences):
            next_sentence = sentences[i + 1]
            sp_left = detect_all(sentence, SPECIES)
            gene_right = detect_all(next_sentence, GENES)
            gene_left = detect_all(sentence, GENES)
            sp_right = detect_all(next_sentence, SPECIES)
            pairs = [(sp, gene, sentence + " || " + next_sentence)
                     for sp in sp_left for gene in gene_right]
            pairs += [(sp, gene, sentence + " || " + next_sentence)
                      for sp in sp_right for gene in gene_left]
            for sp, gene, evidence in pairs:
                rows.append({
                    "PMID": pmid, "title": title, "species": sp, "gene": gene,
                    "evidence_status": "ADJACENT_SENTENCE_CONTEXT_REVIEW",
                    "evidence_scope": "adjacent_sentences",
                    "experimental_cue": bool(EXPERIMENTAL_CUES.search(evidence)),
                    "possible_negation": bool(NEGATION.search(evidence)),
                    "evidence_text": evidence[:1800], "source": source
                })
    # Deduplicate repeated snippets while retaining the evidence scope.
    unique = {}
    for row in rows:
        key = (row["species"], row["gene"], row["evidence_status"], row["evidence_text"])
        unique[key] = row
    return list(unique.values())


def main():
    pmids = find_pmids()
    all_evidence = []
    retrieval = []

    print("=" * 68)
    print("AMR-LITMAP PHASE 21K — AUTOMATED EVIDENCE SCREEN")
    print("=" * 68)
    print(f"PMIDs queued: {len(pmids)}")
    print("Connecting to Europe PMC...")

    for number, pmid in enumerate(pmids, 1):
        print(f"[{number}/{len(pmids)}] PMID {pmid}")
        title, source, text = "", "metadata_only", ""
        try:
            record = europe_pmc_record(pmid)
            title = record.get("title", "") or ""
            abstract = record.get("abstractText", "") or ""
            try:
                text = europe_pmc_fulltext(pmid)
                source = "Europe_PMC_fullTextXML"
            except Exception:
                text = abstract
                source = "Europe_PMC_abstract_only" if abstract else "metadata_only"
            if not text:
                local, local_path = local_text_fallback(title)
                if local:
                    text, source = local, f"local_extracted_text:{local_path}"
            if text:
                all_evidence.extend(analyse_text(pmid, title, source, text))
            retrieval.append({
                "PMID": pmid, "title": title, "source": source,
                "pmcid": record.get("pmcid", ""),
                "doi": record.get("doi", ""),
                "is_open_access": record.get("isOpenAccess", ""),
                "fulltext_available_to_script": bool(text),
                "characters_screened": len(text),
                "retrieval_status": "SUCCESS" if record else "NO_EUROPE_PMC_RECORD"
            })
        except Exception as exc:
            retrieval.append({
                "PMID": pmid, "title": title, "source": source,
                "pmcid": "", "doi": "", "is_open_access": "",
                "fulltext_available_to_script": False,
                "characters_screened": 0,
                "retrieval_status": f"ERROR: {type(exc).__name__}: {exc}"
            })
        time.sleep(0.35)  # polite API pacing

    evidence_path = OUT / "phase21K_species_gene_evidence.csv"
    retrieval_path = OUT / "phase21K_retrieval_audit.csv"
    summary_path = OUT / "phase21K_summary.json"

    evidence_fields = [
        "PMID", "title", "species", "gene", "evidence_status",
        "evidence_scope", "experimental_cue", "possible_negation",
        "evidence_text", "source"
    ]
    with evidence_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=evidence_fields)
        writer.writeheader()
        writer.writerows(all_evidence)

    retrieval_fields = [
        "PMID", "title", "source", "pmcid", "doi", "is_open_access",
        "fulltext_available_to_script", "characters_screened", "retrieval_status"
    ]
    with retrieval_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=retrieval_fields)
        writer.writeheader()
        writer.writerows(retrieval)

    counts = {}
    for row in all_evidence:
        counts[row["evidence_status"]] = counts.get(row["evidence_status"], 0) + 1

    summary = {
        "pipeline": "AMR-LitMap Phase 21K",
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "pmids_screened": len(pmids),
        "articles_with_retrieval_success": sum(
            1 for r in retrieval if r["retrieval_status"] == "SUCCESS"
        ),
        "evidence_rows": len(all_evidence),
        "evidence_status_counts": counts,
        "important_limitation": (
            "Automated text screening is not biological validation. "
            "No species-gene edge is labelled fully validated. Manually inspect "
            "isolate-level methods/results, tables, supplementary data, controls, "
            "sample denominators and negation before accepting a network edge."
        ),
        "outputs": [str(evidence_path), str(retrieval_path), str(summary_path)]
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n" + "=" * 68)
    print("PHASE 21K COMPLETE")
    print(f"Articles screened: {len(pmids)}")
    print(f"Evidence rows: {len(all_evidence)}")
    for key, value in sorted(counts.items()):
        print(f"{key}: {value}")
    print("\nSaved outputs:")
    print(evidence_path)
    print(retrieval_path)
    print(summary_path)
    print("\nIMPORTANT: These are candidate evidence records, not final validated edges.")
    print("Original datasets were not modified.")
    print("=" * 68)


if __name__ == "__main__":
    main()
