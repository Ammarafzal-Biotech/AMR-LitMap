from pathlib import Path
from Bio import SeqIO
from Bio.SeqRecord import SeqRecord

root = Path(r"D:\AMR-LitMap")
source_dir = root / "data" / "exports" / "phase23"
out_dir = root / "data" / "exports" / "phase24"
out_dir.mkdir(parents=True, exist_ok=True)
files = [source_dir / "CP011526.1.gb", source_dir / "CP011527.1.gb"]

records = []
for path in files:
    if not path.exists():
        raise FileNotFoundError(f"Missing GenBank input: {path}")
    for record in SeqIO.parse(path.open("r", encoding="utf-8-sig"), "genbank"):
        for feature in record.features:
            if feature.type != "CDS":
                continue
            translation = feature.qualifiers.get("translation", [""])[0].replace(" ", "")
            if not translation:
                continue
            protein_id = feature.qualifiers.get("protein_id", [""])[0]
            locus = feature.qualifiers.get("locus_tag", ["unknown"])[0]
            product = feature.qualifiers.get("product", ["hypothetical protein"])[0]
            if not protein_id:
                protein_id = locus
            records.append(SeqRecord(
                seq=__import__("Bio.Seq", fromlist=["Seq"]).Seq(translation),
                id=protein_id,
                description=f"{locus} {product}"
            ))

out = out_dir / "DSM20231_proteins.fasta"
SeqIO.write(records, out, "fasta")
print(f"Complete proteome FASTA created: {out}")
print(f"Translated CDS proteins: {len(records)}")
if len(records) != 2734:
    print("WARNING: Expected 2,734 proteins based on the earlier extraction checkpoint. Verify the GenBank inputs.")
