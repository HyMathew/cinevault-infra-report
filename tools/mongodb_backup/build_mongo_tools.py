"""Reproducibly build pinned operator mongo-tools binaries in a disposable workspace.

Produces a local operator-built variant from the official mongodb/mongo-tools
source commit and reviewed dependency patch; never presents outputs as official
MongoDB release binaries and never mutates the supplied source checkout.
"""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from .security import (
    BackupError,
    initialize_directory,
    private_path,
    require,
    strict_json,
    unlinked_path,
    write_private,
)

OPERATOR_LOCK = Path(__file__).with_name("operator-build.lock.json")
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
MAX_BINARY_BYTES = 128 * 1024 * 1024
MAX_NOTICE_BYTES = 32 * 1024 * 1024
MAX_PATCH_BYTES = 1024 * 1024
HEX_40 = re.compile(r"^[0-9a-f]{40}$")
HEX_64 = re.compile(r"^[0-9a-f]{64}$")


def _is_bare_name(name):
    return (
        isinstance(name, str)
        and bool(name)
        and Path(name).name == name
        and name not in {".", ".."}
        and "/" not in name
        and "\\" not in name
    )


def _read_unlinked_regular(path, *, limit, missing_code, size_code):
    path = unlinked_path(path)
    require(path.exists(), missing_code)
    expected = path.stat()
    require(stat.S_ISREG(expected.st_mode), missing_code)
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        current = unlinked_path(path).stat()
        require(
            stat.S_ISREG(opened.st_mode)
            and (opened.st_dev, opened.st_ino)
            == (expected.st_dev, expected.st_ino)
            == (current.st_dev, current.st_ino),
            "file_changed_during_read",
        )
        data = stream.read(limit + 1)
    require(0 < len(data) <= limit, size_code)
    return data


def load_operator_lock(lock_path=None):
    resolved = OPERATOR_LOCK if lock_path is None else lock_path
    data = _read_unlinked_regular(
        resolved,
        limit=MAX_PATCH_BYTES,
        missing_code="operator_lock_missing",
        size_code="operator_lock_invalid",
    )
    lock = strict_json(data.decode("utf-8", errors="strict"))
    require(isinstance(lock, dict), "operator_lock_invalid")
    require(
        type(lock.get("schema")) is int
        and lock["schema"] == 1
        and lock.get("variant") == "100.20.1-cinevault.1"
        and lock.get("distribution") == "operator-source-build"
        and lock.get("official_mongodb_binary") is False,
        "operator_lock_invalid",
    )

    upstream = lock.get("upstream_source")
    require(
        isinstance(upstream, dict)
        and upstream.get("repository") == "https://github.com/mongodb/mongo-tools"
        and upstream.get("tag") == "100.20.1"
        and isinstance(upstream.get("commit"), str)
        and bool(HEX_40.fullmatch(upstream["commit"]))
        and isinstance(upstream.get("annotated_tag_sha"), str)
        and bool(HEX_40.fullmatch(upstream["annotated_tag_sha"]))
        and upstream.get("license") == "Apache-2.0",
        "operator_lock_invalid",
    )

    patch = lock.get("patch")
    require(
        isinstance(patch, dict)
        and _is_bare_name(patch.get("file"))
        and isinstance(patch.get("sha256"), str)
        and bool(HEX_64.fullmatch(patch["sha256"]))
        and isinstance(patch.get("qualification_commit"), str)
        and bool(HEX_40.fullmatch(patch["qualification_commit"])),
        "operator_lock_invalid",
    )

    toolchain = lock.get("toolchain")
    require(
        isinstance(toolchain, dict)
        and toolchain.get("go_version") == "go1.27.4"
        and toolchain.get("gotoolchain") == "local"
        and toolchain.get("cgo_enabled") == "0"
        and toolchain.get("goarch") == "amd64"
        and toolchain.get("goamd64") == "v1"
        and toolchain.get("goproxy") == "https://proxy.golang.org"
        and toolchain.get("gosumdb") == "sum.golang.org",
        "operator_lock_invalid",
    )

    build = lock.get("build")
    require(
        isinstance(build, dict)
        and build.get("version_str") == lock["variant"]
        and build.get("git_commit") == patch["qualification_commit"]
        and isinstance(build.get("common_flags"), list)
        and all(isinstance(flag, str) and flag for flag in build["common_flags"])
        and {"-mod=readonly", "-trimpath", "-buildvcs=false"}.issubset(
            set(build["common_flags"])
        ),
        "operator_lock_invalid",
    )

    targets = build.get("targets")
    require(
        isinstance(targets, dict) and set(targets) == {"windows", "linux"},
        "operator_lock_invalid",
    )
    expected_layout = {
        "windows": (
            "exe",
            {"mongodump.exe": "mongodump", "mongorestore.exe": "mongorestore"},
        ),
        "linux": (
            "pie",
            {"mongodump": "mongodump", "mongorestore": "mongorestore"},
        ),
    }
    for target_name, (expected_mode, expected_binaries) in expected_layout.items():
        spec = targets[target_name]
        require(
            isinstance(spec, dict)
            and spec.get("goos") == target_name
            and spec.get("goarch") == "amd64"
            and spec.get("buildmode") == expected_mode
            and isinstance(spec.get("ldflags"), str)
            and f"-X main.VersionStr={build['version_str']}" in spec["ldflags"]
            and f"-X main.GitCommit={build['git_commit']}" in spec["ldflags"],
            "operator_lock_invalid",
        )
        binaries = spec.get("binaries")
        require(
            isinstance(binaries, dict) and set(binaries) == set(expected_binaries),
            "operator_lock_invalid",
        )
        for filename, role in expected_binaries.items():
            entry = binaries[filename]
            require(
                isinstance(entry, dict)
                and _is_bare_name(filename)
                and entry.get("role") == role
                and entry.get("package") == f"./{role}/main"
                and isinstance(entry.get("sha256"), str)
                and bool(HEX_64.fullmatch(entry["sha256"])),
                "operator_lock_invalid",
            )

    notices = lock.get("notices")
    require(
        isinstance(notices, dict)
        and isinstance(notices.get("required_source_files"), list)
        and {"LICENSE.md", "THIRD-PARTY-NOTICES"}.issubset(
            set(notices["required_source_files"])
        )
        and all(_is_bare_name(item) for item in notices["required_source_files"]),
        "operator_lock_invalid",
    )

    historical = lock.get("historical_manifest_versions")
    require(
        isinstance(historical, list)
        and all(
            isinstance(item, str) and bool(item) and item != lock["variant"]
            for item in historical
        ),
        "operator_lock_invalid",
    )
    return lock


