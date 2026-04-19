#!/usr/bin/env python3
"""Simple defensive bot-attack detector for access logs.

Usage:
  python cyber_mentor/bot_attack_detector.py --log access.log --threshold 120
"""

from __future__ import annotations

import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path

LOG_RE = re.compile(
    r'(?P<ip>\S+)\s+\S+\s+\S+\s+\[[^\]]+\]\s+"(?P<method>\S+)\s+(?P<path>\S+)\s+[^\"]+"\s+(?P<status>\d{3})\s+\S+'
)


def parse_line(line: str):
    m = LOG_RE.search(line)
    if not m:
        return None
    return m.group("ip"), m.group("method"), m.group("path"), int(m.group("status"))


def analyze_log(log_file: Path, threshold: int = 120):
    ip_hits = Counter()
    ip_failures = Counter()
    endpoint_hits = Counter()
    ip_endpoint = defaultdict(Counter)

    for line in log_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        parsed = parse_line(line)
        if not parsed:
            continue
        ip, _method, path, status = parsed
        ip_hits[ip] += 1
        endpoint_hits[path] += 1
        ip_endpoint[ip][path] += 1
        if status in {401, 403, 429}:
            ip_failures[ip] += 1

    suspects = [ip for ip, count in ip_hits.items() if count >= threshold]
    suspects.sort(key=lambda x: ip_hits[x], reverse=True)

    return {
        "total_ips": len(ip_hits),
        "top_ips": ip_hits.most_common(10),
        "top_endpoints": endpoint_hits.most_common(10),
        "suspects": [
            {
                "ip": ip,
                "requests": ip_hits[ip],
                "failures_401_403_429": ip_failures[ip],
                "top_paths": ip_endpoint[ip].most_common(5),
            }
            for ip in suspects
        ],
    }


def print_report(report: dict, threshold: int):
    print("=== Bot Attack Detection Report ===")
    print(f"Unique IPs: {report['total_ips']}")
    print("\nTop IPs:")
    for ip, count in report["top_ips"]:
        print(f"- {ip}: {count} requests")

    print("\nTop Endpoints:")
    for path, count in report["top_endpoints"]:
        print(f"- {path}: {count} hits")

    print(f"\nSuspected bot IPs (threshold >= {threshold} requests):")
    if not report["suspects"]:
        print("- No strong suspects found.")
        return

    for item in report["suspects"]:
        print(
            f"- {item['ip']} | req={item['requests']} | suspicious_status={item['failures_401_403_429']}"
        )
        for path, hits in item["top_paths"]:
            print(f"    · {path}: {hits}")


def main():
    parser = argparse.ArgumentParser(description="Detect high-volume bot-like traffic from access logs")
    parser.add_argument("--log", required=True, help="Path to access log file")
    parser.add_argument("--threshold", type=int, default=120, help="Requests/IP threshold")
    args = parser.parse_args()

    log_file = Path(args.log)
    if not log_file.exists():
        raise SystemExit(f"Log file not found: {log_file}")

    report = analyze_log(log_file, args.threshold)
    print_report(report, args.threshold)


if __name__ == "__main__":
    main()
