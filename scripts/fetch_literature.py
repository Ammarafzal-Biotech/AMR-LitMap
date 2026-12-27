
import requests
import time

def fetch_pubmed(query, retmax=10):
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    params = {"db": "pubmed", "term": query, "retmax": retmax, "retmode": "json"}
    response = requests.get(url, params=params)
    return response.json().get("esearchresult", {}).get("idlist", [])

print("PubMed fetcher script initialized.")
