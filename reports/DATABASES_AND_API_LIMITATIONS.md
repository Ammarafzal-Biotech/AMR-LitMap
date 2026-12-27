# Databases and API limitations

## Live in the browser (CORS-enabled)

| Source | Endpoint | Returns | Limits |
|---|---|---|---|
| NCBI Gene | eutils esearch/esummary (db=gene) | UID, symbol, description, organism, link | NCBI rate limits; sequential calls and retries used |
| NCBI Protein | eutils esearch/esummary (db=protein) | accession.version, title, organism, length, link | same |
| PubMed | eutils esearch/esummary + efetch XML | PMID, title, authors, journal, date, DOI/link where present, abstract for up to 3 IDs | abstracts only for the first 3 IDs; no full text |
| UniProt | rest.uniprot.org/uniprotkb/search | accession, name, organism, gene, function, length, review status | pagination/size capped per request |

Europe PMC's public REST service does not return Access-Control-Allow-Origin, so the browser cannot call it directly. proxy_epmc.py adds the CORS header and is tested (25 records, abstracts, ACAO *). It is not enabled in the static build because GitHub Pages cannot run a server; set EPMC_PROXY to a hosted HTTPS copy to activate it.

## Reference-only (not live search)

| Resource | Why not live | Use |
|---|---|---|
| CARD | No public browser API in this project | Official website/downloads; record version and retrieval date when using |
| NCBI AMRFinderPlus | No public browser API | Official tool/downloads; record the database version with each run |
| NCBI Gene/Protein record pages | Linked for annotation review | Open the source record |

## General limitations

- No API keys are used or stored; all services are key-free or access-controlled by NCBI's soft rate limits.
- No credentials are exposed in HTML or JavaScript.
- Results are snapshots; counts change with the databases and page size (8 per query, 5 per page).
- A zero-result state means no records were returned by that query, not that the term is absent from the world.
- Local self-hits and paralog hits are not curated reference matches.
- The embedded dataset has no sequence strings, so genome filtering is by ID/locus/annotation.


## Public deployment note (2026-12-27)

GitHub Pages is static and cannot run proxy_epmc.py. No public HTTPS proxy endpoint is configured for this project, so the live site reports Europe PMC as unavailable rather than pretending the integration is live. The local proxy is for development only:

    python proxy_epmc.py --port 8765
    # then append ?epmc=http://127.0.0.1:8765 while developing locally

Do not use localhost as a public API endpoint. A production deployment would need a hosted HTTPS CORS proxy that only forwards Europe PMC search queries, with no secrets in the frontend.
