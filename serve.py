#!/usr/bin/env python3
"""
FinOps Report Local Proxy Server
---------------------------------
Serves the HTML report and proxies GraphQL requests to Tenable Cloud Security,
bypassing browser CORS restrictions.

Usage:
    python3 serve.py                          # defaults: port 8080, opens browser
    python3 serve.py --port 9090              # custom port
    python3 serve.py --token YOUR_API_KEY     # pre-configure token (skip auth screen)
    python3 serve.py --endpoint https://...   # custom TCS endpoint

Then open http://localhost:8080 in your browser.
"""

import argparse
import json
import os
import sys
import threading
import webbrowser
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

# --- Global state ---
CONFIG = {
    "token": "",
    "endpoint": "https://app.tenable.com/api/graph"
}

REPORT_DIR = os.path.dirname(os.path.abspath(__file__))


class ProxyHandler(SimpleHTTPRequestHandler):
    """Serves static files from REPORT_DIR and proxies /api/* to TCS."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=REPORT_DIR, **kwargs)

    # Silence per-request logging unless error
    def log_message(self, fmt, *args):
        status = args[1] if len(args) > 1 else ""
        if str(status).startswith(("4", "5")):
            super().log_message(fmt, *args)

    def do_GET(self):
        # Serve index
        if self.path == "/" or self.path == "":
            self.path = "/finops-report.html"
        super().do_GET()

    def do_POST(self):
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len)

        if self.path == "/api/configure":
            self._handle_configure(body)
        elif self.path == "/api/graph":
            self._handle_proxy(body)
        else:
            self._respond(404, {"error": "Not found"})

    def _handle_configure(self, body):
        """Receive token + endpoint from the browser auth form."""
        try:
            data = json.loads(body)
            CONFIG["token"] = data.get("token", "")
            CONFIG["endpoint"] = data.get("endpoint", CONFIG["endpoint"])
            print(f"[proxy] Configured for endpoint: {CONFIG['endpoint']}")
            self._respond(200, {"ok": True})
        except Exception as e:
            self._respond(400, {"error": str(e)})

    def _handle_proxy(self, body):
        """Forward GraphQL request to TCS with the stored bearer token."""
        if not CONFIG["token"]:
            self._respond(401, {"error": "No token configured. Use the auth form first."})
            return

        try:
            req = Request(
                CONFIG["endpoint"],
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {CONFIG['token']}",
                },
                method="POST",
            )
            with urlopen(req, timeout=30) as resp:
                resp_body = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(resp_body)
        except HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            print(f"[proxy] TCS API error {e.code}: {err_body[:200]}")
            self._respond(e.code, {"error": f"TCS API returned {e.code}", "detail": err_body[:500]})
        except URLError as e:
            print(f"[proxy] Connection error: {e.reason}")
            self._respond(502, {"error": f"Cannot reach TCS API: {e.reason}"})
        except Exception as e:
            print(f"[proxy] Unexpected error: {e}")
            self._respond(500, {"error": str(e)})

    def _respond(self, status, data):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def main():
    parser = argparse.ArgumentParser(description="FinOps Report Proxy Server")
    parser.add_argument("--port", type=int, default=8080, help="Port to listen on (default: 8080)")
    parser.add_argument("--token", type=str, default="", help="Pre-configure bearer token (skips auth screen)")
    parser.add_argument("--endpoint", type=str, default="https://app.tenable.com/api/graph", help="TCS GraphQL endpoint")
    parser.add_argument("--no-browser", action="store_true", help="Don't auto-open browser")
    args = parser.parse_args()

    CONFIG["endpoint"] = args.endpoint
    if args.token:
        CONFIG["token"] = args.token
        print(f"[proxy] Token pre-configured via CLI")

    server = HTTPServer(("127.0.0.1", args.port), ProxyHandler)
    url = f"http://localhost:{args.port}"
    print(f"\n  FinOps Report Server running at: {url}\n")

    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[proxy] Shutting down.")
        server.shutdown()


if __name__ == "__main__":
    main()
