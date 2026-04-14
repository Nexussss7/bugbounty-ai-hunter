"""Parser para a lista de subdomínios do subfinder / amass / assetfinder."""
from __future__ import annotations

import re

_HOST_RE = re.compile(r"^[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?)+$")


def parse_subfinder_hosts(output: str) -> list[str]:
    hosts: set[str] = set()
    for line in (output or "").splitlines():
        line = line.strip().lower()
        if not line or line.startswith("#"):
            continue
        # amass imprime coisas como 'host.tld (FQDN) --> node'
        token = line.split()[0]
        if _HOST_RE.match(token):
            hosts.add(token)
    return sorted(hosts)
