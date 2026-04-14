from pathlib import Path

from nighthawk.memory import Finding, Memory


def test_finding_dedup(tmp_path: Path):
    m = Memory(tmp_path / "mem.sqlite3")
    f1 = Finding(title="XSS", severity="high", asset="https://a/?q=", description="d")
    f2 = Finding(title="XSS", severity="high", asset="https://a/?q=", description="d")
    assert m.add_finding(f1) is True
    assert m.add_finding(f2) is False
    assert len(m.all_findings()) == 1
    m.close()


def test_memory_summary(tmp_path: Path):
    m = Memory(tmp_path / "mem.sqlite3")
    m.upsert_host("a.example.com", ip="1.2.3.4")
    m.upsert_port("a.example.com", 80, "tcp", service="http")
    m.upsert_web_asset("https://a.example.com/", status=200, title="x")
    m.add_finding(Finding(title="T", severity="critical", asset="https://a.example.com"))
    s = m.summary()
    assert s["hosts"] == 1
    assert s["ports"] == 1
    assert s["web_assets"] == 1
    assert s["findings_by_severity"].get("critical") == 1
    m.close()
