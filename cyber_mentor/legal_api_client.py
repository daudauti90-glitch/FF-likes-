#!/usr/bin/env python3
"""Legal API client template for Termux/mobile usage.

Usage:
  python cyber_mentor/legal_api_client.py \
      --base-url https://your-api.example.com \
      --endpoint /health
"""

from __future__ import annotations

import argparse
import json
import time
from urllib import error, request


def call_api(url: str, token: str | None = None, timeout: int = 10) -> tuple[int, str]:
    headers = {"Accept": "application/json", "User-Agent": "termux-legal-client/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = request.Request(url, headers=headers, method="GET")

    try:
        with request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return resp.getcode(), body
    except error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except error.URLError as e:
        return 0, f"Network error: {e}"


def pretty_print_body(body: str) -> None:
    try:
        parsed = json.loads(body)
        print(json.dumps(parsed, indent=2, ensure_ascii=False))
    except json.JSONDecodeError:
        print(body)


def main():
    parser = argparse.ArgumentParser(description="Legal API client template (defensive and authorized use only)")
    parser.add_argument("--base-url", required=True, help="Base URL, e.g. https://your-api.example.com")
    parser.add_argument("--endpoint", default="/health", help="Endpoint path, default: /health")
    parser.add_argument("--token", default=None, help="Bearer token (only if authorized)")
    parser.add_argument("--retries", type=int, default=2, help="Retry attempts on network failure")
    parser.add_argument("--timeout", type=int, default=10, help="Request timeout in seconds")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    endpoint = "/" + args.endpoint.lstrip("/")
    url = base + endpoint

    print(f"Requesting: {url}")
    last_status, last_body = 0, ""
    for attempt in range(args.retries + 1):
        status, body = call_api(url, token=args.token, timeout=args.timeout)
        last_status, last_body = status, body
        if status != 0:
            break
        if attempt < args.retries:
            wait = 2 ** attempt
            print(f"Retrying after {wait}s...")
            time.sleep(wait)

    print(f"HTTP status: {last_status}")
    pretty_print_body(last_body)


if __name__ == "__main__":
    main()
