import os
import requests

print("Testing Boltzmann API connection...")

api_key = os.environ.get("BOLTZMANN_API_KEY", "")
if not api_key:
    raise SystemExit("BOLTZMANN_API_KEY is not set; refusing to run without a key")

headers = {
    "x-api-key": api_key,
    "Content-Type": "application/json"
}

url = "https://nodeapis.boltzmann.co/api/apiLibraryExpSubmit3"

try:
    response = requests.get(url, headers=headers, timeout=20)
    print("HTTP Status:", response.status_code)
    print("Response:", response.text[:1000])

except requests.exceptions.RequestException as e:
    print("Connection error:", str(e))
