"""Parsers estruturados para saídas de ferramentas Kali."""
from .nmap import parse_nmap
from .nuclei import parse_nuclei
from .httpx_parser import parse_httpx
from .ffuf import parse_ffuf
from .subfinder import parse_subfinder_hosts
from .generic import parse_generic_urls, parse_generic_hosts

__all__ = [
    "parse_nmap",
    "parse_nuclei",
    "parse_httpx",
    "parse_ffuf",
    "parse_subfinder_hosts",
    "parse_generic_urls",
    "parse_generic_hosts",
]
