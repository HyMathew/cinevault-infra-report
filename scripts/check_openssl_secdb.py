"""Offline Alpine SECDB coverage checker for the five CineVault OpenSSL CVEs."""

import argparse
import hashlib
import json
from pathlib import Path

ADVISORIES = (
    "CVE-2026-107493",
    "CVE-2026-107494",
    "CVE-2026-121482",
    "CVE-2026-124709",
    "CVE-2026-84786",
)
EXPECTED_META = (("distroversion", "v3.24"), ("reponame", "main"))
TARGET_ARCH = "x86_64"
MAX_BYTES = 16 * 1024 * 1024


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate_json_key")
    return result


def _reject_constant(token):
    raise ValueError(f"invalid_json_constant:{token}")


def _extract_secfixes(doc, errors):
    packages = doc.get("packages")
    if not isinstance(packages, list):
        return errors.append("invalid_packages_list")
    matches = []
    for item in packages:
        pkg = item.get("pkg") if isinstance(item, dict) else None
        if not isinstance(pkg, dict) or not isinstance(pkg.get("name"), str):
            return errors.append("invalid_package_entry")
        if pkg["name"] == "openssl":
            matches.append(pkg)
    if len(matches) != 1:
        return errors.append("openssl_missing" if not matches else "openssl_duplicate")
    secfixes = matches[0].get("secfixes")
    if not isinstance(secfixes, dict) or any(
        not isinstance(ver, str)
        or not ver.strip()
        or not isinstance(cves, list)
        or any(not isinstance(c, str) or not c.strip() for c in cves)
        for ver, cves in secfixes.items()
    ):
        return errors.append("invalid_secfixes")
    return secfixes


def assess(path):
    errors, sha256, doc = [], None, None
    observed = {"distroversion": None, "reponame": None, "archs_includes_x86_64": None}
    documented = {cve: [] for cve in ADVISORIES}
    try:
        if path.is_symlink() or not path.is_file():
            raise ValueError("missing_or_non_regular_file")
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if not raw or len(raw) > MAX_BYTES:
            raise ValueError("empty_or_oversized_file")
        sha256 = hashlib.sha256(raw).hexdigest()
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
        if not isinstance(parsed, dict):
            raise TypeError("root_not_object")
        doc = parsed
    except (OSError, UnicodeError, TypeError, ValueError, RecursionError) as exc:
        errors.append(f"unreadable_secdb:{exc}")
    if doc is not None:
        for key, expected in EXPECTED_META:
            if key in doc:
                observed[key] = doc[key]
                if doc[key] != expected:
                    errors.append(f"unexpected_{key}")
        if "archs" in doc:
            archs = doc["archs"]
            ok = (
                isinstance(archs, list)
                and TARGET_ARCH in archs
                and all(isinstance(a, str) for a in archs)
            )
            observed["archs_includes_x86_64"] = ok
            if not ok:
                errors.append(f"missing_target_arch:{TARGET_ARCH}")
        secfixes = _extract_secfixes(doc, errors)
        if secfixes is not None:
            for version, entries in secfixes.items():
                tokens = {tok for entry in entries for tok in entry.split()}
                for cve in ADVISORIES:
                    if cve in tokens and version not in documented[cve]:
                        documented[cve].append(version)
    missing = [cve for cve in ADVISORIES if not documented[cve]]
    complete = not errors and not missing
    status = (
        "secdb_invalid"
        if errors
        else ("upstream_coverage_complete" if complete else "upstream_coverage_partial")
    )
    return {
        "scope": "upstream_alpine_secdb_coverage_only",
        "status": status,
        "complete_upstream_coverage": complete,
        "release_gate_cleared": False,
        "input_file": path.name,
        "input_sha256": sha256,
        "observed": observed,
        "documented_versions": documented,
        "missing_advisories": missing,
        "errors": errors,
    }, (0 if complete else 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("secdb", type=Path, help="Local Alpine SECDB JSON file path")
    report, code = assess(parser.parse_args(argv).secdb)
    print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
