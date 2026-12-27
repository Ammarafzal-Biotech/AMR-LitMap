
def deduplicate_references(refs):
    unique = {ref['id']: ref for ref in refs}.values()
    return list(unique)

print("Deduplication logic initialized.")
