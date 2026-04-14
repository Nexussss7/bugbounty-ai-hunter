from nighthawk.scope import ScopeGuard, ScopeError
import pytest


def test_wildcard_in_scope():
    g = ScopeGuard(in_scope=["*.example.com"], out_of_scope=[])
    assert g.host_in_scope("app.example.com")
    assert g.host_in_scope("api.app.example.com")
    assert g.host_in_scope("example.com")
    assert not g.host_in_scope("attacker.com")


def test_out_of_scope_wins():
    g = ScopeGuard(in_scope=["*.example.com"], out_of_scope=["admin.example.com"])
    assert g.host_in_scope("app.example.com")
    assert not g.host_in_scope("admin.example.com")


def test_cidr_in_scope():
    g = ScopeGuard(in_scope=["10.0.0.0/24"], out_of_scope=[])
    assert g.host_in_scope("10.0.0.5")
    assert not g.host_in_scope("10.0.1.5")


def test_extract_targets_from_nmap():
    g = ScopeGuard(in_scope=["example.com"], out_of_scope=[])
    cmd = "nmap -sV -p- example.com"
    assert "example.com" in g.extract_targets(cmd)


def test_extract_targets_from_url():
    g = ScopeGuard(in_scope=["*.example.com"], out_of_scope=[])
    cmd = "nuclei -u https://api.example.com/v1/users -silent"
    assert "api.example.com" in g.extract_targets(cmd)


def test_check_command_in_scope():
    g = ScopeGuard(in_scope=["*.example.com"], out_of_scope=[])
    g.check_command("nuclei -u https://app.example.com -silent")


def test_check_command_out_of_scope_raises():
    g = ScopeGuard(in_scope=["*.example.com"], out_of_scope=[])
    with pytest.raises(ScopeError):
        g.check_command("nuclei -u https://attacker.com -silent")


def test_check_command_fail_closed_no_target():
    g = ScopeGuard(in_scope=["*.example.com"], out_of_scope=[])
    with pytest.raises(ScopeError):
        g.check_command("nmap -sV")  # tool de rede sem alvo identificável


def test_check_command_no_network_ok():
    g = ScopeGuard(in_scope=["*.example.com"], out_of_scope=[])
    g.check_command("echo hello")  # não toca rede
