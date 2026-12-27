from pathlib import Path
from Bio import SeqIO
from Bio.SeqRecord import SeqRecord
from Bio.Seq import Seq

base = Path(r"D:\AMR-LitMap")
src = base / "data\exports\phase23"
out = base / "data\exports\phase24"

proteins = []

for gb in sorted(src.glob("CP01152*.gb")):
    with open(gb, encoding="utf-8-sig") as f:
        for record in SeqIO.parse(f, "genbank"):
            for feature in record.features:
                if feature.type != "CDS":
                    continue

                translation = feature.qualifiers.get("translation", [""])[0]
                if not translation:
                    continue

                locus = feature.qualifiers.get("locus_tag", ["unknown"])[0]
                pid = feature.qualifiers.get("protein_id", [locus])[0]
                product = feature.qualifiers.get("product", ["unknown"])[0]

                proteins.append(SeqRecord(
                    Seq(translation),
                    id=f"{record.id}_{pid}",
                    description=f"{locus} {product}"
                ))

fasta = out / "AMR_All_Proteins.faa"
SeqIO.write(proteins, fasta, "fasta")

print("===== LOCAL PROTEOME COMPLETE =====")
print("Total proteins:", len(proteins))
print("Total amino acids:", sum(len(p.seq) for p in proteins))
print("Saved:", fasta)
