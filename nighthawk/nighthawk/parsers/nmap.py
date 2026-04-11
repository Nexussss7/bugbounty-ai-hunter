"""Parser para saída do nmap (texto padrão e XML)."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field


@dataclass
class NmapPort:
    port: int
    protocol: str
    state: str
    service: str = ""
    product: str = ""
    version: str = ""
    banner: str = ""


@dataclass
class NmapHost:
    host: str
    ip: str = ""
    ports: list[NmapPort] = field(default_factory=list)
    os_guess: str = ""


_TXT_HOST_RE = re.compile(r"Nmap scan report for (\S+)(?:\s+\((\d+\.\d+\.\d+\.\d+)\))?")
_TXT_PORT_RE = re.compile(
    r"^(\d+)/(tcp|udp)\s+(open|closed|filtered)\s+(\S+)(?:\s+(.*))?$"
)


def parse_nmap(output: str) -> list[NmapHost]:
    output = (output or "").strip()
    if not output:
        return []
    if output.lstrip().startswith("<?xml") or "<nmaprun" in output:
        try:
            return _parse_xml(output)
        except Exception:
            pass
    return _parse_text(output)


def _parse_text(output: str) -> list[NmapHost]:
    hosts: list[NmapHost] = []
    current: NmapHost | None = None
    for line in output.splitlines():
        mh = _TXT_HOST_RE.search(line)
        if mh:
            current = NmapHost(host=mh.group(1), ip=mh.group(2) or mh.group(1))
            hosts.append(current)
            continue
        if current is None:
            continue
        mp = _TXT_PORT_RE.match(line.strip())
        if mp:
            port = NmapPort(
                port=int(mp.group(1)),
                protocol=mp.group(2),
                state=mp.group(3),
                service=mp.group(4),
                banner=(mp.group(5) or "").strip(),
            )
            # tenta extrair produto/versão da banner
            if port.banner:
                parts = port.banner.split()
                if parts:
                    port.product = parts[0]
                    if len(parts) > 1:
                        port.version = parts[1]
            current.ports.append(port)
    return hosts


def _parse_xml(xml_text: str) -> list[NmapHost]:
    root = ET.fromstring(xml_text)
    hosts: list[NmapHost] = []
    for host in root.findall("host"):
        addr = host.find("address")
        ip = addr.get("addr") if addr is not None else ""
        hn = host.find("hostnames/hostname")
        name = hn.get("name") if hn is not None else ip
        h = NmapHost(host=name, ip=ip)
        for p in host.findall("ports/port"):
            state_el = p.find("state")
            if state_el is None or state_el.get("state") != "open":
                continue
            svc = p.find("service")
            h.ports.append(
                NmapPort(
                    port=int(p.get("portid", "0")),
                    protocol=p.get("protocol", "tcp"),
                    state="open",
                    service=svc.get("name") if svc is not None else "",
                    product=svc.get("product", "") if svc is not None else "",
                    version=svc.get("version", "") if svc is not None else "",
                )
            )
        osmatch = host.find("os/osmatch")
        if osmatch is not None:
            h.os_guess = osmatch.get("name", "")
        hosts.append(h)
    return hosts
