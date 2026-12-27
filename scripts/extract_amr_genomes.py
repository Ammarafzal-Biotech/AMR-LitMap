from pathlib import Path
from Bio import SeqIO
import csv

base = Path(r"D:\AMR-LitMap")
source = base / "data" / "exports" / "phase23"
out = base / "data" / "exports" / "phase24"

out.mkdir(parents=True, exist_ok=True)

all_cds = []
candidates = []

keywords = [
    "methicillin resistance",
    "beta-lactamase",
    "penicillin-binding protein",
    "mecA",
    "mecB",
    "multidrug resistance",
    "tetracycline resistance",
    "erythromycin resistance",
    "vancomycin resistance",
    "efflux"
]

for gb in sorted(source.glob("CP01152*.gb")):

    print(f"\nProcessing: {gb.name}")

    with open(gb, "r", encoding="utf-8-sig") as handle:
        records = list(SeqIO.parse(handle, "genbank"))

    print("Records:", len(records))

    for record in records:
        print("Accession:", record.id)
        print("Genome length:", len(record.seq))

        for feature in record.features:

            if feature.type != "CDS":
                continue

            q = feature.qualifiers

            product = q.get("product", [""])[0]
            locus = q.get("locus_tag", [""])[0]
            protein_id = q.get("protein_id", [""])[0]
            translation = q.get("translation", [""])[0]

            start = int(feature.location.start) + 1
            end = int(feature.location.end)
            strand = feature.location.strand

            row = {
                "Genome": record.id,
                "Product": product,
                "LocusTag": locus,
                "ProteinID": protein_id,
                "Start": start,
                "End": end,
                "Strand": strand,
                "ProteinLength": len(translation),
                "Translation": translation
            }

            all_cds.append(row)

            text = product.lower()

            if any(k.lower() in text for k in keywords):
                candidates.append(row)

def save_csv(path, data):
    fields = list(data[0].keys()) if data else [
        "Genome", "Product", "LocusTag", "ProteinID",
        "Start", "End", "Strand", "ProteinLength", "Translation"
    ]

    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(data)

save_csv(out / "AMR_All_CDS_Annotation.csv", all_cds)
save_csv(out / "AMR_Candidate_Extraction.csv", candidates)

print("\n========== EXTRACTION COMPLETE ==========")
print("Total CDS:", len(all_cds))
print("AMR candidates:", len(candidates))
print("All CDS:", out / "AMR_All_CDS_Annotation.csv")
print("Candidates:", out / "AMR_Candidate_Extraction.csv")
