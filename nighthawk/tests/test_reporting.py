from datetime import datetime, timedelta, timezone
from pathlib import Path

from nighthawk.memory import Finding, Memory
from nighthawk.reporting import write_report
from nighthawk.scope import Authorization


def _auth():
    return Authorization(
        organization="ACME",
        contact="sec@acme.example",
        tester_name="Tester",
        engagement_id="ACME-1",
        starts_at=datetime.now(timezone.utc) - timedelta(days=1),
        ends_at=datetime.now(timezone.utc) + timedelta(days=1),
        in_scope=["*.acme.example"],
        out_of_scope=["admin.acme.example"],
        signed=True,
    )


def test_report_renders_english(tmp_path: Path):
    m = Memory(tmp_path / "mem.sqlite3")
    m.upsert_host("a.acme.example")
    m.upsert_web_asset("https://a.acme.example/", status=200, title="Home")
    m.add_finding(Finding(
        title="Reflected XSS",
        severity="high",
        asset="https://a.acme.example/search?q=",
        description="User input reflected without encoding.",
        evidence="payload: <svg/onload=alert(1)>",
        reproduction="curl 'https://a.acme.example/search?q=<svg/onload=alert(1)>'",
        remediation="Encode output in HTML context.",
        cvss=7.4,
        category="xss",
        cwe="CWE-79",
    ))
    out = write_report(m, _auth(), tmp_path / "report.md")
    text = out.read_text(encoding="utf-8")
    # O relatório deve estar em inglês
    assert "Executive Summary" in text
    assert "Findings" in text
    assert "Reflected XSS" in text
    assert "CWE-79" in text
    # Não deve conter rótulos em português
    for pt in ("Resumo Executivo", "Achados", "Descrição"):
        assert pt not in text
    m.close()
