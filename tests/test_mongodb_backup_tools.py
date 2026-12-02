"""Offline security and reproducibility tests for operator-built mongo-tools."""

import copy
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.mongodb_backup import build_mongo_tools, install_tools, operations, streams
from tools.mongodb_backup.security import BackupError, initialize_directory

EXPECTED_BINARY_HASHES = {
    "windows": {
        "mongodump.exe": "44b5c502e1519ecdde8e007d2995b4e7f35489daca88de93089e01d21d176909",
        "mongorestore.exe": "2498f452c57b874d75b521b4b8c777fb2ea51e35c847ff4dc1941e7690749ca6",
    },
    "linux": {
        "mongodump": "317c37c5d77b29bb1edc4789187068eebbd0ed098c54598cb70596edd38b8e3c",
        "mongorestore": "29c7d2b0db648d92ef3577f97c5320387f4decd0a2fcd3f334920e203b7b8a72",
    },
}

EXPECTED_HISTORICAL_MONGO_HASHES = {
    "caa8fb254a010eff0fecb8b0c348acfebf3dc97980d6fc2bff3fc2e012344484",
    "51225270d5e5fe70ffce61489ad8865b5834ec5cdc89420d6a49ceb38d2530de",
    "3df8cafae049e723f0d54b5ba830de7f07712ec1e4170b54f18fa195e9a16136",
    "8141d9ebed3d471ba44cde593e45e9571bdb786da4fdaae8251bfa112a067980",
}


def sample_manifest(tools_version="100.20.1-cinevault.1"):
    return {
        "format": 1,
        "source_database": "cinevault",
        "created_utc": "2026-12-02T00:00:00+00:00",
        "mongo_version": "8.0.38",
        "tools_version": tools_version,
        "source_instance_sha256": "f" * 64,
        "inventory": {
            "revision": 6,
            "collections": {
                "coordination": {
                    "count": 1,
                    "documents_sha256": "0" * 64,
                    "options_sha256": "1" * 64,
                    "indexes_sha256": "2" * 64,
                    "index_count": 1,
                }
            },
        },
    }


def make_synthetic_operator_lock(directory, binary_payloads):
    patch_bytes = (
        b"diff --git a/go.mod b/go.mod\n"
        b"--- a/go.mod\n"
        b"+++ b/go.mod\n"
        b"@@ -1 +1 @@\n"
        b"-module example.test/old\n"
        b"+module example.test/new\n"
    )
    patch_path = directory / "mongo-tools-100.20.1-security.patch"
    patch_path.write_bytes(patch_bytes)

    lock = copy.deepcopy(build_mongo_tools.load_operator_lock())
    lock["patch"]["sha256"] = hashlib.sha256(patch_bytes).hexdigest()
    for target_name, items in binary_payloads.items():
        for filename, payload in items.items():
            lock["build"]["targets"][target_name]["binaries"][filename]["sha256"] = (
                hashlib.sha256(payload).hexdigest()
            )
    lock_path = directory / "operator-build.lock.json"
    lock_path.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    return lock_path, lock, patch_path