def verify_patch_file(lock, lock_path=None):
    resolved = OPERATOR_LOCK if lock_path is None else lock_path
    patch_path = unlinked_path(Path(resolved).with_name(lock["patch"]["file"]))
    data = _read_unlinked_regular(
        patch_path,
        limit=MAX_PATCH_BYTES,
        missing_code="operator_patch_missing",
        size_code="operator_patch_invalid",
    )
    require(not data.startswith(b"\xef\xbb\xbf"), "operator_patch_bom_refused")
    require(b"\r" not in data, "operator_patch_crlf_refused")
    try:
        data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise BackupError("operator_patch_invalid") from None
    require(
        hashlib.sha256(data).hexdigest() == lock["patch"]["sha256"],
        "operator_patch_digest_mismatch",
    )
    return patch_path


def minimal_env(*, extra=None):
    keep = (
        (
            "PATH",
            "SYSTEMROOT",
            "WINDIR",
            "COMSPEC",
            "PATHEXT",
            "TEMP",
            "TMP",
            "USERPROFILE",
            "LOCALAPPDATA",
        )
        if os.name == "nt"
        else ("PATH", "HOME", "TMPDIR", "LANG", "LC_ALL")
    )
    env = {key: os.environ[key] for key in keep if key in os.environ}
    if extra:
        env.update(extra)
    return env


def resolve_tool(explicit_path, default_name):
    if explicit_path is not None:
        require(Path(explicit_path).is_absolute(), "absolute_tool_path_required")
        candidate = unlinked_path(explicit_path)
    else:
        located = shutil.which(default_name)
        require(located is not None, "tool_missing")
        candidate = unlinked_path(located)
    require(candidate.exists() and stat.S_ISREG(candidate.stat().st_mode), "tool_missing")
    return candidate


