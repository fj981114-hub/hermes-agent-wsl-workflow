"""Tests for network diagnostic subsystem."""

import sys
sys.path.insert(0, "src")

from workflow import NetworkDiagnostics


def test_clash_proxy_check():
    result = NetworkDiagnostics.check_clash_proxy()
    assert "running" in result
    assert "port_open" in result


def test_wsl_network_bridge():
    result = NetworkDiagnostics.check_wsl_network_bridge()
    assert "host_reachable" in result


def test_comprehensive_diagnosis():
    report = NetworkDiagnostics.diagnose_all()
    assert "timestamp" in report
    assert "proxy" in report
    assert "network" in report
    assert "healthy" in report
