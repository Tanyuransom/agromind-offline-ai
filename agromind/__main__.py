"""CLI entrypoint for `python -m agromind` (Local Offline API Server)."""

from __future__ import annotations

import argparse
import webbrowser

from agromind.api.server import create_agromind_server


def main() -> int:
    ap = argparse.ArgumentParser(description="AgroMind Local AI — 100% Offline E-Agriculture Local API")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--open-browser", action="store_true")
    args = ap.parse_args()

    httpd = create_agromind_server(host=args.host, port=args.port)
    url = f"http://{args.host}:{args.port}"
    print(f"AgroMind Local AI (100% Offline) running at {url}  |  OpenAPI spec: {url}/openapi.json")
    if args.open_browser:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down AgroMind Local AI.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
