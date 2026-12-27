#!/usr/bin/env python3
"""Local CORS proxy for Europe PMC REST.

Europe PMC's web service does not return Access-Control-Allow-Origin, so a browser
cannot call it directly. This tiny stdlib proxy adds the CORS header and forwards
a query, so the portal can call http://127.0.0.1:8765/epmc?<urlencoded query>.

Usage:
    python proxy_epmc.py --port 8765

Then set, in index.html:
    const EPMC_PROXY = "http://127.0.0.1:8765/epmc?";
For deployment, run the same script behind any HTTPS host (or port it to a
serverless function) and use that HTTPS URL. Do not expose a public open proxy
that forwards arbitrary URLs; this script only forwards /epmc search queries.

Response shape matches Europe PMC's search JSON (resultList.result array).
"""
import argparse
import json
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

EPMCI = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Accept")
        self.send_header("Cache-Control", "no-store")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/epmc":
            body = json.dumps({"error": "use /epmc?query=..."}).encode()
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self._cors()
            self.end_headers()
            self.wfile.write(body)
            return

        params = urllib.parse.parse_qs(parsed.query)
        query = params.get("query", [""])[0]
        if not query.strip():
            body = json.dumps({"error": "missing query"}).encode()
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self._cors()
            self.end_headers()
            self.wfile.write(body)
            return

        target = EPMCI + "?" + urllib.parse.urlencode({
            "query": query,
            "format": "json",
            "pageSize": "25",
            "resultType": "core",
        })
        try:
            req = urllib.request.Request(target, headers={"User-Agent": "AMR-LitMap-EPMC-Proxy/1.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                payload = r.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
        except urllib.error.HTTPError as e:
            payload = json.dumps({"error": f"upstream HTTP {e.code}"}).encode()
            self.send_response(e.code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
        except Exception as e:
            payload = json.dumps({"error": str(e)}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self._cors()
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        return


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    print(f"Europe PMC proxy on http://127.0.0.1:{args.port}/epmc?query=<term>")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
