"""Base de conhecimento offline de vulnerabilidades.

Usada para:
  * normalizar categorias (SQLi, XSS, SSRF, ...)
  * estimar CVSS quando a ferramenta não fornece
  * gerar texto de remediação no relatório (em inglês)
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class VulnClass:
    key: str
    title_en: str
    cwe: str
    default_severity: str  # critical|high|medium|low|info
    default_cvss: float
    description_en: str
    remediation_en: str
    tags: tuple[str, ...]


VULN_CLASSES: dict[str, VulnClass] = {}


def _add(vc: VulnClass) -> None:
    VULN_CLASSES[vc.key] = vc


_add(VulnClass(
    key="sqli",
    title_en="SQL Injection",
    cwe="CWE-89",
    default_severity="critical",
    default_cvss=9.8,
    description_en=(
        "The application concatenates user-supplied input into a SQL query, "
        "allowing an attacker to alter the query's logic, read arbitrary data, "
        "modify records, or execute OS commands via the database engine."
    ),
    remediation_en=(
        "Use parameterized queries / prepared statements for every dynamic SQL. "
        "Apply least-privilege to the DB account. Validate input types server-side. "
        "Consider an allowlist approach for identifiers and ORDER BY columns."
    ),
    tags=("injection", "owasp-a03"),
))

_add(VulnClass(
    key="xss",
    title_en="Cross-Site Scripting (Reflected/Stored/DOM)",
    cwe="CWE-79",
    default_severity="high",
    default_cvss=7.4,
    description_en=(
        "User input is rendered back into the page without adequate output "
        "encoding, enabling an attacker to execute JavaScript in the victim's "
        "browser under the vulnerable origin."
    ),
    remediation_en=(
        "Context-aware output encoding (HTML, JS, CSS, URL). "
        "Strict Content-Security-Policy with nonces. Use frameworks that encode by default. "
        "Sanitize rich-text input with a vetted library."
    ),
    tags=("client", "owasp-a03"),
))

_add(VulnClass(
    key="ssrf",
    title_en="Server-Side Request Forgery",
    cwe="CWE-918",
    default_severity="high",
    default_cvss=8.6,
    description_en=(
        "The server fetches a URL controlled by the attacker, allowing access "
        "to internal metadata endpoints, internal services, or filesystem via "
        "file:// schemes."
    ),
    remediation_en=(
        "Allowlist of target hosts/schemes. Reject private/link-local IPs after DNS "
        "resolution (incl. rebinding checks). Disable unused URL schemes. "
        "Send outbound traffic through an egress proxy with strict rules."
    ),
    tags=("server", "owasp-a10"),
))

_add(VulnClass(
    key="rce",
    title_en="Remote Code Execution",
    cwe="CWE-77",
    default_severity="critical",
    default_cvss=9.9,
    description_en=(
        "An attacker can execute arbitrary OS-level commands on the target, "
        "typically via unsafe deserialization, command injection, template "
        "injection, or vulnerable file uploads."
    ),
    remediation_en=(
        "Never pass user input to shell invocations. Use safe APIs. "
        "Patch vulnerable components. Restrict file upload types and storage. "
        "Harden the process with seccomp/AppArmor and a minimal user."
    ),
    tags=("server", "owasp-a03"),
))

_add(VulnClass(
    key="xxe",
    title_en="XML External Entity Injection",
    cwe="CWE-611",
    default_severity="high",
    default_cvss=8.2,
    description_en=(
        "The XML parser resolves external entities, allowing file read, SSRF, "
        "or denial of service via billion-laughs-style payloads."
    ),
    remediation_en=(
        "Disable DTD processing and external entity resolution in the XML parser. "
        "Upgrade legacy parsers."
    ),
    tags=("injection", "owasp-a05"),
))

_add(VulnClass(
    key="lfi",
    title_en="Local File Inclusion / Path Traversal",
    cwe="CWE-22",
    default_severity="high",
    default_cvss=7.5,
    description_en=(
        "The application includes a file whose path is derived from user input, "
        "allowing access to arbitrary files, source disclosure, or code execution."
    ),
    remediation_en=(
        "Never use user input as a filesystem path. Use an allowlist of resources "
        "or an opaque identifier mapped server-side."
    ),
    tags=("server", "owasp-a01"),
))

_add(VulnClass(
    key="idor",
    title_en="Insecure Direct Object Reference",
    cwe="CWE-639",
    default_severity="high",
    default_cvss=7.1,
    description_en=(
        "The application exposes references to internal objects without verifying "
        "that the requester is authorized to access them."
    ),
    remediation_en=(
        "Enforce object-level authorization on every access. Use unguessable IDs "
        "as defense-in-depth."
    ),
    tags=("authz", "owasp-a01"),
))

_add(VulnClass(
    key="authbypass",
    title_en="Authentication Bypass",
    cwe="CWE-287",
    default_severity="critical",
    default_cvss=9.1,
    description_en=(
        "Attackers can access authenticated functionality without valid credentials, "
        "via flawed logic, default/hardcoded credentials, or missing checks."
    ),
    remediation_en=(
        "Centralize authentication checks. Enforce MFA on privileged accounts. "
        "Remove default credentials. Rate-limit and monitor login endpoints."
    ),
    tags=("authn", "owasp-a07"),
))

_add(VulnClass(
    key="misconfig",
    title_en="Security Misconfiguration",
    cwe="CWE-16",
    default_severity="medium",
    default_cvss=5.3,
    description_en=(
        "Exposed admin panels, debug endpoints, default files, verbose errors, "
        "missing security headers, or permissive CORS."
    ),
    remediation_en=(
        "Harden configurations. Disable debug in production. Restrict admin "
        "interfaces to trusted networks. Apply a hardening baseline."
    ),
    tags=("config", "owasp-a05"),
))

_add(VulnClass(
    key="exposed_secret",
    title_en="Exposed Secret / Credential",
    cwe="CWE-200",
    default_severity="high",
    default_cvss=7.5,
    description_en=(
        "A secret (API key, token, private key, DB password) is exposed via the "
        "web, git history, or static assets."
    ),
    remediation_en=(
        "Rotate the secret immediately. Remove from git history. Move secrets to "
        "a secret manager. Add pre-commit hooks to prevent recurrence."
    ),
    tags=("info-disclosure", "owasp-a02"),
))

_add(VulnClass(
    key="open_redirect",
    title_en="Open Redirect",
    cwe="CWE-601",
    default_severity="low",
    default_cvss=4.3,
    description_en=(
        "The application redirects the user to an attacker-controlled URL, which "
        "can be used in phishing or to chain into OAuth token theft."
    ),
    remediation_en="Allowlist redirect targets; reject absolute URLs or different hosts.",
    tags=("client", "owasp-a01"),
))

_add(VulnClass(
    key="subdomain_takeover",
    title_en="Subdomain Takeover",
    cwe="CWE-350",
    default_severity="high",
    default_cvss=8.1,
    description_en=(
        "A DNS CNAME points to a dangling resource on a SaaS provider, allowing "
        "an attacker to claim the resource and serve arbitrary content from the "
        "target's subdomain."
    ),
    remediation_en=(
        "Remove the dangling DNS record or reclaim the resource on the provider. "
        "Audit DNS monthly for dangling records."
    ),
    tags=("dns", "owasp-a05"),
))

_add(VulnClass(
    key="cors",
    title_en="Permissive CORS",
    cwe="CWE-942",
    default_severity="medium",
    default_cvss=6.1,
    description_en=(
        "The application reflects the Origin header or uses a wildcard together "
        "with credentials, allowing cross-origin reads of sensitive data."
    ),
    remediation_en=(
        "Use a strict allowlist of origins. Never combine wildcards with "
        "Access-Control-Allow-Credentials: true."
    ),
    tags=("client", "owasp-a05"),
))

_add(VulnClass(
    key="csrf",
    title_en="Cross-Site Request Forgery",
    cwe="CWE-352",
    default_severity="medium",
    default_cvss=6.5,
    description_en=(
        "State-changing endpoints accept requests without a CSRF token or "
        "SameSite protection, allowing attackers to perform actions on behalf "
        "of authenticated users."
    ),
    remediation_en=(
        "Require CSRF tokens on state-changing requests. Use SameSite=Lax/Strict "
        "cookies. Re-authenticate critical actions."
    ),
    tags=("client", "owasp-a01"),
))

_add(VulnClass(
    key="weak_tls",
    title_en="Weak TLS Configuration",
    cwe="CWE-326",
    default_severity="medium",
    default_cvss=5.9,
    description_en=(
        "The server accepts weak ciphers, deprecated protocol versions, or has "
        "an invalid/expired certificate."
    ),
    remediation_en=(
        "Disable TLS < 1.2, enable TLS 1.3, use modern cipher suites, and keep "
        "certificates rotated."
    ),
    tags=("crypto", "owasp-a02"),
))


def lookup(key_or_text: str) -> VulnClass | None:
    k = (key_or_text or "").strip().lower()
    if not k:
        return None
    if k in VULN_CLASSES:
        return VULN_CLASSES[k]
    # fuzzy: busca chave no texto
    for key, vc in VULN_CLASSES.items():
        if key in k:
            return vc
        if vc.title_en.lower() in k:
            return vc
    return None


_CVSS_FROM_SEV = {
    "critical": 9.5,
    "high": 7.5,
    "medium": 5.5,
    "low": 3.5,
    "info": 0.0,
    "unknown": 0.0,
}


def cvss_from_severity(sev: str) -> float:
    return _CVSS_FROM_SEV.get((sev or "").lower(), 0.0)