def verify_go_toolchain(go_bin, lock):
    result = subprocess.run(
        [str(go_bin), "version"],
        env=minimal_env(extra={"GOTOOLCHAIN": lock["toolchain"]["gotoolchain"]}),
        capture_output=True,
        timeout=15,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    require(result.returncode == 0, "go_version_failed")
    parts = result.stdout.decode("utf-8", errors="strict").strip().split()
    require(
        len(parts) >= 4
        and parts[0] == "go"
        and parts[1] == "version"
        and parts[2] == lock["toolchain"]["go_version"],
        "go_version_mismatch",
    )
    return parts[2]


def _run_git(git_bin, args, *, cwd=None, env=None, timeout=60):
    return subprocess.run(
        [str(git_bin), *[str(item) for item in args]],
        cwd=cwd,
        env=minimal_env() if env is None else env,
        capture_output=True,
        timeout=timeout,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def verify_clean_source(git_bin, source_dir, lock):
    source_dir = unlinked_path(source_dir)
    require(source_dir.is_dir(), "source_directory_missing")

    inside = _run_git(
        git_bin, ["-C", source_dir, "rev-parse", "--is-inside-work-tree"], timeout=15
    )
    require(
        inside.returncode == 0 and inside.stdout.decode("utf-8", errors="strict").strip() == "true",
        "source_not_git_repository",
    )

    head = _run_git(
        git_bin, ["-C", source_dir, "rev-parse", "--verify", "HEAD^{commit}"], timeout=15
    )
    require(
        head.returncode == 0
        and head.stdout.decode("utf-8", errors="strict").strip()
        == lock["upstream_source"]["commit"],
        "source_revision_mismatch",
    )

    tag_name = lock["upstream_source"]["tag"]
    tag_ref = _run_git(
        git_bin,
        ["-C", source_dir, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag_name}"],
        timeout=15,
    )
    if tag_ref.returncode == 0:
        tag_sha = tag_ref.stdout.decode("utf-8", errors="strict").strip()
        require(
            tag_sha == lock["upstream_source"]["annotated_tag_sha"],
            "source_tag_mismatch",
        )
        tag_commit = _run_git(
            git_bin,
            [
                "-C",
                source_dir,
                "rev-parse",
                "--verify",
                "--quiet",
                f"refs/tags/{tag_name}^{{commit}}",
            ],
            timeout=15,
        )
        require(
            tag_commit.returncode == 0
            and tag_commit.stdout.decode("utf-8", errors="strict").strip()
            == lock["upstream_source"]["commit"],
            "source_tag_mismatch",
        )

    status = _run_git(
        git_bin,
        ["-C", source_dir, "status", "--porcelain=v1", "--untracked-files=all"],
        timeout=30,
    )
    require(
        status.returncode == 0 and status.stdout == b"",
        "source_tree_dirty",
    )

    diff = _run_git(git_bin, ["-C", source_dir, "diff", "--quiet"], timeout=30)
    cached = _run_git(
        git_bin, ["-C", source_dir, "diff", "--cached", "--quiet"], timeout=30
    )
    require(diff.returncode == 0 and cached.returncode == 0, "source_tree_dirty")

    for filename in lock["notices"]["required_source_files"]:
        _read_unlinked_regular(
            source_dir / filename,
            limit=MAX_NOTICE_BYTES,
            missing_code="missing_upstream_notice",
            size_code="upstream_notice_too_large",
        )
    return source_dir


def export_disposable_source(git_bin, source_dir, destination, lock):
    archive = _run_git(
        git_bin,
        ["-C", source_dir, "archive", "--format=tar", lock["upstream_source"]["commit"]],
        timeout=120,
    )
    require(
        archive.returncode == 0 and 0 < len(archive.stdout) <= MAX_ARCHIVE_BYTES,
        "source_export_failed",
    )
    destination = unlinked_path(destination)
    destination.mkdir(mode=0o700, exist_ok=False)
    total_extracted = 0
    with tarfile.open(fileobj=io.BytesIO(archive.stdout), mode="r:") as package:
        for member in package.getmembers():
            raw_name = member.name
            while raw_name.startswith("./"):
                raw_name = raw_name[2:]
            if not raw_name or raw_name == ".":
                continue
            parts = Path(raw_name).parts
            require(
                not Path(raw_name).is_absolute()
                and all(part not in {"", ".", ".."} for part in parts),
                "source_archive_member_invalid",
            )
            target = destination.joinpath(*parts)
            require(
                target.is_relative_to(destination),
                "source_archive_member_invalid",
            )
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                total_extracted += member.size
                require(
                    member.size <= MAX_ARCHIVE_BYTES
                    and total_extracted <= MAX_ARCHIVE_BYTES,
                    "source_export_too_large",
                )
                target.parent.mkdir(parents=True, exist_ok=True)
                with package.extractfile(member) as source_stream:
                    require(source_stream is not None, "source_export_failed")
                    target.write_bytes(source_stream.read())
            else:
                require(False, "source_archive_unsupported_member")
    return destination


def apply_patch(git_bin, disposable_src, patch_path):
    env = minimal_env(
        extra={"GIT_CEILING_DIRECTORIES": str(unlinked_path(disposable_src).parent)}
    )
    check = _run_git(
        git_bin, ["apply", "--check", str(patch_path)], cwd=disposable_src, env=env, timeout=30
    )
    require(check.returncode == 0, "patch_check_failed")
    applied = _run_git(
        git_bin, ["apply", str(patch_path)], cwd=disposable_src, env=env, timeout=30
    )
    require(applied.returncode == 0, "patch_apply_failed")


def build_env(lock, target_name, *, gocache, gopath, gomodcache, gotmpdir):
    toolchain = lock["toolchain"]
    target = lock["build"]["targets"][target_name]
    return minimal_env(
        extra={
            "CGO_ENABLED": toolchain["cgo_enabled"],
            "GOOS": target["goos"],
            "GOARCH": target["goarch"],
            "GOAMD64": toolchain["goamd64"],
            "GOTOOLCHAIN": toolchain["gotoolchain"],
            "GOPROXY": toolchain["goproxy"],
            "GOSUMDB": toolchain["gosumdb"],
            "GOWORK": "off",
            "GOFLAGS": "",
            "GONOSUMDB": "",
            "GONOPROXY": "",
            "GOPRIVATE": "",
            "GOINSECURE": "",
            "GOCACHE": str(gocache),
            "GOPATH": str(gopath),
            "GOMODCACHE": str(gomodcache),
            "GOTMPDIR": str(gotmpdir),
            "TEMP": str(gotmpdir),
            "TMP": str(gotmpdir),
            "TMPDIR": str(gotmpdir),
        }
    )


def build_command(go_bin, lock, target_name, binary_name, output_path):
    build = lock["build"]
    target = build["targets"][target_name]
    binary = target["binaries"][binary_name]
    return [
        str(go_bin),
        "build",
        *build["common_flags"],
        f"-buildmode={target['buildmode']}",
        f"-ldflags={target['ldflags']}",
        "-o",
        str(output_path),
        binary["package"],
    ]


def build_targets(
    source_dir,
    output_dir,
    work_dir,
    *,
    targets,
    go_bin=None,
    git_bin=None,
    gomodcache=None,
    lock_path=None,
):
    lock = load_operator_lock(lock_path)
    patch_path = verify_patch_file(lock, lock_path)

    require(
        isinstance(targets, (list, tuple))
        and bool(targets)
        and all(item in {"windows", "linux"} for item in targets),
        "unsupported_build_target",
    )
    ordered_targets = list(dict.fromkeys(targets))

    work = private_path(work_dir, directory=True)
    output = unlinked_path(output_dir)
    require(not output.exists(), "new_build_output_required")
    resolved_modcache = None
    if gomodcache is not None:
        resolved_modcache = unlinked_path(gomodcache)
        require(resolved_modcache.is_dir(), "gomodcache_directory_missing")

    go_executable = resolve_tool(go_bin, "go")
    git_executable = resolve_tool(git_bin, "git")

    go_version = verify_go_toolchain(go_executable, lock)
    verified_source = verify_clean_source(git_executable, source_dir, lock)

    verified_artifacts = {}
    notices = {}
    with tempfile.TemporaryDirectory(prefix="cvmb-build-", dir=work) as temp_root:
        workspace = private_path(Path(temp_root), directory=True)
        disposable_src = export_disposable_source(
            git_executable, verified_source, workspace / "src", lock
        )
        apply_patch(git_executable, disposable_src, patch_path)

        for notice_name in lock["notices"]["required_source_files"]:
            notices[notice_name] = _read_unlinked_regular(
                disposable_src / notice_name,
                limit=MAX_NOTICE_BYTES,
                missing_code="missing_upstream_notice",
                size_code="upstream_notice_too_large",
            )

        gocache = workspace / "gocache"
        gopath = workspace / "gopath"
        modcache = resolved_modcache or (workspace / "gomodcache")
        gotmpdir = workspace / "gotmp"
        stage = workspace / "stage"
        for directory in (gocache, gopath, gotmpdir, stage):
            directory.mkdir(mode=0o700, exist_ok=True)
        if resolved_modcache is None:
            modcache.mkdir(mode=0o700, exist_ok=True)

        for target_name in ordered_targets:
            target_stage = stage / target_name
            target_stage.mkdir(mode=0o700, exist_ok=False)
            env = build_env(
                lock,
                target_name,
                gocache=gocache,
                gopath=gopath,
                gomodcache=modcache,
                gotmpdir=gotmpdir,
            )
            verified_artifacts[target_name] = {}
            for binary_name, spec in lock["build"]["targets"][target_name][
                "binaries"
            ].items():
                staged_path = target_stage / binary_name
                command = build_command(
                    go_executable, lock, target_name, binary_name, staged_path
                )
                result = subprocess.run(
                    command,
                    cwd=disposable_src,
                    env=env,
                    capture_output=True,
                    timeout=600,
                    check=False,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                require(result.returncode == 0, "go_build_failed")
                data = _read_unlinked_regular(
                    staged_path,
                    limit=MAX_BINARY_BYTES,
                    missing_code="built_binary_missing",
                    size_code="built_binary_too_large",
                )
                digest = hashlib.sha256(data).hexdigest()
                require(digest == spec["sha256"], "built_binary_digest_mismatch")
                verified_artifacts[target_name][binary_name] = (data, digest)

    destination = initialize_directory(output)
    receipt_targets = {}
    for target_name in ordered_targets:
        target_dir = initialize_directory(destination / target_name)
        receipt_targets[target_name] = {}
        for binary_name, (data, digest) in verified_artifacts[target_name].items():
            written = write_private(target_dir / binary_name, data)
            if os.name != "nt":
                written.chmod(0o700)
            receipt_targets[target_name][binary_name] = {
                "sha256": digest,
                "bytes": len(data),
            }
        for notice_name, notice_data in notices.items():
            write_private(target_dir / notice_name, notice_data)

    receipt = {
        "status": "OPERATOR_TOOLS_BUILT_AND_VERIFIED",
        "distribution": lock["distribution"],
        "official_mongodb_binary": False,
        "variant": lock["variant"],
        "go_version": go_version,
        "upstream_commit": lock["upstream_source"]["commit"],
        "patch_sha256": lock["patch"]["sha256"],
        "git_commit_ldflag": lock["build"]["git_commit"],
        "targets": receipt_targets,
    }
    write_private(
        destination / "BUILD-PROVENANCE.json",
        (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8"),
    )
    return receipt


def parser():
    value = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    value.add_argument("--source-dir", type=Path, required=True)
    value.add_argument("--output-dir", type=Path, required=True)
    value.add_argument("--work-dir", type=Path, required=True)
    value.add_argument(
        "--target",
        choices=("windows", "linux", "all"),
        default="windows" if os.name == "nt" else "linux",
    )
    value.add_argument("--go", type=Path, dest="go_bin")
    value.add_argument("--git", type=Path, dest="git_bin")
    value.add_argument("--gomodcache", type=Path)
    return value


def main(argv=None):
    args = parser().parse_args(argv)
    targets = ["windows", "linux"] if args.target == "all" else [args.target]
    try:
        receipt = build_targets(
            args.source_dir,
            args.output_dir,
            args.work_dir,
            targets=targets,
            go_bin=args.go_bin,
            git_bin=args.git_bin,
            gomodcache=args.gomodcache,
        )
    except ValueError as error:
        code = (
            str(error)
            if isinstance(error, BackupError)
            else "invalid_build_configuration"
        )
        print("Build refused: " + code, file=sys.stderr)
        return 1
    except Exception:  # noqa: BLE001 - do not leak local paths or tool stdout/stderr.
        print(
            "Build refused or failed; inspect Go 1.27.4, clean source commit, patch digest and output hashes.",
            file=sys.stderr,
        )
        return 1
    print(json.dumps(receipt, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
