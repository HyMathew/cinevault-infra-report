"""Stdlib tests for scripts/check_openssl_secdb.py."""

import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from scripts import check_openssl_secdb as secdb

ALL_FIVE = list(secdb.ADVISORIES)
DEC1_COVERED = ["CVE-2026-107493", "CVE-2026-124709"]
DEC1_MISSING = ["CVE-2026-107494", "CVE-2026-121482", "CVE-2026-84786"]


def _payload(
    secfixes, *, include_meta=True, distroversion="v3.24", reponame="main", archs=None
):
    doc = {
        "packages": [
            {"pkg": {"name": "zlib", "secfixes": {"1.3.1-r0": ["CVE-2023-45853"]}}},
            {"pkg": {"name": "openssl", "secfixes": secfixes}},
        ]
    }
    if include_meta:
        doc["distroversion"] = distroversion
        doc["reponame"] = reponame
        doc["archs"] = ["aarch64", "x86_64"] if archs is None else archs
    return doc


class TestOpenSSLSecdb(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _write_raw(self, name, raw):
        target = self.root / name
        target.write_bytes(raw)
        return target

    def _write_json(self, name, payload):
        raw = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
        return self._write_raw(name, raw), hashlib.sha256(raw).hexdigest()

    def _run_cli(self, path):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = secdb.main([str(path)])
        return code, json.loads(buf.getvalue())

    def test_partial_two_of_five_coverage_returns_nonzero(self):
        path, digest = self._write_json(
            "v3.24-main.json", _payload({"3.5.9-r2": DEC1_COVERED})
        )
        code, report = self._run_cli(path)
        self.assertEqual(code, 1)
        self.assertEqual(report["scope"], "upstream_alpine_secdb_coverage_only")
        self.assertEqual(report["status"], "upstream_coverage_partial")
        self.assertFalse(report["complete_upstream_coverage"])
        self.assertFalse(report["release_gate_cleared"])
        self.assertEqual(report["input_sha256"], digest)
        self.assertEqual(
            report["observed"],
            {
                "distroversion": "v3.24",
                "reponame": "main",
                "archs_includes_x86_64": True,
            },
        )
        self.assertEqual(report["documented_versions"]["CVE-2026-107493"], ["3.5.9-r2"])
        self.assertEqual(report["documented_versions"]["CVE-2026-124709"], ["3.5.9-r2"])
        for cve in DEC1_MISSING:
            self.assertEqual(report["documented_versions"][cve], [])
        self.assertEqual(report["missing_advisories"], DEC1_MISSING)
        self.assertEqual(report["errors"], [])

    def test_complete_five_of_five_coverage_with_metadata_and_minimal_fixture(self):
        secfixes = {
            "3.5.9-r2": ["CVE-2026-107493", "CVE-2026-124709 GHSA-placeholder"],
            "3.5.9-r3": ["CVE-2026-107494", "CVE-2026-121482", "CVE-2026-84786"],
        }
        full_path, full_sha = self._write_json(
            "full.json", _payload(secfixes, include_meta=True)
        )
        code, report = self._run_cli(full_path)
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "upstream_coverage_complete")
        self.assertTrue(report["complete_upstream_coverage"])
        self.assertFalse(report["release_gate_cleared"])
        self.assertEqual(report["input_sha256"], full_sha)
        self.assertEqual(report["missing_advisories"], [])
        self.assertEqual(report["documented_versions"]["CVE-2026-124709"], ["3.5.9-r2"])
        self.assertEqual(report["documented_versions"]["CVE-2026-84786"], ["3.5.9-r3"])
        self.assertEqual(report["errors"], [])

        minimal_path, minimal_sha = self._write_json(
            "minimal.json", _payload(secfixes, include_meta=False)
        )
        code_min, report_min = self._run_cli(minimal_path)
        self.assertEqual(code_min, 0)
        self.assertEqual(report_min["input_sha256"], minimal_sha)
        self.assertEqual(
            report_min["observed"],
            {"distroversion": None, "reponame": None, "archs_includes_x86_64": None},
        )
        self.assertFalse(report_min["release_gate_cleared"])

    def test_missing_file_and_directory_fail_nonzero(self):
        missing = self.root / "absent.json"
        code, report = self._run_cli(missing)
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "secdb_invalid")
        self.assertIsNone(report["input_sha256"])
        self.assertEqual(report["missing_advisories"], ALL_FIVE)
        self.assertTrue(report["errors"])

        code_dir, report_dir = self._run_cli(self.root)
        self.assertEqual(code_dir, 1)
        self.assertEqual(report_dir["status"], "secdb_invalid")
        self.assertIsNone(report_dir["input_sha256"])

    def test_malformed_json_and_schema_fail_nonzero(self):
        cases = {
            "syntax.json": b"{not valid json",
            "duplicate_key.json": b'{"packages": [], "packages": []}',
            "nan.json": b'{"packages": NaN}',
            "list_root.json": b"[]",
            "missing_packages.json": b'{"distroversion": "v3.24"}',
            "bad_pkg_entry.json": b'{"packages": [{"pkg": "openssl"}]}',
            "no_openssl.json": b'{"packages": [{"pkg": {"name": "zlib", "secfixes": {}}}]}',
            "dup_openssl.json": json.dumps(
                {
                    "packages": [
                        {
                            "pkg": {
                                "name": "openssl",
                                "secfixes": {"3.5.9-r2": ALL_FIVE},
                            }
                        },
                        {
                            "pkg": {
                                "name": "openssl",
                                "secfixes": {"3.5.9-r2": ALL_FIVE},
                            }
                        },
                    ]
                }
            ).encode("utf-8"),
            "bad_secfixes_type.json": b'{"packages": [{"pkg": {"name": "openssl", "secfixes": []}}]}',
            "bad_secfixes_val.json": b'{"packages": [{"pkg": {"name": "openssl", "secfixes": {"3.5.9-r2": [123]}}}]}',
        }
        for filename, raw in cases.items():
            with self.subTest(case=filename):
                path = self._write_raw(filename, raw)
                code, report = self._run_cli(path)
                self.assertEqual(code, 1)
                self.assertEqual(report["status"], "secdb_invalid")
                self.assertFalse(report["complete_upstream_coverage"])
                self.assertFalse(report["release_gate_cleared"])
                self.assertEqual(
                    report["input_sha256"], hashlib.sha256(raw).hexdigest()
                )
                self.assertTrue(report["errors"])

    def test_mismatched_branch_repo_or_arch_fails_even_with_five_of_five(self):
        secfixes = {"3.5.9-r2": ALL_FIVE}
        mismatches = [
            (
                "edge.json",
                _payload(secfixes, distroversion="edge"),
                "unexpected_distroversion",
            ),
            (
                "community.json",
                _payload(secfixes, reponame="community"),
                "unexpected_reponame",
            ),
            (
                "no_x86_64.json",
                _payload(secfixes, archs=["aarch64"]),
                "missing_target_arch:x86_64",
            ),
        ]
        for filename, payload, expected_error in mismatches:
            with self.subTest(case=filename):
                path, _ = self._write_json(filename, payload)
                code, report = self._run_cli(path)
                self.assertEqual(code, 1)
                self.assertEqual(report["status"], "secdb_invalid")
                self.assertFalse(report["complete_upstream_coverage"])
                self.assertIn(expected_error, report["errors"])


if __name__ == "__main__":
    unittest.main()
