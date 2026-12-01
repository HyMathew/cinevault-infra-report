"""Short parametrized synthetic tests for scripts/check_magnum_opus_preflight.py.

Fixtures match the real shapes returned by check_staging_image_pair.py,
check_swarm_readiness.py, and the integration source-tuple receipt.
"""

import hashlib
import json
from datetime import UTC, datetime, timedelta

import pytest

from scripts import check_magnum_opus_preflight as preflight
from scripts import check_swarm_readiness as readiness_tool

NOW = datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)
COMMITS = {
    "web": "1" * 40,
    "api": "2" * 40,
    "infra": "3" * 40,
}


def _sha256(label):
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _digest(label):
    return "sha256:" + _sha256(label)


def _real_readiness(now, *, min_docker_free_mib=4096):
    keys = {role: str(idx) * 64 for idx, role in enumerate(readiness_tool.ROLES, 1)}
    nodes = {
        role: {
            "role": role,
            "node_sha256": key,
            "active_swarm": True,
            "control": role == "manager",
            "timestamp_utc": (now - timedelta(seconds=5)).isoformat(),
            "logical_cpus": 2,
            "available_ram_bytes": 1400 * readiness_tool.MIB,
            "docker_available_disk_bytes": 6000 * readiness_tool.MIB,
            "conflicting_volumes": 0,
        }
        for role, key in keys.items()
    }
    service = {"replicas": 1, "image_digest": _digest("running-v1")}
    for role in readiness_tool.SERVICES:
        nodes[role]["observed"] = {
            "task_count": 1,
            "healthy": True,
            "image_digest": service["image_digest"],
        }
    nodes["manager"]["observed"] = {
        "members": {
            key: {
                "ready": True,
                "active": role != "manager",
                "drain": role == "manager",
                "leader": role == "manager",
                "manager": role == "manager",
                "label": role if role in readiness_tool.SERVICES else None,
            }
            for role, key in keys.items()
        },
        "services": {role: dict(service) for role in readiness_tool.SERVICES},
        "conflicts": {kind: 0 for kind in readiness_tool.MANAGER_OBJECTS},
    }
    return readiness_tool.assess(nodes, now, min_docker_free_mib=min_docker_free_mib)


def _bundle():
    digests = {"api": _digest("api-subject"), "web": _digest("web-subject")}
    images = {
        role: {
            "passed": True,
            "registry_reference": f"ghcr.io/hymathew/cinevault-{role}@{digests[role]}",
            "registry_subject_digest": digests[role],
            "provenance": {
                "source_commit": COMMITS[role],
                "signature_verified": True,
                "source_ref": preflight.QUALIFICATION_REF,
            },
        }
        for role in ("api", "web")
    }
    return {
        "candidate": {"commits": dict(COMMITS), "expected_digests": digests},
        "image_pair": {
            "passed": True,
            "verified_at_utc": (NOW - timedelta(minutes=20)).isoformat(),
            "images": images,
            "compose_environment": {
                "CINEVAULT_STAGE_API_IMAGE": images["api"]["registry_reference"],
                "CINEVAULT_STAGE_WEB_IMAGE": images["web"]["registry_reference"],
            },
        },
        "readiness": _real_readiness(NOW - timedelta(minutes=10)),
        "integration": {
            "scope": "Synthetic source-tuple integration receipt",
            "verified_at_utc": (NOW - timedelta(minutes=15)).isoformat(),
            "manifest_sha256": _sha256("manifest"),
            "receipt_sha256": _sha256("receipt"),
            "verifier_sha256": _sha256("verifier"),
            "commits": dict(COMMITS),
        },
    }


def _write_bundle(tmp_path, bundle):
    paths = {}
    for name, payload in bundle.items():
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
        paths[name] = path
    return paths


def _run(paths, capsys, *extra):
    argv = [
        "--candidate",
        str(paths["candidate"]),
        "--image-pair-receipt",
        str(paths["image_pair"]),
        "--readiness-receipt",
        str(paths["readiness"]),
        "--integration-receipt",
        str(paths["integration"]),
        "--now-utc",
        NOW.isoformat(),
        *extra,
    ]
    code = preflight.main(argv)
    return code, json.loads(capsys.readouterr().out)


def test_preflight_passes_with_real_upstream_formats(tmp_path, capsys):
    bundle = _bundle()
    assert "infra_commit" not in bundle["readiness"]
    assert "deployment_disk_budget_established" not in bundle["readiness"]
    paths = _write_bundle(tmp_path, bundle)

    code, out = _run(paths, capsys, "--min-docker-free-mib", "4096")
    assert code == 0
    assert out["passed"] is True
    assert out["status"] == "PREFLIGHT_RECEIPTS_CONSISTENT"
    assert out["scope"] == "offline_source_receipt_consistency_check"
    assert out["data_restore_proven"] is False
    assert out["deployment_authorized"] is False
    assert out["errors"] == []
    for name in ("image_pair", "readiness", "integration"):
        expected_sha = hashlib.sha256(paths[name].read_bytes()).hexdigest()
        assert out["receipts"][name]["sha256"] == expected_sha
        assert out["receipts"][name]["age_seconds"] > 0

    high_code, high_out = _run(paths, capsys, "--min-docker-free-mib", "8192")
    assert high_code == 1 and high_out["passed"] is False


