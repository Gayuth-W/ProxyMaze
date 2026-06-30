"""Turn a RawItem into normalised Finding fields using regex + a two-match rule.

The proposal commits to: regex over structured sources, **no ML at MVP**, and a
**minimum of two distinct pattern classes** before a record is committed — that is
the false-positive control. The four classes are:

    1. vendor / product identifier   (curated map below)
    2. version string                (ranges, "before X", v1.2.3, ...)
    3. risk keyword                  (RCE, privilege escalation, ...)
    4. CVE identifier                (CVE-YYYY-NNNN)

A finding is only kept when ``match_count >= 2`` distinct classes fire.
The vendor/product map is high-precision on the kinds of titles these sources
publish; extend it freely — it is the main lever on recall.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .adapters.base import RawItem

# --------------------------------------------------------------------------- #
# 1. Vendor / product identifiers
# --------------------------------------------------------------------------- #
# vendor -> list of product keywords (lowercased match). The first product whose
# keyword appears wins; vendor matches even when no product keyword is present.
VENDOR_PRODUCTS: dict[str, list[str]] = {
    "Apache": ["struts", "tomcat", "ofbiz", "airflow", "http server", "httpd", "log4j", "activemq"],
    "Microsoft": ["exchange", "windows", "sharepoint", "office", "outlook", "iis", "azure"],
    "Fortinet": ["fortios", "fortigate", "fortimanager", "ssl-vpn", "forticlient"],
    "Citrix": ["netscaler", "adc", "gateway", "xenapp"],
    "Ivanti": ["connect secure", "endpoint manager", "avalanche", "sentry"],
    "GitLab": ["gitlab"],
    "Atlassian": ["confluence", "jira", "bitbucket", "bamboo"],
    "VMware": ["vcenter", "esxi", "vsphere", "workstation", "horizon", "aria"],
    "Progress": ["moveit", "whatsup", "telerik"],
    "Jenkins": ["jenkins"],
    "WordPress": ["wordpress", "litespeed", "elementor", "woocommerce", "plugin"],
    "Cisco": ["ios xe", "ios", "asa", "anyconnect", "firepower", "nexus"],
    "PaperCut": ["papercut", "ng/mf", "ng mf"],
    "Zimbra": ["zimbra", "collaboration"],
    "Palo Alto": ["pan-os", "globalprotect", "panorama", "expedition"],
    "Adobe": ["coldfusion", "acrobat", "commerce", "magento", "reader"],
    "Oracle": ["weblogic", "fusion", "e-business", "database", "java", "mysql"],
    "SonicWall": ["sonicwall", "sma100", "sma 100", "gms"],
    "Grafana": ["grafana"],
    "Juniper": ["junos", "j-web"],
    "Veeam": ["veeam", "backup & replication", "backup and replication"],
    "Roundcube": ["roundcube", "webmail"],
    "Elastic": ["elasticsearch", "kibana", "logstash"],
    "F5": ["big-ip", "bigip", "icontrol", "nginx"],
    "MikroTik": ["routeros", "mikrotik"],
    "PostgreSQL": ["postgresql", "postgres"],
    "Nextcloud": ["nextcloud"],
    "Drupal": ["drupal"],
    "OpenBSD": ["openssh", "openbsd"],
    "Sophos": ["sophos", "firewall", "utm"],
    "Zoho": ["manageengine", "adselfservice", "servicedesk", "zoho"],
    "QNAP": ["qnap", "qts"],
    "Splunk": ["splunk"],
    "Joomla": ["joomla"],
    "Redis": ["redis"],
    "Cacti": ["cacti"],
    "TP-Link": ["tp-link", "archer", "tplink"],
    "WSO2": ["wso2", "api manager", "identity server"],
    "SAP": ["netweaver", "sap", "hana"],
    "Jetbrains": ["teamcity", "intellij"],
    "Zabbix": ["zabbix"],
    "phpMyAdmin": ["phpmyadmin"],
    "Spring": ["spring", "spring4shell", "spring boot"],
    "Linux": ["kernel", "polkit", "sudo", "glibc"],
}

# --------------------------------------------------------------------------- #
# 2. Version strings
# --------------------------------------------------------------------------- #
_VERSION_PATTERNS = [
    re.compile(r"\b\d+\.\d+(?:\.\d+){0,2}\s*-\s*\d+\.\d+(?:\.\d+){0,2}\b"),  # 7.0.0 - 7.0.14
    re.compile(r"[<>]=?\s*v?\d+\.\d+(?:\.\d+){0,2}\b"),                       # < 2.5.33
    re.compile(r"\b(?:before|prior to|up to|through)\s+v?\d+\.\d+(?:\.\d+){0,2}\b", re.I),
    re.compile(r"\bv?\d+\.\d+(?:\.\d+){1,2}\b"),                              # 1.2.3
]

# --------------------------------------------------------------------------- #
# 3. Risk keywords  ->  normalised risk_type (matches the dashboard vocabulary)
# --------------------------------------------------------------------------- #
RISK_KEYWORDS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(remote code execution|\bRCE\b|arbitrary code|command injection|"
                r"code execution|OGNL injection|template injection)\b", re.I), "RCE"),
    (re.compile(r"\b(privilege escalation|privesc|elevation of privilege|local privilege)\b", re.I),
     "Privilege Escalation"),
    (re.compile(r"\b(authentication bypass|auth bypass|access bypass|account takeover|"
                r"improper authentication|broken access control)\b", re.I), "Auth Bypass"),
    (re.compile(r"\b(sql injection|\bSQLi\b)\b", re.I), "SQL Injection"),
    (re.compile(r"\b(deserialization|insecure deserialization|unsafe deserialization)\b", re.I),
     "Deserialization"),
    (re.compile(r"\b(path traversal|directory traversal|arbitrary file read|file disclosure|"
                r"local file inclusion|\bLFI\b)\b", re.I), "Path Traversal"),
    (re.compile(r"\b(denial of service|\bDoS\b|crash|resource exhaustion)\b", re.I), "DoS"),
    (re.compile(r"\b(information disclosure|info disclosure|memory disclosure|data exposure|"
                r"sensitive information|\bSSRF\b|server-side request forgery|\bXXE\b|"
                r"cross-site scripting|\bXSS\b|buffer overflow|heap overflow|stack overflow)\b",
                re.I), "Info Disclosure"),
]

_CVE = re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.I)

# Risk types that tend to be critical when unauthenticated / pre-auth.
_CRITICAL_RISKS = {"RCE", "Deserialization"}
_HIGH_RISKS = {"Privilege Escalation", "Auth Bypass", "SQL Injection"}
_UNAUTH = re.compile(r"\b(unauthenticated|pre-?auth|without authentication|no authentication)\b", re.I)


@dataclass
class Extraction:
    title: str
    vendor: str
    product: str
    version_pattern: str
    risk_type: str
    severity: str
    cve: str | None
    summary: str
    match_count: int
    matched_classes: list[str]

    @property
    def is_confident(self) -> bool:
        return self.match_count >= 2


def _find_vendor_product(text: str) -> tuple[str, str]:
    low = text.lower()
    best: tuple[str, str] | None = None
    for vendor, products in VENDOR_PRODUCTS.items():
        if vendor.lower() in low:
            # try to pin a specific product
            for kw in products:
                if kw in low:
                    return vendor, kw.title()
            best = best or (vendor, "")
        else:
            for kw in products:
                if kw in low:
                    return vendor, kw.title()
    return best or ("", "")


def _find_version(text: str) -> str:
    for pat in _VERSION_PATTERNS:
        m = pat.search(text)
        if m:
            return " ".join(m.group(0).split())
    return ""


def _find_risk(text: str) -> str:
    for pat, label in RISK_KEYWORDS:
        if pat.search(text):
            return label
    return ""


def _severity(risk_type: str, text: str) -> str:
    unauth = bool(_UNAUTH.search(text))
    if risk_type in _CRITICAL_RISKS:
        return "critical" if unauth else "high"
    if risk_type in _HIGH_RISKS:
        return "high" if unauth else "medium"
    if risk_type:
        return "medium"
    return "low"


def extract(item: RawItem) -> Extraction:
    """Run all four classes over title+body and apply the two-match rule."""
    text = f"{item.title}\n{item.body}".strip()

    vendor, product = _find_vendor_product(text)
    version = _find_version(text)
    risk = _find_risk(text)
    cve = item.cve or (_CVE.search(text).group(0).upper() if _CVE.search(text) else None)

    matched: list[str] = []
    if vendor:
        matched.append("vendor")
    if version:
        matched.append("version")
    if risk:
        matched.append("risk")
    if cve:
        matched.append("cve")

    severity = _severity(risk, text)
    summary = _summarise(item.title, vendor, product, version, risk, len(matched), item.source)

    return Extraction(
        title=item.title[:300],
        vendor=vendor or "Unknown",
        product=product or "Unknown",
        version_pattern=version or "n/a",
        risk_type=risk or "Other",
        severity=severity,
        cve=cve,
        summary=summary,
        match_count=len(matched),
        matched_classes=matched,
    )


def _summarise(title, vendor, product, version, risk, n, source) -> str:
    bits = []
    if risk and vendor:
        prod = f" {product}" if product and product != "Unknown" else ""
        ver = f" {version}" if version else ""
        bits.append(f"A {risk.lower()} affecting {vendor}{prod}{ver}.")
    bits.append(
        f"Confirmed by {n} independent pattern match{'es' if n != 1 else ''} "
        f"(vendor/version/risk/CVE classes). Surfaced from {source} during automated monitoring."
    )
    return " ".join(bits)[:1000]
