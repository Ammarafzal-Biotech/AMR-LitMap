#!/usr/bin/env python3
"""
AMR-LitMap Phase 21L
Corrected Europe PMC full-text retrieval and conservative evidence re-adjudication.

Reads Phase 21K outputs, uses PMCID (not PMID) for Europe PMC fullTextXML,
cleans embedded HTML/XML markup, and separates gene mentions from experimental
gene-detection evidence. It never labels an edge biologically validated.
Standard-library only.
"""

from pathlib import Path
import csv
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape
from html.parser import HTMLParser
from datetime import datetime, timezone

ROOT = Path(r"D:\AMR-LitMap")
INPUT = ROOT / "data" / "exports" / "phase21K_automated_screen"
OUT = ROOT / "data" / "exports" / "phase21L_fulltext_adjudication"
OUT.mkdir(parents=True, exist_ok=True)

SPECIES = {
    "Staphylococcus aureus": [r"\bStaphylococcus aureus\b", r"\bS\.\s*aureus\b"],
    "Klebsiella pneumoniae": [r"\bKlebsiella pneumoniae\b", r"\bK\.\s*pneumoniae\b"],
    "Escherichia coli": [r"\bEscherichia coli\b", r"\bE\.\s*coli\b"],
    "Pseudomonas aeruginosa": [r"\bPseudomonas aeruginosa\b", r"\bP\.\s*aeruginosa\b"],
    "Enterococcus faecalis": [r"\bEnterococcus faecalis\b", r"\bE\.\s*faecalis\b"],
    "Enterococcus faecium": [r"\bEnterococcus faecium\b", r"\bE\.\s*faecium\b"],
    "Acinetobacter baumannii": [r"\bAcinetobacter baumannii\b", r"\bA\.\s*baumannii\b"],
    "Salmonella enterica": [r"\bSalmonella enterica\b"],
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
}

# Cues are intentionally stricter than ordinary co-occurrence.
DIRECT_ASSAY = re.compile(
    r"\b(PCR|polymerase chain reaction|qPCR|RT-PCR|real[- ]time PCR|"
    r"whole[- ]genome sequencing|WGS|sequencing|genotyp(?:e|ic|ing)|"
    r"gene detection|detected (?:the )?(?:gene|bla|mecA|mecC|vanA|vanB)|"
    r"amplif(?:ied|ication)|positive for (?:the )?(?:gene|bla|mecA|mecC|vanA|vanB))\b",
    re.I
)
ISOLATE_LINK = re.compile(
    r"\b(isolate|isolates|strain|strains|clinical sample|patient isolate|"
    r"carried|harbour(?:ed)?|harbor(?:ed)?|contained|positive)\b", re.I
)
PRODUCER_WORDING = re.compile(r"\b(?:OXA[- ]?48|KPC|NDM)[- ]producing\b", re.I)
NEGATION = re.compile(
    r"\b(no|not|without|negative for|failed to detect|absence of|not detected)\b", re.I
)
NON_EVIDENCE_CONTEXT = re.compile(
    r"\b(proposed|strategy|potential|could|may|might|review|background|"
    r"previously reported|has been proposed)\b", re.I
)

class TextOnly(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        if data and data.strip():
            self.parts.append(data.strip())

def clean_markup(value):
    value = unescape(value or "")
    parser = TextOnly()
    try:
        parser.feed(value)
        value = " ".join(parser.parts)
    except Exception:
        value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()

def get_bytes(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "AMR-LitMap/1.1 (research screening)"}
    )
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read()

def get_record(pmid):
    q = urllib.parse.quote(f"EXT_ID:{pmid}")
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search"
           f"?query={q}&format=json&resultType=core")
    data = json.loads(get_bytes(url).decode("utf-8"))
    items = data.get("resultList", {}).get("result", [])
    return items[0] if items else {}

def get_fulltext_by_pmcid(pmcid):
    if not pmcid or not str(pmcid).startswith("PMC"):
        return None
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
    raw = get_bytes(url)
    root = ET.fromstring(raw)
    chunks = []
    for element in root.iter():
        tag = element.tag.split("}")[-1].lower()
        if tag in {"title", "p", "abstract", "caption", "td", "th"}:
            txt = " ".join(t.strip() for t in element.itertext() if t and t.strip())
            if txt:
                chunks.append(txt)
    text = clean_markup(" ".join(chunks))
    return text or None

def hits(text, dictionary):
    found = []
    for name, patterns in dictionary.items():
        if any(re.search(p, text, re.I) for p in patterns):
            found.append(name)
    return found

def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(])", text) if len(s.strip()) > 25]

def classify(sentence, species, gene):
    neg = bool(NEGATION.search(sentence))
    assay = bool(DIRECT_ASSAY.search(sentence))
    isolate = bool(ISOLATE_LINK.search(sentence))
    producer = bool(PRODUCER_WORDING.search(sentence))
    generic = bool(NON_EVIDENCE_CONTEXT.search(sentence))

    if neg:
        status = "NEGATION_REVIEW_REQUIRED"
    elif assay and isolate:
        status = "EXPERIMENTAL_GENE_DETECTION_CANDIDATE"
    elif producer:
        status = "RESISTANCE_PRODUCER_PHENOTYPE_OR_GENOTYPE_UNRESOLVED"
    elif generic:
        status = "BACKGROUND_OR_PROPOSED_CONTEXT"
    else:
        status = "CO_OCCURRENCE_ONLY"

    return status, assay, isolate, producer, neg

