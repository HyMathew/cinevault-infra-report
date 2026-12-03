"""Verify the persistent demonstration boundary without deploying any resources."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts.render_demo_proxy import render

ROOT = Path(__file__).resolve().parents[1]
BASE = "stack.mongodb-demo.yaml"
OPENVPN = "stack.mongodb-demo.openvpn.yaml"


def test_proxy_template_restricts_exact_host_and_source():
    raw = render("10.20.30.2", "10.40.50.0/24", "10.40.50.9").decode()
    assert "default_sni 10.20.30.2" in raw
    assert "@wrong_host not host 10.20.30.2" in raw
    assert "respond @wrong_host 421" in raw
    assert "@outside not remote_ip 10.40.50.0/24" in raw
    assert "respond @outside 403" in raw
    assert "reverse_proxy web:5000" in raw
    assert "protocols tls1.3 tls1.3" in raw
    assert "admin off" in raw and "trusted_proxies" not in raw
    assert "@@" not in raw


@pytest.mark.parametrize(
    "address,cidr,peer",
    [
        ("8.8.8.8", "10.40.50.0/24", "10.40.50.9"),
        ("10.20.30.2", "10.40.0.0/16", "10.40.50.9"),
        ("10.20.30.2", "10.40.50.0/24", "10.40.51.9"),
        ("10.20.30.2", "10.40.50.2/24", "10.40.50.9"),
        ("10.20.30.2\nadmin", "10.40.50.0/24", "10.40.50.9"),
        ("127.0.0.1", "10.40.50.0/24", "10.40.50.9"),
    ],
)
def test_proxy_rejects_invalid_or_broadened_scope(address, cidr, peer):
    with pytest.raises(ValueError):
        render(address, cidr, peer)


def compose(files, replicas):
    env = {k: v for k, v in os.environ.items() if not k.startswith("CINEVAULT_DEMO_")}
    env.update(
        CINEVAULT_DEMO_RUN="fixture-demonstration",
        CINEVAULT_DEMO_APP_REPLICAS=str(replicas),
    )

    def flags(flag):
        return [arg for file in files for arg in (flag, file)]

    stack = subprocess.run(
        ["docker", "stack", "config", *flags("-c")],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert stack.returncode == 0, stack.stderr
    result = subprocess.run(
        [
            "docker",
            "compose",
            "--env-file",
            os.devnull,
            *flags("-f"),
            "config",
            "--format",
            "json",
            "--no-path-resolution",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.skipif(shutil.which("docker") is None, reason="Docker CLI required")
@pytest.mark.parametrize("published", [False, True])
def test_manifest_preserves_three_internal_tiers_and_only_proxy_ingress(published):
    files = [BASE, OPENVPN] if published else [BASE]
    spec = compose(files, replicas=int(published))
    services = spec["services"]
    assert set(services) == {"mongo", "api", "web", "https"}
    proof = json.loads(
        (
            ROOT / "evidence/public/university-delivery-qualification-20261202.json"
        ).read_bytes()
    )
    assert all(
        services[role]["image"] == proof["images"][role]["registry_reference"]
        for role in ("web", "api")
    )
    for name, service in services.items():
        assert service["read_only"] and service["cap_drop"] == ["ALL"]
        assert service["deploy"]["replicas"] == (
            1 if name == "mongo" else int(published)
        )
        assert set(service["deploy"]["labels"]) >= {"cinevault.owner", "cinevault.run"}
        if name != "https" or not published:
            assert not service.get("ports")
    assert set(services["mongo"]["networks"]) == {"data"}
    assert set(services["api"]["networks"]) == {"data", "front"}
    assert set(services["web"]["networks"]) == {"front", "edge"}
    assert set(services["https"]["networks"]) == {"edge", "entry"}
    assert all(spec["networks"][name]["internal"] for name in ("data", "front", "edge"))
    assert not spec["networks"]["entry"].get("internal", False)
    assert all("encrypted" in row["driver_opts"] for row in spec["networks"].values())
    assert spec["networks"]["data"]["attachable"]
    assert not spec["networks"]["entry"].get("attachable", False)
    assert services["api"]["environment"]["MONGODB_DATABASE"] == "cinevault_demo"
    assert services["web"]["environment"]["COOKIE_SECURE"] == "true"
    assert (
        services["web"]["environment"]["CINEVAULT_DEMO_MEDIA"]
        == "/demo/demo-media.json"
    )
    media = next(v for v in services["web"]["volumes"] if v["target"] == "/demo")
    assert media["read_only"] and media["source"] == "demo_media"
    assert all(
        row["external"] and row["name"].startswith("cvdemo_")
        for row in spec["volumes"].values()
    )
    assert all(
        row["external"] and row["name"].startswith("cvdemo_")
        for row in spec["secrets"].values()
    )
    if published:
        [port] = services["https"]["ports"]
        assert (
            int(port["published"]),
            port["target"],
            port["protocol"],
            port["mode"],
        ) == (8443, 8443, "tcp", "host")
