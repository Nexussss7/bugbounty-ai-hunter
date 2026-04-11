from nighthawk.parsers import (
    parse_ffuf,
    parse_httpx,
    parse_nmap,
    parse_nuclei,
    parse_subfinder_hosts,
)


def test_parse_nmap_text():
    out = """
Starting Nmap 7.94
Nmap scan report for example.com (93.184.216.34)
Host is up (0.0068s latency).
Not shown: 997 filtered ports
PORT    STATE SERVICE VERSION
22/tcp  open  ssh     OpenSSH 8.9p1
80/tcp  open  http    nginx 1.25.1
443/tcp open  https   nginx 1.25.1
"""
    hosts = parse_nmap(out)
    assert len(hosts) == 1
    h = hosts[0]
    assert h.host == "example.com"
    assert len(h.ports) == 3
    assert any(p.port == 22 and p.service == "ssh" for p in h.ports)


def test_parse_nuclei_jsonl():
    out = '\n'.join([
        '{"template-id":"tech-detect:nginx","info":{"name":"Nginx detected","severity":"info","tags":["tech"]},"matched-at":"https://a.example.com"}',
        '{"template-id":"cve-2021-41773","info":{"name":"Apache path traversal","severity":"critical","tags":["cve","apache"],"classification":{"cve-id":["CVE-2021-41773"]}},"matched-at":"https://b.example.com"}',
    ])
    findings = parse_nuclei(out)
    assert len(findings) == 2
    assert findings[1].severity == "critical"
    assert "CVE-2021-41773" in findings[1].cve


def test_parse_httpx_json():
    out = '{"url":"https://a.example.com","status_code":200,"title":"Welcome","webserver":"nginx","tech":["Nginx","React"]}'
    hosts = parse_httpx(out)
    assert hosts[0].url == "https://a.example.com"
    assert "React" in hosts[0].tech


def test_parse_ffuf_json():
    out = '{"results":[{"url":"https://x/admin","status":403,"length":12,"words":3,"lines":1,"input":{"FUZZ":"admin"}}]}'
    r = parse_ffuf(out)
    assert r[0].status == 403
    assert r[0].input_value == "admin"


def test_parse_subfinder():
    out = "a.example.com\nb.example.com\n# comment\nnot a host\n"
    hosts = parse_subfinder_hosts(out)
    assert "a.example.com" in hosts
    assert "b.example.com" in hosts
