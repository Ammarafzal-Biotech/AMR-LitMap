from Bio import SeqIO
from pathlib import Path

folder = Path(r"D:\AMR-LitMap\data\exports\phase23")

for path in sorted(folder.glob("CP01152*.gb")):
    print("\n================================")
    print("FILE:", path.name)
    print("SIZE:", path.stat().st_size)

    try:
        records = list(SeqIO.parse(str(path), "genbank"))
        print("RECORDS:", len(records))

        for record in records:
            print("ACCESSION:", record.id)
            print("SEQUENCE LENGTH:", len(record.seq))
            print("FEATURE TYPES:")

            from collections import Counter
            print(Counter(f.type for f in record.features))
            print("CDS COUNT:", sum(f.type == "CDS" for f in record.features))

    except Exception as e:
        print("PARSING ERROR:", repr(e))
