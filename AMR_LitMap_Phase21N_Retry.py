from pathlib import Path
import csv, json, time, re
from datetime import datetime, timezone
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = Path(r"D:\AMR-LitMap\data\exports\phase21N_repository_recovery")
AUDIT = BASE / "phase21N_repository_article_audit.csv"
XML_DIR = BASE / "fulltext_xml"
OUT = BASE / "phase21N_retry"
XML_DIR.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

if not AUDIT.exists():
    raise SystemExit(f"Missing audit file: {AUDIT}")

with AUDIT.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

session = requests.Session()
retry = Retry(
    total=5, connect=5, read=5, status=5,
    backoff_factor=2,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"]
)
session.mount("https://", HTTPAdapter(max_retries=retry))
session.headers.update({"User-Agent": "AMR-LitMap/0.2 (open-access research audit)"})

def save(path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")

results = []
for i, row in enumerate(rows, 1):
    pmid = (row.get("PMID") or "").strip()
    pmcid = (row.get("PMCID") or "").strip()
    status = (row.get("source_status") or "").strip()
    result = {"PMID": pmid, "PMCID": pmcid, "previous_status": status,
              "retry_status": "NOT_NEEDED", "saved_xml": ""}
    if not pmcid:
        result["retry_status"] = "NO_PMCID_NOT_OPEN_FULLTEXT_IN_PMC"
        results.append(result)
        continue

    # Retry Europe PMC fullTextXML, then NCBI BioC as an alternate representation.
    urls = [
        (f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML",
         "EUROPE_PMC_XML"),
        (f"https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/{pmcid}/unicode",
         "NCBI_BIOC_XML")
    ]
    success = False
    for url, source in urls:
        try:
            r = session.get(url, timeout=60)
            if r.status_code == 200 and len(r.content) > 500 and b"<" in r.content[:500]:
                target = XML_DIR / f"{pmcid}_{source.lower()}.xml"
                target.write_bytes(r.content)
                result["retry_status"] = f"RETRIEVED_{source}"
                result["saved_xml"] = str(target)
                success = True
                break
            result["last_http_status"] = r.status_code
        except Exception as e:
            result["last_error"] = str(e)[:500]
    if not success and result["retry_status"] == "NOT_NEEDED":
        result["retry_status"] = "RETRY_FAILED_CHECK_LATER"
    results.append(result)
    print(f"[{i}/{len(rows)}] PMID {pmid}: {result['retry_status']}")

out_csv = OUT / "phase21N_retry_audit.csv"
with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
    fields = sorted({k for x in results for k in x})
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(results)

summary = {
    "phase": "21N_retry",
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "articles": len(results),
    "xml_retrieved": sum(x["retry_status"].startswith("RETRIEVED_") for x in results),
    "no_pmcid": sum(x["retry_status"] == "NO_PMCID_NOT_OPEN_FULLTEXT_IN_PMC" for x in results),
    "retry_failed": sum(x["retry_status"] == "RETRY_FAILED_CHECK_LATER" for x in results),
    "audit_csv": str(out_csv),
    "important": "A missing PMCID means this PMC full-text route is unavailable; it does not prove the article has no full text anywhere. A retrieved XML file is source material, not biological validation."
}
save(OUT / "phase21N_retry_summary.json", summary)

print("\nPHASE 21N RETRY COMPLETE")
print(json.dumps(summary, indent=2))
