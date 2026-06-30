"""Realistic seed data so the dashboard is populated before the live scrapers
are wired in. Idempotent: only runs when the findings table is empty.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import CrawlLog, Finding, ProxyHealth, Source, Watchlist, Webhook

UTC = timezone.utc
SOURCES = ["Exploit-DB", "AttackerKB", "PacketStorm"]
RISK_TYPES = [
    "RCE",
    "Privilege Escalation",
    "Auth Bypass",
    "SQL Injection",
    "Info Disclosure",
    "Deserialization",
    "Path Traversal",
    "DoS",
]

# (title, vendor, product, version_pattern, risk_type, severity, cve)
RAW_FINDINGS = [
    ("Apache Struts2 OGNL injection leading to unauthenticated RCE", "Apache", "Struts2", "< 2.5.33", "RCE", "critical", "CVE-2026-0411"),
    ("Fortinet FortiOS SSL-VPN heap overflow pre-auth RCE", "Fortinet", "FortiOS", "7.0.0 - 7.0.14", "RCE", "critical", "CVE-2026-0118"),
    ("Microsoft Exchange Server SSRF chained to privilege escalation", "Microsoft", "Exchange Server", "2019 CU13/CU14", "Privilege Escalation", "critical", "CVE-2026-2199"),
    ("Citrix NetScaler ADC memory disclosure (CitrixBleed-style)", "Citrix", "NetScaler ADC", "< 14.1-25.56", "Info Disclosure", "critical", "CVE-2026-0917"),
    ("Ivanti Connect Secure command injection via gateway", "Ivanti", "Connect Secure", "22.x < 22.7R2.4", "RCE", "critical", "CVE-2026-1330"),
    ("GitLab CE/EE account takeover via password reset poisoning", "GitLab", "GitLab CE/EE", "16.0 - 16.11.1", "Auth Bypass", "high", "CVE-2026-0455"),
    ("Atlassian Confluence template injection RCE", "Atlassian", "Confluence", "< 8.9.4", "RCE", "critical", "CVE-2026-2740"),
    ("VMware vCenter Server DCERPC heap overflow", "VMware", "vCenter Server", "8.0 < 8.0 U3e", "RCE", "critical", "CVE-2026-1099"),
    ("Progress MOVEit Transfer SQL injection data exfiltration", "Progress", "MOVEit Transfer", "< 2026.0.2", "SQL Injection", "critical", "CVE-2026-0288"),
    ("Jenkins arbitrary file read via CLI argument parser", "Jenkins", "Jenkins", "< 2.452.3", "Info Disclosure", "high", "CVE-2026-0710"),
    ("WordPress LiteSpeed Cache unauthenticated privilege escalation", "WordPress", "LiteSpeed Cache", "< 6.5.1", "Privilege Escalation", "high", "CVE-2026-1885"),
    ("Cisco IOS XE Web UI implant via privilege escalation", "Cisco", "IOS XE", "17.3 - 17.9", "Privilege Escalation", "critical", "CVE-2026-2055"),
    ("PaperCut NG/MF SSRF leading to authentication bypass", "PaperCut", "NG/MF", "< 23.0.7", "Auth Bypass", "high", "CVE-2026-0644"),
    ("Zimbra Collaboration XXE in calendar invite parser", "Zimbra", "Collaboration", "9.0 < 9.0 P39", "Info Disclosure", "high", "CVE-2026-1471"),
    ("Palo Alto PAN-OS GlobalProtect command injection", "Palo Alto", "PAN-OS", "11.1 < 11.1.3", "RCE", "critical", "CVE-2026-0099"),
    ("Adobe ColdFusion deserialization of untrusted data", "Adobe", "ColdFusion", "2023 < Update 9", "Deserialization", "critical", "CVE-2026-2310"),
    ("Oracle WebLogic Server T3 protocol RCE", "Oracle", "WebLogic Server", "12.2.1.4 / 14.1.1", "Deserialization", "critical", "CVE-2026-0507"),
    ("SonicWall SMA100 stack-based buffer overflow", "SonicWall", "SMA100", "< 10.2.1.14", "RCE", "high", "CVE-2026-1207"),
    ("Apache Tomcat request smuggling enabling cache poisoning", "Apache", "Tomcat", "9.0 - 11.0.1", "Info Disclosure", "medium", "CVE-2026-0833"),
    ("Grafana data source proxy path traversal", "Grafana", "Grafana", "< 11.1.4", "Path Traversal", "high", "CVE-2026-1602"),
    ("Juniper Junos OS J-Web PHP environment manipulation", "Juniper", "Junos OS", "< 23.4R1", "RCE", "high", "CVE-2026-0388"),
    ("Veeam Backup & Replication deserialization RCE", "Veeam", "Backup & Replication", "< 12.2", "Deserialization", "critical", "CVE-2026-2901"),
    ("Roundcube Webmail stored XSS to account takeover", "Roundcube", "Webmail", "< 1.6.8", "Auth Bypass", "medium", "CVE-2026-1144"),
    ("Elasticsearch unauthenticated cluster info disclosure", "Elastic", "Elasticsearch", "8.0 - 8.14.2", "Info Disclosure", "medium", "CVE-2026-0721"),
    ("F5 BIG-IP iControl REST authentication bypass", "F5", "BIG-IP", "16.1 < 16.1.5", "Auth Bypass", "critical", "CVE-2026-2488"),
    ("MikroTik RouterOS jailbreak via privilege escalation", "MikroTik", "RouterOS", "< 7.15.3", "Privilege Escalation", "high", "CVE-2026-0955"),
    ("PostgreSQL extension arbitrary code execution", "PostgreSQL", "PostgreSQL", "< 16.4", "RCE", "high", "CVE-2026-1019"),
    ("Nextcloud Server SSRF in federated sharing", "Nextcloud", "Server", "< 29.0.4", "Info Disclosure", "medium", "CVE-2026-0677"),
    ("Drupal core access bypass in JSON:API", "Drupal", "Core", "10.2 < 10.2.7", "Auth Bypass", "high", "CVE-2026-1356"),
    ("OpenSSH agent forwarding remote code execution", "OpenBSD", "OpenSSH", "8.5 - 9.7", "RCE", "critical", "CVE-2026-0061"),
    ("Sophos Firewall webadmin SQL injection", "Sophos", "Firewall", "< 21.0 MR1", "SQL Injection", "high", "CVE-2026-1740"),
    ("ManageEngine ADSelfService Plus auth bypass", "Zoho", "ADSelfService Plus", "< 6403", "Auth Bypass", "critical", "CVE-2026-2066"),
    ("Kibana prototype pollution leading to RCE", "Elastic", "Kibana", "8.0 - 8.13.4", "RCE", "high", "CVE-2026-0290"),
    ("QNAP QTS command injection in share manager", "QNAP", "QTS", "5.1.x < 5.1.8", "RCE", "high", "CVE-2026-1588"),
    ("Splunk Enterprise path traversal arbitrary file read", "Splunk", "Enterprise", "9.0 - 9.2.1", "Path Traversal", "medium", "CVE-2026-0844"),
    ("Joomla! core LDAP injection authentication bypass", "Joomla", "Core", "4.0 - 4.4.5", "Auth Bypass", "medium", "CVE-2026-1233"),
    ("Apache OFBiz screen rendering RCE", "Apache", "OFBiz", "< 18.12.14", "RCE", "critical", "CVE-2026-2511"),
    ("Redis Lua sandbox escape arbitrary command execution", "Redis", "Redis", "7.0 - 7.4.0", "RCE", "high", "CVE-2026-0533"),
    ("Cacti SNMP options command injection", "Cacti", "Cacti", "< 1.2.27", "RCE", "high", "CVE-2026-1490"),
    ("TP-Link Archer router LAN-side stack overflow", "TP-Link", "Archer", "AX21 < 1.1.9", "RCE", "medium", "CVE-2026-0708"),
    ("Apache Airflow DAG serialization RCE", "Apache", "Airflow", "2.7 - 2.9.2", "Deserialization", "high", "CVE-2026-2188"),
    ("WSO2 API Manager arbitrary file upload to RCE", "WSO2", "API Manager", "< 4.3.0", "RCE", "high", "CVE-2026-0961"),
]


def _slug(text: str) -> str:
    return "".join(c.lower() if c.isalnum() else "-" for c in text).strip("-")


def seed(db: Session) -> None:
    if db.scalar(select(Finding).limit(1)) is not None:
        return  # already seeded

    rng = random.Random(13)  # deterministic seed for reproducible demo data
    now = datetime.now(UTC)

    # ---- Sources -------------------------------------------------------- #
    source_rows = [
        Source(
            name="Exploit-DB",
            url="https://www.exploit-db.com",
            status="online",
            proxy_mode="per-request rotation",
            last_crawled_at=now - timedelta(minutes=6),
            records_found=14,
            total_records=1843,
            avg_latency_ms=2100,
            error_message=None,
        ),
        Source(
            name="AttackerKB",
            url="https://attackerkb.com",
            status="online",
            proxy_mode="per-request rotation",
            last_crawled_at=now - timedelta(minutes=6),
            records_found=9,
            total_records=987,
            avg_latency_ms=2680,
            error_message=None,
        ),
        Source(
            name="PacketStorm",
            url="https://packetstormsecurity.com",
            status="degraded",
            proxy_mode="sticky session",
            last_crawled_at=now - timedelta(minutes=24),
            records_found=4,
            total_records=1562,
            avg_latency_ms=4310,
            error_message="2 of 6 requests returned HTTP 429 — backed off and recovered on a fresh sticky session.",
        ),
    ]
    db.add_all(source_rows)

    # ---- Findings ------------------------------------------------------- #
    findings: list[Finding] = []
    for i, (title, vendor, product, ver, risk, sev, cve) in enumerate(RAW_FINDINGS):
        source = SOURCES[i % len(SOURCES)]
        # Spread discovery times over the last ~14 days, newest first.
        minutes_ago = int((i**1.55) * 47) + rng.randint(0, 40)
        published = now - timedelta(minutes=minutes_ago)
        # Discovered shortly after publication (the value prop: minutes, not hours).
        created = published + timedelta(minutes=rng.randint(2, 28))
        if created > now:
            created = now
        host = {
            "Exploit-DB": "www.exploit-db.com/exploits",
            "AttackerKB": "attackerkb.com/topics",
            "PacketStorm": "packetstormsecurity.com/files",
        }[source]
        findings.append(
            Finding(
                title=title,
                vendor=vendor,
                product=product,
                version_pattern=ver,
                risk_type=risk,
                severity=sev,
                source=source,
                source_url=f"https://{host}/{40219 + i}/{_slug(vendor + '-' + product)}",
                cve=cve if rng.random() > 0.12 else None,  # some are pre-CVE
                summary=(
                    f"A {risk.lower()} affecting {vendor} {product} {ver}. "
                    f"Confirmed by {2 if rng.random() > 0.3 else 3} independent pattern matches "
                    f"(vendor identifier, version string, risk keyword). "
                    f"Surfaced from {source} during automated monitoring."
                ),
                match_count=2 if rng.random() > 0.3 else 3,
                published_at=published,
                created_at=created,
            )
        )
    db.add_all(findings)

    # ---- Watchlists ----------------------------------------------------- #
    watchlists = [
        Watchlist(name="Fortinet VPN appliances", vendor="Fortinet", product="FortiOS",
                  version_pattern="7.0.x", risk_keywords="RCE,buffer overflow",
                  status="active", match_count=3, last_matched_at=now - timedelta(hours=3)),
        Watchlist(name="Apache web stack", vendor="Apache", product=None,
                  version_pattern=None, risk_keywords="RCE,injection",
                  status="active", match_count=5, last_matched_at=now - timedelta(hours=1)),
        Watchlist(name="Microsoft Exchange estate", vendor="Microsoft", product="Exchange Server",
                  version_pattern="2019", risk_keywords="RCE,privilege escalation,SSRF",
                  status="active", match_count=2, last_matched_at=now - timedelta(hours=9)),
        Watchlist(name="Edge / firewall vendors", vendor="Citrix", product="NetScaler ADC",
                  version_pattern=None, risk_keywords="bypass,disclosure",
                  status="active", match_count=4, last_matched_at=now - timedelta(hours=6)),
        Watchlist(name="Atlassian suite", vendor="Atlassian", product="Confluence",
                  version_pattern="< 8.9.4", risk_keywords="RCE,template injection",
                  status="paused", match_count=1, last_matched_at=now - timedelta(days=2)),
    ]
    db.add_all(watchlists)

    # ---- Webhooks ------------------------------------------------------- #
    webhooks = [
        Webhook(name="SOC #alerts (Slack)", url="https://hooks.slack.com/services/T00/B00/xxxx",
                type="slack", events="critical,high", status="active",
                last_delivery_at=now - timedelta(minutes=18), last_delivery_status="success",
                deliveries_total=412),
        Webhook(name="On-call (PagerDuty)", url="https://events.pagerduty.com/v2/enqueue",
                type="pagerduty", events="critical", status="active",
                last_delivery_at=now - timedelta(hours=2), last_delivery_status="success",
                deliveries_total=87),
        Webhook(name="SIEM ingest (custom)", url="https://siem.internal.acme.io/api/intel",
                type="custom", events="critical,high,medium", status="failing",
                last_delivery_at=now - timedelta(minutes=41), last_delivery_status="failed",
                deliveries_total=1203),
        Webhook(name="Client portal relay", url="https://portal.example.com/webhooks/wt",
                type="custom", events="critical", status="paused",
                last_delivery_at=now - timedelta(days=1), last_delivery_status="success",
                deliveries_total=56),
    ]
    db.add_all(webhooks)

    # ---- Crawl logs ----------------------------------------------------- #
    crawl_logs: list[CrawlLog] = []
    for c in range(36):
        src = SOURCES[c % len(SOURCES)]
        ts = now - timedelta(minutes=c * 18 + rng.randint(0, 6))
        roll = rng.random()
        if roll > 0.86:
            status, err = "failed", "HTTP 403 — datacenter fingerprint flagged; rotated residential IP."
            found = newrec = 0
        elif roll > 0.7:
            status, err = "partial", "HTTP 429 on 1 page — adaptive backoff, recovered."
            found = rng.randint(2, 6)
            newrec = rng.randint(0, found)
        else:
            status, err = "success", None
            found = rng.randint(3, 16)
            newrec = rng.randint(0, found)
        crawl_logs.append(
            CrawlLog(
                source=src, status=status, records_found=found, new_records=newrec,
                duration_ms=rng.randint(1800, 6400),
                proxy_ip=f"203.0.{rng.randint(10, 240)}.x", error_message=err, timestamp=ts,
            )
        )
    db.add_all(crawl_logs)

    # ---- Proxy health time series (last 24h, hourly) -------------------- #
    proxy_rows: list[ProxyHealth] = []
    for h in range(24, -1, -1):
        ts = now - timedelta(hours=h)
        total = rng.randint(180, 320)
        blocked = rng.randint(2, 18)
        retried = blocked + rng.randint(0, 6)
        proxy_rows.append(
            ProxyHealth(
                timestamp=ts,
                pool="Torch Labs Standard Residential",
                success_rate=round(100 * (total - blocked) / total, 1),
                requests_total=total,
                requests_blocked=blocked,
                requests_retried=retried,
                active_ips=rng.randint(38, 64),
                avg_latency_ms=rng.randint(1900, 4200),
                bandwidth_mb=round(rng.uniform(120, 280), 1),
            )
        )
    db.add_all(proxy_rows)

    db.commit()
