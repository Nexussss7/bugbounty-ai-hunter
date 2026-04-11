"""Memória persistente em SQLite.

Armazena hosts, portas, web assets, achados e eventos. Deduplica por
chave natural para que reruns do agente não produzam ruído.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

SCHEMA = """
CREATE TABLE IF NOT EXISTS hosts (
    host TEXT PRIMARY KEY,
    ip   TEXT,
    os_guess TEXT,
    first_seen TEXT,
    last_seen TEXT
);
CREATE TABLE IF NOT EXISTS ports (
    host TEXT NOT NULL,
    port INTEGER NOT NULL,
    proto TEXT NOT NULL,
    service TEXT,
    product TEXT,
    version TEXT,
    banner TEXT,
    PRIMARY KEY (host, port, proto)
);
CREATE TABLE IF NOT EXISTS web_assets (
    url TEXT PRIMARY KEY,
    status_code INTEGER,
    title TEXT,
    server TEXT,
    tech TEXT,
    ip TEXT,
    first_seen TEXT,
    last_seen TEXT
);
CREATE TABLE IF NOT EXISTS web_paths (
    url TEXT NOT NULL,
    path TEXT NOT NULL,
    status INTEGER,
    length INTEGER,
    PRIMARY KEY (url, path)
);
CREATE TABLE IF NOT EXISTS findings (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    severity TEXT NOT NULL,
    cvss REAL,
    category TEXT,
    asset TEXT NOT NULL,
    description TEXT,
    evidence TEXT,
    reproduction TEXT,
    remediation TEXT,
    cwe TEXT,
    cve TEXT,
    tags TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    phase TEXT,
    kind TEXT,
    payload TEXT
);
CREATE INDEX IF NOT EXISTS idx_findings_sev ON findings(severity);
CREATE INDEX IF NOT EXISTS idx_events_phase ON events(phase);
"""


@dataclass
class Finding:
    title: str
    severity: str  # critical|high|medium|low|info
    asset: str
    description: str = ""
    evidence: str = ""
    reproduction: str = ""
    remediation: str = ""
    cvss: float = 0.0
    category: str = ""
    cwe: str = ""
    cve: str = ""
    tags: list[str] = field(default_factory=list)
    id: str = ""

    def compute_id(self) -> str:
        h = hashlib.sha1()
        h.update(self.title.encode())
        h.update(self.asset.encode())
        h.update(self.severity.encode())
        return h.hexdigest()[:16]


class Memory:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path))
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    @contextmanager
    def tx(self):
        try:
            yield self.conn
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    # ---- hosts ---- #

    def upsert_host(self, host: str, ip: str = "", os_guess: str = "") -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.tx() as c:
            c.execute(
                """INSERT INTO hosts(host, ip, os_guess, first_seen, last_seen)
                   VALUES(?,?,?,?,?)
                   ON CONFLICT(host) DO UPDATE SET
                     ip = COALESCE(NULLIF(excluded.ip,''), hosts.ip),
                     os_guess = COALESCE(NULLIF(excluded.os_guess,''), hosts.os_guess),
                     last_seen = excluded.last_seen""",
                (host.lower(), ip, os_guess, now, now),
            )

    def upsert_port(
        self,
        host: str,
        port: int,
        proto: str,
        service: str = "",
        product: str = "",
        version: str = "",
        banner: str = "",
    ) -> None:
        with self.tx() as c:
            c.execute(
                """INSERT OR REPLACE INTO ports(host, port, proto, service, product, version, banner)
                   VALUES(?,?,?,?,?,?,?)""",
                (host.lower(), port, proto, service, product, version, banner),
            )

    def upsert_web_asset(
        self,
        url: str,
        status: int = 0,
        title: str = "",
        server: str = "",
        tech: Iterable[str] = (),
        ip: str = "",
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.tx() as c:
            c.execute(
                """INSERT INTO web_assets(url, status_code, title, server, tech, ip, first_seen, last_seen)
                   VALUES(?,?,?,?,?,?,?,?)
                   ON CONFLICT(url) DO UPDATE SET
                     status_code = excluded.status_code,
                     title = excluded.title,
                     server = excluded.server,
                     tech = excluded.tech,
                     ip = COALESCE(NULLIF(excluded.ip,''), web_assets.ip),
                     last_seen = excluded.last_seen""",
                (url, status, title, server, ",".join(tech), ip, now, now),
            )

    def upsert_path(self, base_url: str, path: str, status: int, length: int) -> None:
        with self.tx() as c:
            c.execute(
                """INSERT OR REPLACE INTO web_paths(url, path, status, length)
                   VALUES(?,?,?,?)""",
                (base_url, path, status, length),
            )

    # ---- findings ---- #

    def add_finding(self, f: Finding) -> bool:
        """Retorna True se foi inserido, False se já existia."""
        if not f.id:
            f.id = f.compute_id()
        with self.tx() as c:
            cur = c.execute("SELECT 1 FROM findings WHERE id=?", (f.id,))
            if cur.fetchone():
                return False
            c.execute(
                """INSERT INTO findings(
                    id, title, severity, cvss, category, asset, description,
                    evidence, reproduction, remediation, cwe, cve, tags, created_at
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    f.id,
                    f.title,
                    f.severity.lower(),
                    f.cvss,
                    f.category,
                    f.asset,
                    f.description,
                    f.evidence,
                    f.reproduction,
                    f.remediation,
                    f.cwe,
                    f.cve,
                    ",".join(f.tags),
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
        return True

    def all_findings(self) -> list[Finding]:
        rows = self.conn.execute(
            """SELECT id, title, severity, cvss, category, asset, description,
                     evidence, reproduction, remediation, cwe, cve, tags
               FROM findings ORDER BY
                 CASE severity
                     WHEN 'critical' THEN 0
                     WHEN 'high' THEN 1
                     WHEN 'medium' THEN 2
                     WHEN 'low' THEN 3
                     WHEN 'info' THEN 4 ELSE 5
                 END, title"""
        ).fetchall()
        out = []
        for r in rows:
            out.append(
                Finding(
                    id=r[0], title=r[1], severity=r[2], cvss=r[3] or 0.0,
                    category=r[4] or "", asset=r[5], description=r[6] or "",
                    evidence=r[7] or "", reproduction=r[8] or "",
                    remediation=r[9] or "", cwe=r[10] or "", cve=r[11] or "",
                    tags=(r[12] or "").split(",") if r[12] else [],
                )
            )
        return out

    def summary(self) -> dict:
        c = self.conn
        sev_counts = dict(
            c.execute("SELECT severity, COUNT(*) FROM findings GROUP BY severity").fetchall()
        )
        hosts = c.execute("SELECT COUNT(*) FROM hosts").fetchone()[0]
        ports = c.execute("SELECT COUNT(*) FROM ports").fetchone()[0]
        web = c.execute("SELECT COUNT(*) FROM web_assets").fetchone()[0]
        return {
            "hosts": hosts,
            "ports": ports,
            "web_assets": web,
            "findings_by_severity": sev_counts,
            "findings_total": sum(sev_counts.values()) if sev_counts else 0,
        }

    # ---- events ---- #

    def log_event(self, phase: str, kind: str, payload: dict) -> None:
        with self.tx() as c:
            c.execute(
                "INSERT INTO events(ts, phase, kind, payload) VALUES(?,?,?,?)",
                (datetime.now(timezone.utc).isoformat(), phase, kind, json.dumps(payload, ensure_ascii=False)),
            )