@pytest.mark.parametrize(
    "case",
    [
        "image_commit",
        "image_digest",
        "role_swap",
        "duplicate_digests",
        "integration_infra_commit",
    ],
)
def test_divergent_identity_is_blocked(tmp_path, capsys, case):
    bundle = _bundle()
    if case == "image_commit":
        bundle["image_pair"]["images"]["api"]["provenance"]["source_commit"] = "9" * 40
    elif case == "image_digest":
        other = _digest("other-web")
        bundle["image_pair"]["images"]["web"]["registry_subject_digest"] = other
        ref = f"ghcr.io/hymathew/cinevault-web@{other}"
        bundle["image_pair"]["images"]["web"]["registry_reference"] = ref
        bundle["image_pair"]["compose_environment"]["CINEVAULT_STAGE_WEB_IMAGE"] = ref
    elif case == "role_swap":
        env = bundle["image_pair"]["compose_environment"]
        env["CINEVAULT_STAGE_API_IMAGE"], env["CINEVAULT_STAGE_WEB_IMAGE"] = (
            env["CINEVAULT_STAGE_WEB_IMAGE"],
            env["CINEVAULT_STAGE_API_IMAGE"],
        )
    elif case == "duplicate_digests":
        same = bundle["candidate"]["expected_digests"]["api"]
        bundle["candidate"]["expected_digests"]["web"] = same
        ref = f"ghcr.io/hymathew/cinevault-web@{same}"
        bundle["image_pair"]["images"]["web"]["registry_subject_digest"] = same
        bundle["image_pair"]["images"]["web"]["registry_reference"] = ref
        bundle["image_pair"]["compose_environment"]["CINEVAULT_STAGE_WEB_IMAGE"] = ref
    else:
        bundle["integration"]["commits"]["infra"] = "9" * 40
    code, out = _run(_write_bundle(tmp_path, bundle), capsys)
    assert (
        code == 1 and out["passed"] is False and out["deployment_authorized"] is False
    )


@pytest.mark.parametrize("case", ["v1_api_commit", "v1_web_commit", "v1_source_ref"])
def test_v1_identity_is_blocked(tmp_path, capsys, case):
    bundle = _bundle()
    if case == "v1_api_commit":
        sha = "6a86f2e" + "0" * 33
        bundle["candidate"]["commits"]["api"] = sha
        bundle["image_pair"]["images"]["api"]["provenance"]["source_commit"] = sha
        bundle["integration"]["commits"]["api"] = sha
    elif case == "v1_web_commit":
        sha = "f3d10cb" + "0" * 33
        bundle["candidate"]["commits"]["web"] = sha
        bundle["image_pair"]["images"]["web"]["provenance"]["source_commit"] = sha
        bundle["integration"]["commits"]["web"] = sha
    else:
        bundle["image_pair"]["images"]["api"]["provenance"]["source_ref"] = (
            "refs/heads/master"
        )
    code, out = _run(_write_bundle(tmp_path, bundle), capsys)
    assert code == 1 and out["passed"] is False


@pytest.mark.parametrize(
    "case",
    [
        "stale_image_pair",
        "stale_readiness",
        "stale_integration",
        "future_readiness",
        "naive_integration",
    ],
)
def test_stale_or_invalid_timestamp_is_blocked(tmp_path, capsys, case):
    bundle = _bundle()
    stale = (NOW - timedelta(hours=25)).isoformat()
    if case == "stale_image_pair":
        bundle["image_pair"]["verified_at_utc"] = stale
    elif case == "stale_readiness":
        bundle["readiness"]["checked_at_utc"] = stale
    elif case == "stale_integration":
        bundle["integration"]["verified_at_utc"] = stale
    elif case == "future_readiness":
        bundle["readiness"]["checked_at_utc"] = (NOW + timedelta(minutes=5)).isoformat()
    else:
        bundle["integration"]["verified_at_utc"] = "2026-12-01T11:45:00"
    code, out = _run(_write_bundle(tmp_path, bundle), capsys)
    assert code == 1 and out["passed"] is False


@pytest.mark.parametrize(
    "case",
    [
        "image_pair_failed",
        "image_entry_failed",
        "signature_failed",
        "readiness_failed",
        "missing_disk_policy",
        "disk_check_false",
        "integration_failed",
    ],
)
def test_upstream_failure_is_blocked(tmp_path, capsys, case):
    bundle = _bundle()
    if case == "image_pair_failed":
        bundle["image_pair"]["passed"] = False
    elif case == "image_entry_failed":
        bundle["image_pair"]["images"]["web"]["passed"] = False
    elif case == "signature_failed":
        bundle["image_pair"]["images"]["web"]["provenance"]["signature_verified"] = (
            False
        )
    elif case == "readiness_failed":
        bundle["readiness"]["passed"] = False
    elif case == "missing_disk_policy":
        bundle["readiness"] = _real_readiness(
            NOW - timedelta(minutes=10), min_docker_free_mib=None
        )
    elif case == "disk_check_false":
        bundle["readiness"]["checks"]["api_disk"] = False
    else:
        bundle["integration"]["passed"] = False
    code, out = _run(_write_bundle(tmp_path, bundle), capsys)
    assert code == 1 and out["passed"] is False


@pytest.mark.parametrize(
    "case",
    ["missing_file", "invalid_json", "duplicate_key", "non_object_json", "reused_path"],
)
def test_unreadable_receipt_is_blocked(tmp_path, capsys, case):
    paths = _write_bundle(tmp_path, _bundle())
    if case == "missing_file":
        paths["integration"].unlink()
    elif case == "invalid_json":
        paths["image_pair"].write_text("{broken", encoding="utf-8")
    elif case == "duplicate_key":
        paths["readiness"].write_text(
            '{"passed": true, "passed": true}', encoding="utf-8"
        )
    elif case == "non_object_json":
        paths["candidate"].write_text("[]", encoding="utf-8")
    else:
        paths["integration"] = paths["readiness"]
    code, out = _run(paths, capsys)
    assert code == 1 and out["passed"] is False
