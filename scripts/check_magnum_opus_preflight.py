"""Offline consistency and freshness check for CineVault Magnum Opus source receipts.

Cross-checks existing JSON receipts from scripts/check_staging_image_pair.py,
scripts/check_swarm_readiness.py, and the integration source-tuple receipt against a
candidate file. Proves neither data restoration nor deployment authorization.
"""

import argparse
import hashlib
import json
import math
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

APP_ROLES = ("api", "web")
TRIPLET_ROLES = ("web", "api", "infra")
SWARM_ROLES = ("web", "api", "manager")
DISK_CHECKS = ("web_disk", "api_disk", "manager_disk")
INTEGRATION_HASHES = ("manifest_sha256", "receipt_sha256", "verifier_sha256")
QUALIFICATION_REF = "refs/heads/quality/cinevault-v2"
V1_PREFIXES = {"api": "6a86f2e", "web": "f3d10cb"}
SHA40 = re.compile(r"[0-9a-f]{40}")
SHA256_HEX = re.compile(r"[0-9a-f]{64}")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
MAX_JSON_BYTES = 1024 * 1024


def _matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _is_v1(role, sha):
    prefix = V1_PREFIXES.get(role)
    return prefix is not None and isinstance(sha, str) and sha.startswith(prefix)


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def parse_utc(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        return None
    return parsed.astimezone(UTC)


def _reject_constant(token):
    raise ValueError(f"non-standard JSON constant: {token}")


def _utc_arg(value):
    parsed = parse_utc(value)
    if parsed is None:
        raise argparse.ArgumentTypeError("UTC ISO 8601 required")
    return parsed


def load_json(path, label, errors):
    try:
        if path.is_symlink() or not path.is_file():
            raise ValueError("expected an existing regular file")
        with path.open("rb") as stream:
            raw = stream.read(MAX_JSON_BYTES + 1)
        if not raw or len(raw) > MAX_JSON_BYTES:
            raise ValueError("file is empty or exceeds size limit")
        doc = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
        if not isinstance(doc, dict):
            raise ValueError("top-level JSON value must be an object")
        return doc, hashlib.sha256(raw).hexdigest()
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        errors.append(f"{label}: unreadable JSON ({exc})")
        return None, None


def check_freshness(value, label, now_utc, max_age, errors):
    parsed = parse_utc(value)
    if parsed is None:
        errors.append(f"{label}: invalid or non-UTC timestamp")
        return None
    age = now_utc - parsed
    if age < timedelta(0):
        errors.append(f"{label}: timestamp is in the future")
    elif age > max_age:
        errors.append(f"{label}: timestamp exceeds maximum age")
    return round(age.total_seconds(), 3)


def check_commits(mapping, label, errors):
    if not isinstance(mapping, dict) or set(mapping) != set(TRIPLET_ROLES):
        errors.append(f"{label}: commits must define exact keys web, api, infra")
        return None
    if not all(_matches(SHA40, mapping[role]) for role in TRIPLET_ROLES):
        errors.append(f"{label}: commits must be full 40-hex SHAs")
        return None
    if any(_is_v1(role, mapping[role]) for role in APP_ROLES):
        errors.append(f"{label}: historical v1 commit rejected")
        return None
    if len(set(mapping.values())) != len(TRIPLET_ROLES):
        errors.append(f"{label}: web, api, and infra commits must be distinct")
        return None
    return dict(mapping)


def check_candidate(doc, errors):
    if set(doc) != {"commits", "expected_digests"}:
        errors.append("candidate: expected exact keys commits and expected_digests")
        return None, None
    commits = check_commits(doc.get("commits"), "candidate", errors)
    digests = doc.get("expected_digests")
    if (
        not isinstance(digests, dict)
        or set(digests) != set(APP_ROLES)
        or not all(_matches(DIGEST, digests[role]) for role in APP_ROLES)
        or digests["api"] == digests["web"]
    ):
        errors.append(
            "candidate: expected_digests must define distinct api/web sha256 digests"
        )
        return commits, None
    return commits, dict(digests)


def check_image_pair(doc, commits, digests, errors):
    if doc.get("passed") is not True:
        errors.append("image_pair: upstream verification did not pass")
    images, env = doc.get("images"), doc.get("compose_environment")
    env_keys = {f"CINEVAULT_STAGE_{role.upper()}_IMAGE" for role in APP_ROLES}
    if not isinstance(images, dict) or set(images) != set(APP_ROLES):
        return errors.append("image_pair: images must define exact keys api and web")
    if not isinstance(env, dict) or set(env) != env_keys:
        return errors.append(
            "image_pair: compose_environment must define api and web refs"
        )
    seen = {}
    for role in APP_ROLES:
        entry = images[role]
        if not isinstance(entry, dict) or entry.get("passed") is not True:
            errors.append(f"image_pair.{role}: upstream image check did not pass")
            continue
        digest = entry.get("registry_subject_digest")
        if not _matches(DIGEST, digest):
            errors.append(f"image_pair.{role}: invalid registry_subject_digest")
            continue
        seen[role] = digest
        ref = f"ghcr.io/hymathew/cinevault-{role}@{digest}"
        if (
            entry.get("registry_reference") != ref
            or env[f"CINEVAULT_STAGE_{role.upper()}_IMAGE"] != ref
        ):
            errors.append(f"image_pair.{role}: role or digest mismatch")
        prov = (
            entry.get("provenance") if isinstance(entry.get("provenance"), dict) else {}
        )
        if prov.get("signature_verified") is not True:
            errors.append(
                f"image_pair.{role}: signature verification is missing or failed"
            )
        commit = prov.get("source_commit")
        if not _matches(SHA40, commit) or _is_v1(role, commit):
            errors.append(f"image_pair.{role}: invalid or historical v1 source_commit")
        elif commits and commit != commits[role]:
            errors.append(f"image_pair.{role}: source_commit differs from candidate")
        if prov.get("source_ref") != QUALIFICATION_REF:
            errors.append(f"image_pair.{role}: source_ref must be {QUALIFICATION_REF}")
        if digests and digest != digests[role]:
            errors.append(
                f"image_pair.{role}: registry_subject_digest differs from candidate"
            )
    if len(seen) == 2 and seen["api"] == seen["web"]:
        errors.append("image_pair: api and web digests must be distinct")


def check_readiness(doc, min_docker_free_mib, errors):
    if doc.get("passed") is not True:
        errors.append("readiness: upstream readiness check did not pass")
    threshold = doc.get("minimum_docker_free_mib")
    if type(threshold) is not int or threshold < 1:
        errors.append("readiness: positive integer minimum_docker_free_mib is required")
    elif min_docker_free_mib is not None and threshold < min_docker_free_mib:
        errors.append("readiness: minimum_docker_free_mib is below requested floor")
    checks = doc.get("checks")
    if (
        not isinstance(checks, dict)
        or not checks
        or any(v is not True for v in checks.values())
    ):
        errors.append("readiness: upstream checks missing or failed")
    elif any(checks.get(name) is not True for name in DISK_CHECKS):
        errors.append("readiness: web_disk, api_disk, and manager_disk must be true")
    nodes = doc.get("nodes")
    if not isinstance(nodes, dict) or set(nodes) != set(SWARM_ROLES):
        errors.append("readiness: nodes must define exact keys web, api, manager")


def check_integration(doc, commits, errors):
    if "passed" in doc and doc["passed"] is not True:
        errors.append("integration: upstream integration receipt did not pass")
    if not isinstance(doc.get("scope"), str) or not doc["scope"].strip():
        errors.append("integration: non-empty scope is required")
    if not all(_matches(SHA256_HEX, doc.get(field)) for field in INTEGRATION_HASHES):
        errors.append(
            "integration: manifest_sha256, receipt_sha256, verifier_sha256 must be 64-hex"
        )
    seen = check_commits(doc.get("commits"), "integration", errors)
    if seen and commits and seen != commits:
        errors.append("integration: source commit triplet differs from candidate")


def evaluate_preflight(
    candidate_path,
    image_pair_path,
    readiness_path,
    integration_path,
    *,
    now_utc=None,
    max_age_hours=24.0,
    min_docker_free_mib=None,
):
    now = datetime.now(UTC) if now_utc is None else now_utc
    if now.tzinfo is None or now.utcoffset() != timedelta(0):
        raise ValueError("now_utc must be timezone-aware UTC")
    if (
        type(max_age_hours) not in (int, float)
        or not math.isfinite(max_age_hours)
        or max_age_hours <= 0
    ):
        raise ValueError("max_age_hours must be positive and finite")
    if min_docker_free_mib is not None and (
        type(min_docker_free_mib) is not int or min_docker_free_mib < 1
    ):
        raise ValueError("min_docker_free_mib must be a positive integer")
    paths = {
        "candidate": Path(candidate_path),
        "image_pair": Path(image_pair_path),
        "readiness": Path(readiness_path),
        "integration": Path(integration_path),
    }
    errors, docs, digests, receipts = [], {}, {}, {}
    if len({path.resolve() for path in paths.values()}) != len(paths):
        errors.append("inputs: each input must be a distinct file path")
    for label, path in paths.items():
        docs[label], digests[label] = load_json(path, label, errors)
    commits, expected_digests = (
        check_candidate(docs["candidate"], errors)
        if docs["candidate"] is not None
        else (None, None)
    )
    max_age = timedelta(hours=max_age_hours)
    for label, field in (
        ("image_pair", "verified_at_utc"),
        ("readiness", "checked_at_utc"),
        ("integration", "verified_at_utc"),
    ):
        doc = docs[label]
        ts = doc.get(field) if doc is not None else None
        age = (
            check_freshness(
                ts, f"{label}.{field}", now.astimezone(UTC), max_age, errors
            )
            if doc is not None
            else None
        )
        receipts[label] = {
            "sha256": digests[label],
            "timestamp_utc": ts if isinstance(ts, str) else None,
            "age_seconds": age,
        }
    if docs["image_pair"] is not None:
        check_image_pair(docs["image_pair"], commits, expected_digests, errors)
    if docs["readiness"] is not None:
        check_readiness(docs["readiness"], min_docker_free_mib, errors)
    if docs["integration"] is not None:
        check_integration(docs["integration"], commits, errors)
    passed = not errors
    return {
        "passed": passed,
        "status": "PREFLIGHT_RECEIPTS_CONSISTENT" if passed else "PREFLIGHT_BLOCKED",
        "scope": "offline_source_receipt_consistency_check",
        "data_restore_proven": False,
        "deployment_authorized": False,
        "checked_at_utc": now.astimezone(UTC).isoformat(),
        "receipts": receipts,
        "errors": errors,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for flag in (
        "--candidate",
        "--image-pair-receipt",
        "--readiness-receipt",
        "--integration-receipt",
    ):
        parser.add_argument(flag, type=Path, required=True)
    parser.add_argument("--now-utc", type=_utc_arg)
    parser.add_argument("--max-age-hours", type=float, default=24.0)
    parser.add_argument("--min-docker-free-mib", type=int)
    args = parser.parse_args(argv)
    try:
        result = evaluate_preflight(
            args.candidate,
            args.image_pair_receipt,
            args.readiness_receipt,
            args.integration_receipt,
            now_utc=args.now_utc,
            max_age_hours=args.max_age_hours,
            min_docker_free_mib=args.min_docker_free_mib,
        )
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(not result["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