def main():
    evidence_file = INPUT / "phase21K_species_gene_evidence.csv"
    audit_file = INPUT / "phase21K_retrieval_audit.csv"
    if not evidence_file.exists() or not audit_file.exists():
        raise SystemExit("Phase 21K input CSV files not found. Run Phase 21K first.")

    with evidence_file.open(encoding="utf-8-sig", newline="") as f:
        old_evidence = list(csv.DictReader(f))
    with audit_file.open(encoding="utf-8-sig", newline="") as f:
        old_audit = list(csv.DictReader(f))

    pmids = sorted({r.get("PMID", "").strip() for r in old_audit if r.get("PMID")})
    articles, evidence = [], []
    print("=" * 68)
    print("AMR-LITMAP PHASE 21L — PMC FULL-TEXT RETRIEVAL + RE-ADJUDICATION")
    print("=" * 68)
    print(f"Articles queued: {len(pmids)}")

    for i, pmid in enumerate(pmids, 1):
        print(f"[{i}/{len(pmids)}] PMID {pmid}")
        title, pmcid, doi, text, source = "", "", "", "", "abstract_only"
        status = "ABSTRACT_ONLY_NO_PMCID"
        try:
            rec = get_record(pmid)
            title = clean_markup(rec.get("title", ""))
            pmcid = rec.get("pmcid", "") or ""
            doi = rec.get("doi", "") or ""
            abstract = clean_markup(rec.get("abstractText", ""))
            if pmcid:
                try:
                    full = get_fulltext_by_pmcid(pmcid)
                    if full:
                        text, source, status = full, "Europe_PMC_fullTextXML_by_PMCID", "FULL_TEXT_RETRIEVED"
                except Exception as ex:
                    status = f"PMC_FULLTEXT_ERROR_{type(ex).__name__}"
            if not text and abstract:
                text, source = abstract, "Europe_PMC_abstract_only"
                if not pmcid:
                    status = "ABSTRACT_ONLY_NO_PMCID"
                else:
                    status = "ABSTRACT_ONLY_FULLTEXT_UNAVAILABLE"
            if text:
                sentences = split_sentences(text)
                for sent in sentences:
                    sp_hits = hits(sent, SPECIES)
                    gene_hits = hits(sent, GENES)
                    for sp in sp_hits:
                        for gene in gene_hits:
                            ev_status, assay, isolate, producer, neg = classify(sent, sp, gene)
                            evidence.append({
                                "PMID": pmid, "PMCID": pmcid, "DOI": doi, "title": title,
                                "species": sp, "gene": gene, "adjudication": ev_status,
                                "direct_assay_cue": assay, "isolate_link_cue": isolate,
                                "producer_wording": producer, "possible_negation": neg,
                                "evidence_text": sent[:2500], "source": source,
                                "full_text_status": status
                            })
            articles.append({
                "PMID": pmid, "PMCID": pmcid, "DOI": doi, "title": title,
                "retrieval_status": status, "source": source,
                "characters_screened": len(text)
            })
        except Exception as ex:
            articles.append({
                "PMID": pmid, "PMCID": pmcid, "DOI": doi, "title": title,
                "retrieval_status": f"ERROR_{type(ex).__name__}: {ex}",
                "source": source, "characters_screened": 0
            })
        time.sleep(0.35)

    def write_csv(name, rows, fields):
        path = OUT / name
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        return path

    article_path = write_csv(
        "phase21L_article_fulltext_audit.csv", articles,
        ["PMID", "PMCID", "DOI", "title", "retrieval_status", "source", "characters_screened"]
    )
    evidence_fields = [
        "PMID", "PMCID", "DOI", "title", "species", "gene", "adjudication",
        "direct_assay_cue", "isolate_link_cue", "producer_wording",
        "possible_negation", "evidence_text", "source", "full_text_status"
    ]
    evidence_path = write_csv("phase21L_re_adjudicated_evidence.csv", evidence, evidence_fields)

    counts = {}
    for row in evidence:
        counts[row["adjudication"]] = counts.get(row["adjudication"], 0) + 1

    summary = {
        "phase": "21L",
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "articles_queued": len(pmids),
        "full_text_retrieved": sum(1 for a in articles if a["retrieval_status"] == "FULL_TEXT_RETRIEVED"),
        "abstract_only_or_unavailable": sum(1 for a in articles if "ABSTRACT_ONLY" in a["retrieval_status"]),
        "evidence_records": len(evidence),
        "adjudication_counts": counts,
        "validated_network_edges": 0,
        "interpretation": (
            "Automated screening labels candidates only. A gene producer label such as "
            "OXA-48-producing K. pneumoniae does not alone prove that a particular "
            "isolate was tested by PCR/WGS for the gene. Inspect full methods, isolate "
            "tables, genomic results and supplementary files before validation."
        ),
        "outputs": [str(article_path), str(evidence_path)]
    }
    summary_path = OUT / "phase21L_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\nPHASE 21L COMPLETE")
    print(f"Articles queued: {len(pmids)}")
    print(f"Full texts retrieved: {summary['full_text_retrieved']}")
    print(f"Evidence records: {len(evidence)}")
    for k, v in sorted(counts.items()):
        print(f"{k}: {v}")
    print("\nSaved:")
    print(article_path)
    print(evidence_path)
    print(summary_path)
    print("\nNo edge has been automatically declared biologically validated.")

if __name__ == "__main__":
    main()