def make_synthetic_age_archive(directory, system, *, age_bytes, keygen_bytes):
    if system == "windows":
        filename = "age-v1.3.2-windows-amd64.zip"
        archive_path = directory / filename
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr("age/age.exe", age_bytes)
            archive.writestr("age/age-keygen.exe", keygen_bytes)
            archive.writestr("age/LICENSE", b"BSD-3-Clause synthetic notice\n")
        age_name, keygen_name = "age.exe", "age-keygen.exe"
    else:
        filename = "age-v1.3.2-linux-amd64.tar.gz"
        archive_path = directory / filename
        with tarfile.open(archive_path, "w:gz") as archive:
            for member_name, data in (
                ("age/age", age_bytes),
                ("age/age-keygen", keygen_bytes),
                ("age/LICENSE", b"BSD-3-Clause synthetic notice\n"),
            ):
                info = tarfile.TarInfo(member_name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
        age_name, keygen_name = "age", "age-keygen"

    archive_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    spec = {
        "label": "age-" + system,
        "url": "https://github.com/FiloSottile/age/releases/download/v1.3.2/" + filename,
        "sha256": archive_sha,
        "binaries": {
            age_name: {
                "member": "age/" + age_name,
                "sha256": hashlib.sha256(age_bytes).hexdigest(),
            },
            keygen_name: {
                "member": "age/" + keygen_name,
                "sha256": hashlib.sha256(keygen_bytes).hexdigest(),
            },
        },
    }
    return archive_path, spec


class LockAndPatchContractTests(unittest.TestCase):
    def test_upstream_lock_preserved_intact(self):
        upstream_path = ROOT / "tools/mongodb_backup/upstream.lock.json"
        lock = json.loads(upstream_path.read_text(encoding="utf-8"))
        self.assertEqual(lock["schema"], 1)
        self.assertEqual(lock["age"], "1.3.2")
        self.assertEqual(lock["mongodb_tools"], "100.20.0")
        self.assertEqual(lock["mongo_servers"], ["8.0.34", "8.0.38"])
        labels = {entry["label"] for entry in lock["archives"]}
        self.assertEqual(
            labels, {"age-linux", "age-windows", "mongo-windows", "mongo-ubuntu2404"}
        )
        self.assertEqual(
            streams._historical_mongo_digests(), EXPECTED_HISTORICAL_MONGO_HASHES
        )

    def test_operator_lock_and_patch_pin_exact_variant_and_hashes(self):
        lock = build_mongo_tools.load_operator_lock()
        self.assertEqual(lock["schema"], 1)
        self.assertEqual(lock["variant"], "100.20.1-cinevault.1")
        self.assertEqual(lock["distribution"], "operator-source-build")
        self.assertIs(lock["official_mongodb_binary"], False)
        self.assertEqual(
            lock["upstream_source"]["repository"],
            "https://github.com/mongodb/mongo-tools",
        )
        self.assertEqual(lock["upstream_source"]["tag"], "100.20.1")
        self.assertEqual(
            lock["upstream_source"]["annotated_tag_sha"],
            "4720c1144fc36b0959a30c2dc8a22eb88435f11e",
        )
        self.assertEqual(
            lock["upstream_source"]["commit"],
            "99fd6bc7140e31e0287a9b4ef7e03194d834c7f0",
        )
        self.assertEqual(
            lock["patch"]["qualification_commit"],
            "5005e3f987bf5c56c8e1c4a2c9adf653f7f96b7f",
        )
        self.assertEqual(
            lock["toolchain"],
            {
                "go_version": "go1.27.4",
                "gotoolchain": "local",
                "cgo_enabled": "0",
                "goarch": "amd64",
                "goamd64": "v1",
                "goproxy": "https://proxy.golang.org",
                "gosumdb": "sum.golang.org",
            },
        )
        self.assertEqual(
            lock["build"]["common_flags"],
            ["-mod=readonly", "-trimpath", "-buildvcs=false", "-p", "4"],
        )
        self.assertEqual(lock["build"]["targets"]["windows"]["buildmode"], "exe")
        self.assertTrue(lock["build"]["targets"]["windows"]["ldflags"].endswith(" -s -w"))
        self.assertEqual(lock["build"]["targets"]["linux"]["buildmode"], "pie")
        self.assertNotIn("-s", lock["build"]["targets"]["linux"]["ldflags"])
        self.assertNotIn("-w", lock["build"]["targets"]["linux"]["ldflags"])

        for target_name, expected in EXPECTED_BINARY_HASHES.items():
            for filename, expected_sha in expected.items():
                self.assertEqual(
                    lock["build"]["targets"][target_name]["binaries"][filename][
                        "sha256"
                    ],
                    expected_sha,
                )

        patch_path = build_mongo_tools.verify_patch_file(lock)
        raw_patch = patch_path.read_bytes()
        self.assertFalse(raw_patch.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", raw_patch)
        self.assertTrue(raw_patch.endswith(b"\n"))
        self.assertEqual(hashlib.sha256(raw_patch).hexdigest(), lock["patch"]["sha256"])
        text = raw_patch.decode("utf-8")
        for needle in (
            "+\tgolang.org/x/crypto v0.59.0 // indirect",
            "+\tgolang.org/x/net v0.63.0 // indirect",
            "+\tgolang.org/x/sync v0.25.0",
            "+\tgolang.org/x/sys v0.50.0 // indirect",
            "+\tgolang.org/x/term v0.48.0",
            "+\tgolang.org/x/text v0.44.0 // indirect",
        ):
            self.assertIn(needle, text)

        gitattributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn(
            "tools/mongodb_backup/mongo-tools-100.20.1-security.patch -text",
            gitattributes,
        )

    def test_patch_verification_rejects_crlf_bom_and_tampered_digest(self):
        base_lock = build_mongo_tools.load_operator_lock()
        original_bytes = (
            ROOT / "tools/mongodb_backup/mongo-tools-100.20.1-security.patch"
        ).read_bytes()

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lock_path = root / "operator-build.lock.json"
            patch_path = root / base_lock["patch"]["file"]
            lock_path.write_text(json.dumps(base_lock), encoding="utf-8")

            cases = (
                (original_bytes.replace(b"\n", b"\r\n"), "operator_patch_crlf_refused"),
                (b"\xef\xbb\xbf" + original_bytes, "operator_patch_bom_refused"),
                (original_bytes + b"\n", "operator_patch_digest_mismatch"),
            )
            for payload, expected_code in cases:
                with self.subTest(code=expected_code):
                    patch_path.write_bytes(payload)
                    with self.assertRaisesRegex(BackupError, f"^{expected_code}$"):
                        build_mongo_tools.verify_patch_file(base_lock, lock_path)

    def test_operator_lock_rejects_duplicate_keys_and_official_claim(self):
        raw = (ROOT / "tools/mongodb_backup/operator-build.lock.json").read_text(
            encoding="utf-8"
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dup = root / "dup.json"
            dup.write_text(raw.replace('"schema": 1', '"schema": 1, "schema": 1'), encoding="utf-8")
            with self.assertRaisesRegex(BackupError, "^duplicate_json_key$"):
                build_mongo_tools.load_operator_lock(dup)

            claimed_official = copy.deepcopy(build_mongo_tools.load_operator_lock())
            claimed_official["official_mongodb_binary"] = True
            official_path = root / "official.json"
            official_path.write_text(json.dumps(claimed_official), encoding="utf-8")
            with self.assertRaisesRegex(BackupError, "^operator_lock_invalid$"):
                build_mongo_tools.load_operator_lock(official_path)


class BuilderContractTests(unittest.TestCase):
    def test_builder_cli_refuses_arbitrary_go_flags_and_abbreviations(self):
        parser = build_mongo_tools.parser()
        base = ["--source-dir", "s", "--output-dir", "o", "--work-dir", "w"]
        for bad_args in (
            base + ["--goflags=-tags=evil"],
            base + ["--ldflags=-X main.VersionStr=fake"],
            base + ["--goproxy=off"],
            base + ["--gosumdb=off"],
            ["--source", "s", "--output-dir", "o", "--work-dir", "w"],
        ):
            with (
                self.subTest(args=bad_args),
                patch("sys.stderr", new_callable=io.StringIO),
                self.assertRaises(SystemExit),
            ):
                parser.parse_args(bad_args)

    def test_build_env_strips_ambient_overrides_and_enforces_sumdb_and_readonly(self):
        lock = build_mongo_tools.load_operator_lock()
        hostile_env = {
            **os.environ,
            "GOFLAGS": "-mod=mod -tags=poison",
            "GOSUMDB": "off",
            "GOPROXY": "direct",
            "GOWORK": "/tmp/evil.work",
            "GOPRIVATE": "*",
            "GONOSUMDB": "*",
            "GONOPROXY": "*",
            "GOINSECURE": "*",
            "CGO_ENABLED": "1",
            "GOTOOLCHAIN": "auto",
            "GOOS": "darwin",
            "GOARCH": "arm64",
            "GOAMD64": "v4",
        }
        with patch.dict(os.environ, hostile_env, clear=True):
            env = build_mongo_tools.build_env(
                lock,
                "linux",
                gocache=Path("/tmp/gocache"),
                gopath=Path("/tmp/gopath"),
                gomodcache=Path("/tmp/gomodcache"),
                gotmpdir=Path("/tmp/gotmp"),
            )
        self.assertEqual(env["CGO_ENABLED"], "0")
        self.assertEqual(env["GOOS"], "linux")
        self.assertEqual(env["GOARCH"], "amd64")
        self.assertEqual(env["GOAMD64"], "v1")
        self.assertEqual(env["GOTOOLCHAIN"], "local")
        self.assertEqual(env["GOPROXY"], "https://proxy.golang.org")
        self.assertEqual(env["GOSUMDB"], "sum.golang.org")
        self.assertEqual(env["GOWORK"], "off")
        self.assertEqual(env["GOFLAGS"], "")
        self.assertEqual(env["GONOSUMDB"], "")
        self.assertEqual(env["GONOPROXY"], "")
        self.assertEqual(env["GOPRIVATE"], "")
        self.assertEqual(env["GOINSECURE"], "")

    def test_build_command_matches_exact_windows_and_linux_specs(self):
        lock = build_mongo_tools.load_operator_lock()
        win_cmd = build_mongo_tools.build_command(
            Path("/usr/bin/go"), lock, "windows", "mongodump.exe", Path("/out/mongodump.exe")
        )
        self.assertEqual(
            win_cmd,
            [
                str(Path("/usr/bin/go")),
                "build",
                "-mod=readonly",
                "-trimpath",
                "-buildvcs=false",
                "-p",
                "4",
                "-buildmode=exe",
                "-ldflags=-X main.VersionStr=100.20.1-cinevault.1 -X main.GitCommit=5005e3f987bf5c56c8e1c4a2c9adf653f7f96b7f -s -w",
                "-o",
                str(Path("/out/mongodump.exe")),
                "./mongodump/main",
            ],
        )
        linux_cmd = build_mongo_tools.build_command(
            Path("/usr/bin/go"), lock, "linux", "mongorestore", Path("/out/mongorestore")
        )
        self.assertEqual(
            linux_cmd,
            [
                str(Path("/usr/bin/go")),
                "build",
                "-mod=readonly",
                "-trimpath",
                "-buildvcs=false",
                "-p",
                "4",
                "-buildmode=pie",
                "-ldflags=-X main.VersionStr=100.20.1-cinevault.1 -X main.GitCommit=5005e3f987bf5c56c8e1c4a2c9adf653f7f96b7f -buildid=",
                "-o",
                str(Path("/out/mongorestore")),
                "./mongorestore/main",
            ],
        )

    def test_verify_go_toolchain_accepts_pinned_and_rejects_wrong_versions(self):
        lock = build_mongo_tools.load_operator_lock()
        for stdout in (
            b"go version go1.27.4 windows/amd64\n",
            b"go version go1.27.4 linux/amd64\n",
        ):
            with (
                self.subTest(stdout=stdout),
                patch(
                    "tools.mongodb_backup.build_mongo_tools.subprocess.run",
                    return_value=subprocess.CompletedProcess(["go"], 0, stdout, b""),
                ) as run_mock,
            ):
                self.assertEqual(
                    build_mongo_tools.verify_go_toolchain(Path("/fake/go"), lock),
                    "go1.27.4",
                )
                self.assertEqual(run_mock.call_args.kwargs["env"]["GOTOOLCHAIN"], "local")

        for rc, stdout, code in (
            (1, b"", "go_version_failed"),
            (0, b"go version go1.27.3 windows/amd64\n", "go_version_mismatch"),
            (0, b"go version go1.27.5 linux/amd64\n", "go_version_mismatch"),
            (0, b"unexpected\n", "go_version_mismatch"),
        ):
            with (
                self.subTest(stdout=stdout, rc=rc),
                patch(
                    "tools.mongodb_backup.build_mongo_tools.subprocess.run",
                    return_value=subprocess.CompletedProcess(["go"], rc, stdout, b""),
                ),
                self.assertRaisesRegex(BackupError, f"^{code}$"),
            ):
                build_mongo_tools.verify_go_toolchain(Path("/fake/go"), lock)

    def test_verify_clean_source_accepts_pinned_commit_and_rejects_wrong_revision_or_dirty_tree(
        self,
    ):
        lock = build_mongo_tools.load_operator_lock()
        commit = lock["upstream_source"]["commit"]
        tag_sha = lock["upstream_source"]["annotated_tag_sha"]

        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "mongo-tools"
            source.mkdir()
            (source / "LICENSE.md").write_bytes(b"Apache-2.0\n")
            (source / "THIRD-PARTY-NOTICES").write_bytes(b"Notices\n")

            def fake_git_ok(git_bin, args, **_):
                if "rev-parse" in args and "--is-inside-work-tree" in args:
                    return subprocess.CompletedProcess(args, 0, b"true\n", b"")
                if "HEAD^{commit}" in args:
                    return subprocess.CompletedProcess(
                        args, 0, (commit + "\n").encode(), b""
                    )
                if "refs/tags/100.20.1" in args:
                    return subprocess.CompletedProcess(
                        args, 0, (tag_sha + "\n").encode(), b""
                    )
                if "refs/tags/100.20.1^{commit}" in args:
                    return subprocess.CompletedProcess(
                        args, 0, (commit + "\n").encode(), b""
                    )
                if "status" in args:
                    return subprocess.CompletedProcess(args, 0, b"", b"")
                if "diff" in args:
                    return subprocess.CompletedProcess(args, 0, b"", b"")
                raise AssertionError(f"Unexpected mutating git command: {args}")

            with patch(
                "tools.mongodb_backup.build_mongo_tools._run_git",
                side_effect=fake_git_ok,
            ):
                self.assertEqual(
                    build_mongo_tools.verify_clean_source(Path("/fake/git"), source, lock),
                    source,
                )

            def fake_git_wrong_commit(git_bin, args, **kw):
                if "HEAD^{commit}" in args:
                    return subprocess.CompletedProcess(args, 0, (b"0" * 40) + b"\n", b"")
                return fake_git_ok(git_bin, args, **kw)

            with (
                patch(
                    "tools.mongodb_backup.build_mongo_tools._run_git",
                    side_effect=fake_git_wrong_commit,
                ),
                self.assertRaisesRegex(BackupError, "^source_revision_mismatch$"),
            ):
                build_mongo_tools.verify_clean_source(Path("/fake/git"), source, lock)

            def fake_git_dirty(git_bin, args, **kw):
                if "status" in args:
                    return subprocess.CompletedProcess(args, 0, b" M go.mod\n", b"")
                return fake_git_ok(git_bin, args, **kw)

            with (
                patch(
                    "tools.mongodb_backup.build_mongo_tools._run_git",
                    side_effect=fake_git_dirty,
                ),
                self.assertRaisesRegex(BackupError, "^source_tree_dirty$"),
            ):
                build_mongo_tools.verify_clean_source(Path("/fake/git"), source, lock)

            def fake_git_spoofed_tag(git_bin, args, **kw):
                if "refs/tags/100.20.1" in args:
                    return subprocess.CompletedProcess(args, 0, (b"a" * 40) + b"\n", b"")
                return fake_git_ok(git_bin, args, **kw)

            with (
                patch(
                    "tools.mongodb_backup.build_mongo_tools._run_git",
                    side_effect=fake_git_spoofed_tag,
                ),
                self.assertRaisesRegex(BackupError, "^source_tag_mismatch$"),
            ):
                build_mongo_tools.verify_clean_source(Path("/fake/git"), source, lock)

    def test_build_targets_applies_patch_in_disposable_workspace_and_checks_hashes(self):
        payloads = {
            "windows": {
                "mongodump.exe": b"synthetic-windows-mongodump",
                "mongorestore.exe": b"synthetic-windows-mongorestore",
            },
            "linux": {
                "mongodump": b"synthetic-linux-mongodump",
                "mongorestore": b"synthetic-linux-mongorestore",
            },
        }
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("tools.mongodb_backup.security.windows_acl"),
        ):
            root = Path(directory)
            work = root / "work"
            work.mkdir(mode=0o700)
            source = root / "source"
            source.mkdir()
            (source / "go.mod").write_bytes(b"module example.test/old\n")
            (source / "LICENSE.md").write_bytes(b"Apache-2.0\n")
            (source / "THIRD-PARTY-NOTICES").write_bytes(b"Third-party notices\n")
            lock_path, lock, _ = make_synthetic_operator_lock(root, payloads)
            fake_go = root / "go"
            fake_git = root / "git"
            fake_go.write_bytes(b"stub")
            fake_git.write_bytes(b"stub")

            tar_buffer = io.BytesIO()
            with tarfile.open(fileobj=tar_buffer, mode="w:") as tar:
                for rel in ("go.mod", "LICENSE.md", "THIRD-PARTY-NOTICES"):
                    data = (source / rel).read_bytes()
                    info = tarfile.TarInfo(rel)
                    info.size = len(data)
                    tar.addfile(info, io.BytesIO(data))
            tar_bytes = tar_buffer.getvalue()

            observed_patch_cwds = []

            def fake_run_git(git_bin, args, cwd=None, **_):
                if "--is-inside-work-tree" in args:
                    return subprocess.CompletedProcess(args, 0, b"true\n", b"")
                if "HEAD^{commit}" in args:
                    return subprocess.CompletedProcess(
                        args, 0, (lock["upstream_source"]["commit"] + "\n").encode(), b""
                    )
                if "refs/tags/100.20.1" in args:
                    return subprocess.CompletedProcess(args, 1, b"", b"")
                if "status" in args or "diff" in args:
                    return subprocess.CompletedProcess(args, 0, b"", b"")
                if "archive" in args:
                    return subprocess.CompletedProcess(args, 0, tar_bytes, b"")
                if args and args[0] == "apply":
                    observed_patch_cwds.append(Path(cwd))
                    if "--check" not in args:
                        (Path(cwd) / "go.mod").write_bytes(b"module example.test/new\n")
                    return subprocess.CompletedProcess(args, 0, b"", b"")
                raise AssertionError(f"Unexpected git command: {args}")

            corrupt_mode = {"corrupt": True}

            def fake_subprocess_run(cmd, cwd=None, env=None, **_):
                if cmd[1] == "version":
                    return subprocess.CompletedProcess(
                        cmd, 0, b"go version go1.27.4 linux/amd64\n", b""
                    )
                if cmd[1] == "build":
                    self.assertNotEqual(Path(cwd), source)
                    self.assertEqual(
                        (Path(cwd) / "go.mod").read_bytes(), b"module example.test/new\n"
                    )
                    self.assertEqual(env["GOSUMDB"], "sum.golang.org")
                    self.assertEqual(env["GOTOOLCHAIN"], "local")
                    out_path = Path(cmd[cmd.index("-o") + 1])
                    target_name = env["GOOS"]
                    data = payloads[target_name][out_path.name]
                    if corrupt_mode["corrupt"]:
                        data = data + b"-tampered"
                    out_path.write_bytes(data)
                    return subprocess.CompletedProcess(cmd, 0, b"", b"")
                raise AssertionError(f"Unexpected subprocess command: {cmd}")

            bad_out = root / "bad-output"
            with (
                patch(
                    "tools.mongodb_backup.build_mongo_tools._run_git",
                    side_effect=fake_run_git,
                ),
                patch(
                    "tools.mongodb_backup.build_mongo_tools.subprocess.run",
                    side_effect=fake_subprocess_run,
                ),
                self.assertRaisesRegex(BackupError, "^built_binary_digest_mismatch$"),
            ):
                build_mongo_tools.build_targets(
                    source,
                    bad_out,
                    work,
                    targets=["windows", "linux"],
                    go_bin=fake_go,
                    git_bin=fake_git,
                    lock_path=lock_path,
                )
            self.assertFalse(bad_out.exists())
            self.assertEqual((source / "go.mod").read_bytes(), b"module example.test/old\n")

            corrupt_mode["corrupt"] = False
            good_out = root / "good-output"
            with (
                patch(
                    "tools.mongodb_backup.build_mongo_tools._run_git",
                    side_effect=fake_run_git,
                ),
                patch(
                    "tools.mongodb_backup.build_mongo_tools.subprocess.run",
                    side_effect=fake_subprocess_run,
                ),
            ):
                receipt = build_mongo_tools.build_targets(
                    source,
                    good_out,
                    work,
                    targets=["windows", "linux"],
                    go_bin=fake_go,
                    git_bin=fake_git,
                    lock_path=lock_path,
                )

            self.assertEqual((source / "go.mod").read_bytes(), b"module example.test/old\n")
            self.assertTrue(all(cwd != source for cwd in observed_patch_cwds))
            self.assertEqual(receipt["status"], "OPERATOR_TOOLS_BUILT_AND_VERIFIED")
            self.assertIs(receipt["official_mongodb_binary"], False)
            self.assertEqual(receipt["variant"], "100.20.1-cinevault.1")
            self.assertTrue((good_out / "BUILD-PROVENANCE.json").is_file())
            for target_name, items in payloads.items():
                for filename, data in items.items():
                    self.assertEqual((good_out / target_name / filename).read_bytes(), data)
                self.assertEqual(
                    (good_out / target_name / "LICENSE.md").read_bytes(), b"Apache-2.0\n"
                )
                self.assertEqual(
                    (good_out / target_name / "THIRD-PARTY-NOTICES").read_bytes(),
                    b"Third-party notices\n",
                )
            self.assertEqual(list(work.iterdir()), [])

    def test_export_disposable_source_rejects_traversal_and_symlinks(self):
        lock = build_mongo_tools.load_operator_lock()
        for label, builder_fn, expected_code in (
            (
                "traversal",
                lambda tar: tar.addfile(
                    tarfile.TarInfo("../escape.txt"), io.BytesIO(b"")
                ),
                "source_archive_member_invalid",
            ),
            (
                "symlink",
                lambda tar: tar.addfile(
                    self._symlink_tarinfo("link", "go.mod")
                ),
                "source_archive_unsupported_member",
            ),
        ):
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w:") as tar:
                builder_fn(tar)
            with (
                self.subTest(case=label),
                tempfile.TemporaryDirectory() as directory,
                patch(
                    "tools.mongodb_backup.build_mongo_tools._run_git",
                    return_value=subprocess.CompletedProcess(
                        ["git"], 0, buf.getvalue(), b""
                    ),
                ),
                self.assertRaisesRegex(BackupError, f"^{expected_code}$"),
            ):
                build_mongo_tools.export_disposable_source(
                    Path("/fake/git"), Path(directory), Path(directory) / "dst", lock
                )

    @staticmethod
    def _symlink_tarinfo(name, target):
        info = tarfile.TarInfo(name)
        info.type = tarfile.SYMTYPE
        info.linkname = target
        return info


class ExecutableGateTests(unittest.TestCase):
    def test_wrong_version_rejected_before_subprocess(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dump = root / "mongodump.exe"
            dump.write_bytes(b"placeholder")
            with patch("tools.mongodb_backup.streams.subprocess.run") as run_mock:
                for bad_version in ("100.20.0", "100.20.1", "99.0.0", ""):
                    with (
                        self.subTest(version=bad_version),
                        self.assertRaisesRegex(BackupError, "^tool_version_not_pinned$"),
                    ):
                        streams.executable(
                            dump,
                            bad_version,
                            role="mongodump",
                            mongo=True,
                            system="windows",
                        )
                run_mock.assert_not_called()

    def test_wrong_hash_and_historical_tool_rejected_before_subprocess(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dump = root / "mongodump.exe"
            dump.write_bytes(b"untrusted binary bytes")
            with patch("tools.mongodb_backup.streams.subprocess.run") as run_mock:
                with self.assertRaisesRegex(BackupError, "^tool_digest_mismatch$"):
                    streams.executable(
                        dump,
                        streams.TOOLS_VERSION,
                        role="mongodump",
                        mongo=True,
                        system="windows",
                    )
                run_mock.assert_not_called()

                historical_sha = next(iter(EXPECTED_HISTORICAL_MONGO_HASHES))
                with (
                    patch(
                        "tools.mongodb_backup.streams._digest_unlinked_executable",
                        return_value=historical_sha,
                    ),
                    self.assertRaisesRegex(
                        BackupError, "^historical_vulnerable_tool_refused$"
                    ),
                ):
                    streams.executable(
                        dump,
                        streams.TOOLS_VERSION,
                        role="mongodump",
                        mongo=True,
                        system="windows",
                    )
                run_mock.assert_not_called()

    def test_role_confusion_and_platform_mismatch_rejected_before_subprocess(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            restore_win = root / "mongorestore.exe"
            restore_win.write_bytes(b"win-restore")
            dump_linux = root / "mongodump"
            dump_linux.write_bytes(b"linux-dump")
            dump_win = root / "mongodump.exe"
            dump_win.write_bytes(b"win-dump")

            with patch("tools.mongodb_backup.streams.subprocess.run") as run_mock:
                with self.assertRaisesRegex(BackupError, "^tool_role_required$"):
                    streams.executable(dump_win, streams.TOOLS_VERSION, mongo=True, system="windows")

                with self.assertRaisesRegex(BackupError, "^tool_role_mismatch$"):
                    streams.executable(
                        dump_win, streams.AGE_VERSION, role="age", mongo=True, system="windows"
                    )

                with self.assertRaisesRegex(BackupError, "^unsupported_tool_role$"):
                    streams.executable(
                        dump_win, streams.TOOLS_VERSION, role="mongoexport", system="windows"
                    )

                with self.assertRaisesRegex(BackupError, "^tool_filename_mismatch$"):
                    streams.executable(
                        restore_win,
                        streams.TOOLS_VERSION,
                        role="mongodump",
                        mongo=True,
                        system="windows",
                    )

                with self.assertRaisesRegex(BackupError, "^tool_filename_mismatch$"):
                    streams.executable(
                        dump_linux,
                        streams.TOOLS_VERSION,
                        role="mongodump",
                        mongo=True,
                        system="windows",
                    )

                with self.assertRaisesRegex(BackupError, "^tool_filename_mismatch$"):
                    streams.executable(
                        dump_win,
                        streams.TOOLS_VERSION,
                        role="mongodump",
                        mongo=True,
                        system="linux",
                    )

                with self.assertRaisesRegex(BackupError, "^unsupported_tool_platform$"):
                    streams.executable(
                        dump_linux,
                        streams.TOOLS_VERSION,
                        role="mongodump",
                        mongo=True,
                        system="darwin",
                    )

                # Even if a mongorestore binary is renamed to mongodump.exe, its
                # digest does not match mongodump.exe and is rejected before subprocess.
                with (
                    patch(
                        "tools.mongodb_backup.streams._digest_unlinked_executable",
                        return_value=EXPECTED_BINARY_HASHES["windows"]["mongorestore.exe"],
                    ),
                    self.assertRaisesRegex(BackupError, "^tool_digest_mismatch$"),
                ):
                    streams.executable(
                        dump_win,
                        streams.TOOLS_VERSION,
                        role="mongodump",
                        mongo=True,
                        system="windows",
                    )
                run_mock.assert_not_called()

    def test_relative_path_and_linked_path_rejected_before_subprocess(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real_dir = root / "real"
            real_dir.mkdir()
            binary = real_dir / "mongodump.exe"
            binary.write_bytes(b"placeholder")
            link_dir = root / "linked"
            created_link = False
            if os.name == "nt":
                probe = subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(link_dir), str(real_dir)],
                    capture_output=True,
                    check=False,
                )
                created_link = probe.returncode == 0
            else:
                try:
                    link_dir.symlink_to(real_dir, target_is_directory=True)
                    created_link = True
                except OSError:
                    created_link = False
            try:
                with patch("tools.mongodb_backup.streams.subprocess.run") as run_mock:
                    with self.assertRaisesRegex(
                        BackupError, "^absolute_tool_path_required$"
                    ):
                        streams.executable(
                            Path("mongodump.exe"),
                            streams.TOOLS_VERSION,
                            role="mongodump",
                            mongo=True,
                            system="windows",
                        )
                    with self.assertRaisesRegex(BackupError, "^tool_missing$"):
                        streams.executable(
                            real_dir,
                            streams.TOOLS_VERSION,
                            role="mongodump",
                            mongo=True,
                            system="windows",
                        )
                    with (
                        patch(
                            "tools.mongodb_backup.streams.unlinked_path",
                            side_effect=BackupError("linked_path_refused"),
                        ),
                        self.assertRaisesRegex(BackupError, "^linked_path_refused$"),
                    ):
                        streams.executable(
                            binary,
                            streams.TOOLS_VERSION,
                            role="mongodump",
                            mongo=True,
                            system="windows",
                        )
                    if created_link:
                        with self.assertRaisesRegex(
                            BackupError, "^linked_path_refused$"
                        ):
                            streams.executable(
                                link_dir / "mongodump.exe",
                                streams.TOOLS_VERSION,
                                role="mongodump",
                                mongo=True,
                                system="windows",
                            )
                        with self.assertRaisesRegex(
                            BackupError, "^linked_path_refused$"
                        ):
                            streams.executable(
                                link_dir / ".." / "real" / "mongodump.exe",
                                streams.TOOLS_VERSION,
                                role="mongodump",
                                mongo=True,
                                system="windows",
                            )
                    run_mock.assert_not_called()
            finally:
                if created_link:
                    link_dir.rmdir() if os.name == "nt" else link_dir.unlink()

    def test_verified_executable_checks_version_role_and_commit_on_windows_and_linux(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for system in ("windows", "linux"):
                ext = ".exe" if system == "windows" else ""
                for role in ("age", "mongodump", "mongorestore"):
                    target_dir = root / system
                    target_dir.mkdir(exist_ok=True)
                    binary = target_dir / (role + ext)
                    binary.write_bytes(f"pinned-{system}-{role}".encode())
                    spec = streams._pinned_tool_spec(role, system)
                    if role == "age":
                        good_out = b"v1.3.2\n"
                        bad_outs = (b"v1.3.1\n", b"age v1.3.2\n")
                    else:
                        good_out = (
                            f"{role} version: 100.20.1-cinevault.1\n"
                            "git version: 5005e3f987bf5c56c8e1c4a2c9adf653f7f96b7f\n"
                            "Go version: go1.27.4\n"
                        ).encode()
                        other_role = "mongorestore" if role == "mongodump" else "mongodump"
                        bad_outs = (
                            f"{other_role} version: 100.20.1-cinevault.1\n".encode(),
                            f"{role} version: 100.20.0\n".encode(),
                            (
                                f"{role} version: 100.20.1-cinevault.1\n"
                                "git version: 0000000000000000000000000000000000000000\n"
                            ).encode(),
                            (
                                f"{role} version: 100.20.1-cinevault.1\n"
                                "Go version: go1.27.3\n"
                            ).encode(),
                        )
                    with (
                        self.subTest(system=system, role=role),
                        patch(
                            "tools.mongodb_backup.streams._digest_unlinked_executable",
                            return_value=spec["sha256"],
                        ),
                    ):
                        with patch(
                            "tools.mongodb_backup.streams.subprocess.run",
                            return_value=subprocess.CompletedProcess(
                                [str(binary), "--version"], 0, good_out, b""
                            ),
                        ) as run_mock:
                            verified = streams.executable(
                                binary,
                                spec["version"],
                                role=role,
                                mongo=role != "age",
                                system=system,
                            )
                            self.assertEqual(verified, binary)
                            run_mock.assert_called_once()

                        for bad_out in bad_outs:
                            with (
                                patch(
                                    "tools.mongodb_backup.streams.subprocess.run",
                                    return_value=subprocess.CompletedProcess(
                                        [str(binary), "--version"], 0, bad_out, b""
                                    ),
                                ),
                                self.assertRaisesRegex(
                                    BackupError, "^tool_version_not_pinned$"
                                ),
                            ):
                                streams.executable(
                                    binary,
                                    spec["version"],
                                    role=role,
                                    mongo=role != "age",
                                    system=system,
                                )


class InstallerContractTests(unittest.TestCase):
    def test_installer_refuses_without_mongo_tools_dir_or_age_only_and_refuses_conflict(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("tools.mongodb_backup.security.windows_acl"),
        ):
            root = Path(directory)
            work = root / "work"
            work.mkdir(mode=0o700)
            dest = root / "programs"
            with patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(
                    install_tools.main(
                        ["--destination", str(dest), "--work-dir", str(work)]
                    ),
                    1,
                )
            self.assertFalse(dest.exists())

            with patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(
                    install_tools.main(
                        [
                            "--destination",
                            str(dest),
                            "--work-dir",
                            str(work),
                            "--age-only",
                            "--mongo-tools-dir",
                            str(root),
                        ]
                    ),
                    1,
                )
            self.assertFalse(dest.exists())

    def test_installer_installs_verified_age_and_operator_mongo_tools_without_executing_binaries(
        self,
    ):
        payloads = {
            "windows": {
                "mongodump.exe": b"operator-win-dump",
                "mongorestore.exe": b"operator-win-restore",
            },
            "linux": {
                "mongodump": b"operator-linux-dump",
                "mongorestore": b"operator-linux-restore",
            },
        }
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("tools.mongodb_backup.security.windows_acl"),
        ):
            root = Path(directory)
            lock_path, _, _ = make_synthetic_operator_lock(root, payloads)
            for system in ("windows", "linux"):
                with self.subTest(system=system):
                    case_dir = root / system
                    case_dir.mkdir()
                    work = case_dir / "work"
                    work.mkdir(mode=0o700)
                    cache = case_dir / "cache"
                    cache.mkdir()
                    built = case_dir / "built"
                    target_built = built / system
                    target_built.mkdir(parents=True)
                    for name, data in payloads[system].items():
                        (target_built / name).write_bytes(data)
                    (target_built / "LICENSE.md").write_bytes(b"Apache-2.0\n")
                    (target_built / "THIRD-PARTY-NOTICES").write_bytes(b"Notices\n")

                    _, age_spec = make_synthetic_age_archive(
                        cache,
                        system,
                        age_bytes=f"official-age-{system}".encode(),
                        keygen_bytes=f"official-keygen-{system}".encode(),
                    )
                    upstream_lock = case_dir / "upstream.lock.json"
                    upstream_lock.write_text(
                        json.dumps({"schema": 1, "age": "1.3.2", "archives": [age_spec]}),
                        encoding="utf-8",
                    )
                    dest = case_dir / "programs"
                    with (
                        patch("tools.mongodb_backup.install_tools.LOCK", upstream_lock),
                        patch("tools.mongodb_backup.install_tools.OPERATOR_LOCK", lock_path),
                        patch(
                            "tools.mongodb_backup.install_tools._host_system",
                            return_value=system,
                        ),
                        patch(
                            "subprocess.run",
                            side_effect=AssertionError("Installer must never execute binaries"),
                        ),
                        patch("sys.stdout", new_callable=io.StringIO) as stdout,
                    ):
                        rc = install_tools.main(
                            [
                                "--destination",
                                str(dest),
                                "--work-dir",
                                str(work),
                                "--archive-directory",
                                str(cache),
                                "--mongo-tools-dir",
                                str(built),
                            ]
                        )
                    self.assertEqual(rc, 0, stdout.getvalue())
                    receipt = json.loads(stdout.getvalue())
                    self.assertEqual(receipt["status"], "PINNED_TOOLS_INSTALLED")
                    self.assertEqual(receipt["age"], "1.3.2")
                    self.assertEqual(receipt["age_source"], "upstream-official-release")
                    self.assertEqual(receipt["mongodb_tools"], "100.20.1-cinevault.1")
                    self.assertEqual(
                        receipt["mongodb_tools_source"], "operator-source-build"
                    )
                    for name, data in payloads[system].items():
                        self.assertEqual((dest / "mongodb" / name).read_bytes(), data)
                    self.assertTrue((dest / "mongodb" / "LICENSE.md").is_file())
                    self.assertTrue((dest / "mongodb" / "THIRD-PARTY-NOTICES").is_file())
                    provenance = json.loads(
                        (dest / "mongodb" / "OPERATOR-BUILD-PROVENANCE.json").read_text(
                            encoding="utf-8"
                        )
                    )
                    self.assertIs(provenance["official_mongodb_binary"], False)
                    self.assertEqual(provenance["distribution"], "operator-source-build")
                    age_bin = "age.exe" if system == "windows" else "age"
                    self.assertTrue((dest / "age" / age_bin).is_file())
                    self.assertTrue((dest / "age" / "LICENSE").is_file())

    def test_installer_refuses_historical_tool_wrong_digest_missing_notices_and_links(self):
        payloads = {
            "windows": {
                "mongodump.exe": b"operator-win-dump",
                "mongorestore.exe": b"operator-win-restore",
            },
            "linux": {
                "mongodump": b"operator-linux-dump",
                "mongorestore": b"operator-linux-restore",
            },
        }
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("tools.mongodb_backup.security.windows_acl"),
        ):
            root = Path(directory)
            lock_path, _, _ = make_synthetic_operator_lock(root, payloads)
            built = root / "built"
            built.mkdir()
            for name, data in payloads["linux"].items():
                (built / name).write_bytes(data)
            (built / "LICENSE.md").write_bytes(b"Apache-2.0\n")
            (built / "THIRD-PARTY-NOTICES").write_bytes(b"Notices\n")

            # Missing notice refused before destination creation.
            (built / "THIRD-PARTY-NOTICES").unlink()
            dest = root / "dest-missing-notice"
            with self.assertRaisesRegex(BackupError, "^missing_upstream_notice$"):
                install_tools.install_verified_mongo_tools(
                    built, dest, system="linux", lock_path=lock_path
                )
            self.assertFalse(dest.exists())
            (built / "THIRD-PARTY-NOTICES").write_bytes(b"Notices\n")

            # Wrong binary digest refused before destination creation.
            (built / "mongodump").write_bytes(b"tampered")
            dest_bad = root / "dest-bad-digest"
            with self.assertRaisesRegex(BackupError, "^operator_binary_digest_mismatch$"):
                install_tools.install_verified_mongo_tools(
                    built, dest_bad, system="linux", lock_path=lock_path
                )
            self.assertFalse(dest_bad.exists())

            # Historical 100.20.0 binary digest explicitly refused.
            dest_hist = root / "dest-historical"
            with (
                patch(
                    "tools.mongodb_backup.install_tools._historical_mongo_digests",
                    return_value=frozenset(
                        {hashlib.sha256(b"tampered").hexdigest()}
                    ),
                ),
                self.assertRaisesRegex(
                    BackupError, "^historical_vulnerable_tool_refused$"
                ),
            ):
                install_tools.install_verified_mongo_tools(
                    built, dest_hist, system="linux", lock_path=lock_path
                )
            self.assertFalse(dest_hist.exists())

    def test_installer_age_only_mode_installs_official_age_only(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("tools.mongodb_backup.security.windows_acl"),
        ):
            root = Path(directory)
            work = root / "work"
            work.mkdir(mode=0o700)
            cache = root / "cache"
            cache.mkdir()
            _, age_spec = make_synthetic_age_archive(
                cache,
                "linux",
                age_bytes=b"official-age-linux",
                keygen_bytes=b"official-keygen-linux",
            )
            upstream_lock = root / "upstream.lock.json"
            upstream_lock.write_text(
                json.dumps({"schema": 1, "age": "1.3.2", "archives": [age_spec]}),
                encoding="utf-8",
            )
            dest = root / "programs"
            with (
                patch("tools.mongodb_backup.install_tools.LOCK", upstream_lock),
                patch(
                    "tools.mongodb_backup.install_tools._host_system",
                    return_value="linux",
                ),
                patch("sys.stdout", new_callable=io.StringIO) as stdout,
            ):
                rc = install_tools.main(
                    [
                        "--destination",
                        str(dest),
                        "--work-dir",
                        str(work),
                        "--archive-directory",
                        str(cache),
                        "--age-only",
                    ]
                )
            self.assertEqual(rc, 0, stdout.getvalue())
            receipt = json.loads(stdout.getvalue())
            self.assertEqual(receipt["status"], "PINNED_AGE_INSTALLED")
            self.assertIsNone(receipt["mongodb_tools"])
            self.assertTrue((dest / "age" / "age").is_file())
            self.assertFalse((dest / "mongodb").exists())


class ManifestAndOperationsCompatibilityTests(unittest.TestCase):
    def test_historical_100_20_0_and_new_variant_manifests_accepted_unknown_rejected(self):
        self.assertEqual(streams.TOOLS_VERSION, "100.20.1-cinevault.1")
        self.assertEqual(streams.AGE_VERSION, "v1.3.2")

        for version in ("100.20.0", "100.20.1-cinevault.1"):
            with self.subTest(accepted_version=version):
                value = sample_manifest(version)
                framed = streams.header(value)
                self.assertEqual(streams.read_header(io.BytesIO(framed)), value)

        for bad_version in (
            "100.20.1",
            "100.20.0-cinevault.1",
            "100.19.0",
            "older",
            "",
            100,
            True,
            None,
        ):
            with (
                self.subTest(rejected_version=bad_version),
                self.assertRaisesRegex(BackupError, "^unsupported_manifest_version$"),
            ):
                streams.validate_manifest(sample_manifest(bad_version))

        # Other manifest invariants remain unchanged.
        bad_server = sample_manifest("100.20.1-cinevault.1")
        bad_server["mongo_version"] = "8.0.39"
        with self.assertRaisesRegex(BackupError, "^unsupported_mongo_version$"):
            streams.validate_manifest(bad_server)

        extra_field = sample_manifest("100.20.1-cinevault.1")
        extra_field["unexpected"] = True
        with self.assertRaisesRegex(BackupError, "^invalid_manifest$"):
            streams.validate_manifest(extra_field)

    def test_backup_emits_new_tools_version_and_pins_mongodump_role(self):
        captured = {}

        class FakeContext:
            def __init__(self, value):
                self.value = value

            def __enter__(self):
                return self.value

            def __exit__(self, *_):
                return False

        def fake_encrypt_dump(age, recipients, dump_args, manifest, output, deadline):
            captured["manifest"] = manifest
            captured["dump_args"] = dump_args
            return 128, "a" * 64

        fake_mongo = SimpleNamespace(
            connect=lambda config: FakeContext(config),
            version=lambda client: "8.0.38",
            instance_digest=lambda value: "f" * 64,
            frozen=lambda source, freezer, db, sec: FakeContext(
                {
                    "inventory": sample_manifest()["inventory"],
                    "instance": {"replica_set": "rs", "process_id": "pid"},
                    "deadline": 1e12,
                    "freeze_seconds": 0.1,
                }
            ),
        )
        args = SimpleNamespace(
            database="cinevault",
            source_config=Path("/keys/source.json"),
            freeze_config=Path("/keys/freeze.json"),
            recipients_file=Path("/keys/recipients.txt"),
            output=Path("/backups/new.cvmb.age"),
            mongodump=Path("/programs/mongodb/mongodump"),
            freeze_seconds=30,
            timeout=60,
        )
        with (
            patch.dict(sys.modules, {"tools.mongodb_backup.mongo": fake_mongo}),
            patch("tools.mongodb_backup.operations.external_identity"),
            patch(
                "tools.mongodb_backup.operations.private_config",
                side_effect=[
                    ({"uri": "src"}, ("ep", {}), ("auth", "reader"), Path("/w/src.json")),
                    ({"uri": "frz"}, ("ep", {}), ("auth", "freezer"), Path("/w/frz.json")),
                ],
            ),
            patch(
                "tools.mongodb_backup.operations.executable",
                return_value=Path("/programs/mongodb/mongodump"),
            ) as exec_mock,
            patch("tools.mongodb_backup.operations.read_private", return_value=b"key"),
            patch("tools.mongodb_backup.operations.key_lines", return_value=b"key\n"),
            patch(
                "tools.mongodb_backup.operations.write_private",
                return_value=Path("/w/recipients.txt"),
            ),
            patch(
                "tools.mongodb_backup.operations.encrypted_output",
                return_value=FakeContext(io.BytesIO()),
            ),
            patch(
                "tools.mongodb_backup.operations.encrypt_dump",
                side_effect=fake_encrypt_dump,
            ),
            patch(
                "tools.mongodb_backup.operations.digest_file", return_value="b" * 64
            ),
        ):
            receipt = operations.backup(args, age=Path("/programs/age/age"), work=Path("/w"))

        self.assertEqual(receipt["status"], "ENCRYPTED_BACKUP_CREATED")
        self.assertEqual(captured["manifest"]["tools_version"], "100.20.1-cinevault.1")
        exec_mock.assert_called_once_with(
            Path("/programs/mongodb/mongodump"),
            "100.20.1-cinevault.1",
            role="mongodump",
            mongo=True,
        )

    def test_restore_accepts_historical_manifest_and_pins_mongorestore_role(self):
        class FakeContext:
            def __init__(self, value):
                self.value = value

            def __enter__(self):
                return self.value

            def __exit__(self, *_):
                return False

        historical = sample_manifest("100.20.0")
        streams.validate_manifest(historical)
        fake_mongo = SimpleNamespace(
            connect=lambda config: FakeContext("target-client"),
            claim_target=lambda client, db, manifest, op: "target-db",
            finish_target=lambda db, inventory, op, deadline: None,
        )
        args = SimpleNamespace(
            command="restore",
            database="cinevault_restore",
            input=Path("/backups/historical.cvmb.age"),
            identity_file=Path("/keys/identity.txt"),
            target_config=Path("/keys/target.json"),
            mongorestore=Path("/programs/mongodb/mongorestore"),
            expected_sha256="c" * 64,
            timeout=60,
        )
        with (
            patch.dict(sys.modules, {"tools.mongodb_backup.mongo": fake_mongo}),
            patch("tools.mongodb_backup.operations.external_identity"),
            patch("tools.mongodb_backup.operations.read_private", return_value=b"id"),
            patch("tools.mongodb_backup.operations.key_lines", return_value=b"id\n"),
            patch(
                "tools.mongodb_backup.operations.write_private",
                return_value=Path("/w/identity.txt"),
            ),
            patch(
                "tools.mongodb_backup.operations.ciphertext_snapshot",
                return_value=FakeContext((io.BytesIO(b"cipher"), "c" * 64)),
            ),
            patch(
                "tools.mongodb_backup.operations.authenticate",
                return_value=(historical, 256, "d" * 64),
            ),
            patch(
                "tools.mongodb_backup.operations.executable",
                return_value=Path("/programs/mongodb/mongorestore"),
            ) as exec_mock,
            patch(
                "tools.mongodb_backup.operations.private_config",
                return_value=({"uri": "tgt"}, ("ep", {}), ("auth", "restore"), Path("/w/t.json")),
            ),
            patch("tools.mongodb_backup.operations.restore_stream"),
        ):
            receipt = operations.read_operation(
                args, age=Path("/programs/age/age"), work=Path("/w")
            )

        self.assertEqual(receipt["status"], "ISOLATED_RESTORE_VERIFIED")
        exec_mock.assert_called_once_with(
            Path("/programs/mongodb/mongorestore"),
            "100.20.1-cinevault.1",
            role="mongorestore",
            mongo=True,
        )

    def test_execute_pins_age_role(self):
        args = SimpleNamespace(
            command="verify",
            timeout=60,
            age=Path("/programs/age/age"),
            work_dir=Path("/w"),
        )
        with (
            patch(
                "tools.mongodb_backup.operations.executable",
                return_value=Path("/programs/age/age"),
            ) as exec_mock,
            patch("tools.mongodb_backup.operations.workspace") as ws_mock,
            patch(
                "tools.mongodb_backup.operations.read_operation",
                return_value={"status": "CIPHERTEXT_AUTHENTICATED"},
            ),
        ):
            ws_mock.return_value.__enter__.return_value = Path("/w/tmp")
            receipt = operations.execute(args)
        self.assertEqual(receipt["status"], "CIPHERTEXT_AUTHENTICATED")
        exec_mock.assert_called_once_with(
            Path("/programs/age/age"), "v1.3.2", role="age"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
