"""Live Torch proxy check — the Phase 1 go/no-go.

Run from backend/ after pasting your Torch creds into .env:

    python -m app.scripts.check_proxy

Expected (residential gateway):
  * ROTATING: three different exit IPs (gateway rotates per request)
  * STICKY:   the same exit IP across three requests (one held session)
"""

from __future__ import annotations

import sys

from app.scraper.fetch import probe_exit_ip
from app.scraper.proxy import ProxyClient


def main() -> int:
    try:
        proxy = ProxyClient()
    except RuntimeError as e:
        print(f"X {e}")
        return 2

    print("ROTATING (expect 3 different IPs):")
    rotating_ips = []
    for i in range(3):
        with proxy.client() as c:           # no session id -> rotates
            ip = probe_exit_ip(c)
        rotating_ips.append(ip)
        print(f"  request {i + 1}: {ip}")

    sid = ProxyClient.new_session_id()
    print(f"\nSTICKY  session={sid} (expect the SAME IP 3 times):")
    sticky_ips = []
    for i in range(3):
        with proxy.client(sid) as c:        # fixed session id -> holds the IP
            ip = probe_exit_ip(c)
        sticky_ips.append(ip)
        print(f"  request {i + 1}: {ip}")

    rot_ok = len({ip for ip in rotating_ips if ip}) > 1
    stick_ok = len({ip for ip in sticky_ips if ip}) == 1 and all(sticky_ips)
    print(f"\nrotating distinct? {rot_ok}    sticky stable? {stick_ok}")
    if rot_ok and stick_ok:
        print("OK - proxy layer verified. You can crawl.")
        return 0
    print("Something's off - re-check creds and the sticky template in .env.")
    return 1


if __name__ == "__main__":
    sys.exit(main())