from pathlib import Path
import csv, json, re, time, sys
from datetime import datetime, timezone
import requests
import xml.etree.ElementTree as ET

BASE = Path(r"D:\AMR-LitMap")
PRIORITY = BASE / "data\exports\phase21M_priority_audit\phase21M_species_gene_priority.csv"
OUT = BASE / "data\exports\phase21N_repository_recovery"
XML_DIR = OUT / "fulltext_xml"
XML_DIR.mkdir(parents=True, exist_ok=True)

if not PRIORITY.exists():
    raise SystemExit(f"Missing Phase 21M file: {PRIORITY}")

with PRIORITY.open(encoding="utf-8-sig", newline="") as f:
    pairs = list(csv.DictReader(f))

# PMID list is gathered from each pair; retain mapping to species/gene.
pmid_map = {}
for row in pairs:
    for pmid in re.split(r"[;,| ]+", row.get("PMIDs", "").strip()):
        if pmid.isdigit():
            pmid_map.setdefault(pmid, []).append({
                "species": row.get("species", ""),
                "gene": row.get("gene", ""),
                "priority": row.get("priority", "")
            })

session = requests.Session()
session.headers.update({
    "User-Agent": "AMR-LitMap/0.1 (literature evidence audit; contact: local-user)"
})

def get_json(url, params=None):
    r = session.get(url, params=params, timeout=35)
    r.raise_for_status()
    return r.json()

def clean_text(value):
    return re.sub(r"\s+", " ", value or "").strip()

article_rows = []
supp_rows = []
retrieval_errors = []

print(f"Unique PMIDs queued: {len(pmid_map)}")
for idx, (pmid, associations) in enumerate(sorted(pmid_map.items()), 1):
    print(f"[{idx}/{len(pmid_map)}] PMID {pmid}")
    row = {
        "PMID": pmid,
        "species_gene_candidates": "; ".join(
            f"{x['species']} | {x['gene']} | {x['priority']}" for x in associations
        ),
        "PMCID": "",
        "title": "",
        "journal": "",
        "pub_year": "",
        "doi": "",
        "europe_pmc_record_found": False,
        "open_access": False,
        "fulltext_xml_downloaded": False,
        "repository_fulltext_url": "",
        "source_status": "LOOKUP_PENDING",
        "manual_validation_required": True
    }

    try:
        data = get_json(
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
            {"query": f"EXT_ID:{pmid} AND SRC:MED", "format": "json", "resultType": "core", "pageSize": 5}
        )
        results = data.get("resultList", {}).get("result", [])
        if not results:
            # Broader PMID search fallback
            data = get_json(
                "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                {"query": f"EXT_ID:{pmid}", "format": "json", "resultType": "core", "pageSize": 5}
            )
            results = data.get("resultList", {}).get("result", [])

        if results:
            rec = results[0]
            row["europe_pmc_record_found"] = True
            row["title"] = clean_text(rec.get("title"))
            row["journal"] = clean_text(rec.get("journalTitle"))
            row["pub_year"] = rec.get("pubYear", "")
            row["doi"] = rec.get("doi", "")
            row["PMCID"] = rec.get("pmcid", "") or ""
            row["open_access"] = str(rec.get("isOpenAccess", "N")).upper() == "Y"

            urls = []
            for item in rec.get("fullTextUrlList", {}).get("fullTextUrl", []) or []:
                u = item.get("url", "")
                if u:
                    urls.append(u)
            row["repository_fulltext_url"] = ";".join(urls)

            pmcid = row["PMCID"]
            if pmcid:
                xml_url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
                try:
                    resp = session.get(xml_url, timeout=45)
                    if resp.status_code == 200 and "<" in resp.text[:1000]:
                        xml_path = XML_DIR / f"{pmcid}.xml"
                        xml_path.write_text(resp.text, encoding="utf-8")
                        row["fulltext_xml_downloaded"] = True
                        row["source_status"] = "FULLTEXT_XML_RETRIEVED"
                        try:
                            root = ET.fromstring(resp.text)
                            for el in root.iter():
                                tag = el.tag.split("}")[-1].lower()
                                if tag in {"supplementary-material", "media"}:
                                    href = ""
                                    for k, v in el.attrib.items():
                                        if k.lower().endswith("href"):
                                            href = v
                                    label = clean_text(" ".join(el.itertext()))[:400]
                                    if href:
                                        supp_rows.append({
                                            "PMID": pmid, "PMCID": pmcid,
                                            "supplementary_reference": href,
                                            "label_or_caption": label,
                                            "download_status": "LINK_DISCOVERED_NOT_YET_DOWNLOADED"
                                        })
                        except Exception as ex:
                            retrieval_errors.append({"PMID": pmid, "stage": "XML_PARSE", "error": str(ex)})
                    else:
                        row["source_status"] = f"PMC_XML_HTTP_{resp.status_code}"
                except Exception as ex:
                    row["source_status"] = "PMC_XML_REQUEST_FAILED"
                    retrieval_errors.append({"PMID": pmid, "stage": "PMC_XML", "error": str(ex)})
            else:
                row["source_status"] = "METADATA_ONLY_NO_PMCID"
        else:
            row["source_status"] = "NO_EUROPE_PMC_RECORD"
    except Exception as ex:
        row["source_status"] = "EUROPE_PMC_LOOKUP_FAILED"
        retrieval_errors.append({"PMID": pmid, "stage": "EUROPE_PMC", "error": str(ex)})

    article_rows.append(row)
    time.sleep(0.25)

def save_csv(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

article_csv = OUT / "phase21N_repository_article_audit.csv"
save_csv(article_csv, article_rows, list(article_rows[0].keys()) if article_rows else ["PMID"])
supp_csv = OUT / "phase21N_supplementary_links.csv"
save_csv(supp_csv, supp_rows, ["PMID", "PMCID", "supplementary_reference", "label_or_caption", "download_status"])
error_csv = OUT / "phase21N_retrieval_errors.csv"
save_csv(error_csv, retrieval_errors, ["PMID", "stage", "error"])

status_counts = {}
for r in article_rows:
    status_counts[r["source_status"]] = status_counts.get(r["source_status"],  0) + 1

summary = {
    "phase": "21N",
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "candidate_pairs": len(pairs),
    "unique_PMIDs": len(pmid_map),
    "articles_checked": len(article_rows),
    "fulltext_xml_downloaded": sum(bool(x["fulltext_xml_downloaded"]) for x in article_rows),
    "supplementary_links_discovered": len(supp_rows),
    "source_status_counts": status_counts,
    "errors": len(retrieval_errors),
    "validated_biological_edges": 0,
    "warning": "Repository retrieval is not biological validation. Confirm isolate-linked gene results in article methods/results and supplementary data before promoting any edge.",
    "outputs": [str(article_csv), str(supp_csv), str(error_csv), str(XML_DIR)]
}
(OUT / "phase21N_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

print("\n" + "=" * 60)
print("PHASE 21N COMPLETE — OPEN REPOSITORY RECOVERY")
print("=" * 60)
print(f"Candidate pairs: {len(pairs)}")
print(f"Unique PMIDs checked: {len(pmid_map)}")
print(f"Full-text XML retrieved: {summary['fulltext_xml_downloaded']}")
print(f"Supplementary links discovered: {len(supp_rows)}")
print(f"Retrieval errors: {len(retrieval_errors)}")
print("\nStatus counts:")
for k, v in status_counts.items():
    print(f"  {k}: {v}")
print("\nSaved:")
for x in summary["outputs"]:
    print(x)
print("\nNo biological edge was automatically marked validated.")
