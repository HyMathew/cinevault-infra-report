"""Install pinned official age releases and operator-built mongo-tools without executing installers."""

import argparse
import hashlib
import json
import os
import platform
import stat
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from .build_mongo_tools import (
    MAX_BINARY_BYTES,
    MAX_NOTICE_BYTES,
    OPERATOR_LOCK,
    _read_unlinked_regular,
    load_operator_lock,
    verify_patch_file,
)
from .security import (
    initialize_directory,
    private_path,
    require,
    strict_json,
    unlinked_path,
    write_private,
)

LOCK = Path(__file__).with_name("upstream.lock.json")


def _host_system():
    require(
        platform.machine().lower() in {"amd64", "x86_64"}
        and platform.system() in {"Windows", "Linux"},
        "only_windows_x64_ubuntu2404_x64_qualified",
    )
    return "windows" if platform.system() == "Windows" else "linux"


def _historical_mongo_digests(upstream_lock_path=None):
    path = unlinked_path(LOCK if upstream_lock_path is None else upstream_lock_path)
    require(path.exists() and stat.S_ISREG(path.stat().st_mode), "upstream_lock_missing")
    lock = strict_json(path.read_text(encoding="utf-8"))
    digests = set()
    for entry in lock.get("archives", []):
        if isinstance(entry.get("label"), str) and entry["label"].startswith("mongo-"):
            for spec in entry.get("binaries", {}).values():
                if isinstance(spec, dict) and isinstance(spec.get("sha256"), str):
                    digests.add(spec["sha256"])
    return frozenset(digests)


def extract_verified(archive, spec, destination):
    with Path(archive).open("rb") as stream:
        require(
            hashlib.file_digest(stream, "sha256").hexdigest() == spec["sha256"],
            "upstream_archive_digest_mismatch",
        )
    # Digests are pinned in reviewed source, never obtained from the same request
    # as the executable at installation time. Only named regular files are read.
    destination = initialize_directory(destination)
    is_zip = str(archive).endswith(".zip")
    with (
        zipfile.ZipFile(archive) if is_zip else tarfile.open(archive, "r:gz") as package
    ):
        for filename, entry in spec["binaries"].items():
            require(
                Path(filename).name == filename and filename not in {".", ".."},
                "invalid_locked_filename",
            )
            if is_zip:
                info = package.getinfo(entry["member"])
                require(
                    not info.is_dir() and info.file_size < 128 * 1024 * 1024,
                    "invalid_archive_member",
                )
                data = package.read(info)
            else:
                info = package.getmember(entry["member"])
                require(
                    info.isfile() and info.size < 128 * 1024 * 1024,
                    "invalid_archive_member",
                )
                with package.extractfile(info) as stream:
                    data = stream.read()
            require(
                hashlib.sha256(data).hexdigest() == entry["sha256"],
                "upstream_binary_digest_mismatch",
            )
            target = write_private(destination / filename, data)
            if os.name != "nt":
                target.chmod(0o700)
        # Preserve publisher licenses, SBOMs and analysis reports alongside tools.
        names = (
            package.namelist()
            if is_zip
            else [info.name for info in package.getmembers() if info.isfile()]
        )
        for name in names:
            filename = Path(name).name
            if not (
                filename.lower().startswith(("license", "notice", "third-party"))
                or filename.endswith((".cdx.json", ".sast.json", ".sarif.json"))
            ):
                continue
            if is_zip:
                require(
                    package.getinfo(name).file_size < 32 * 1024 * 1024,
                    "upstream_notice_too_large",
                )
                data = package.read(name)
            else:
                info = package.getmember(name)
                require(
                    info.isfile() and info.size < 32 * 1024 * 1024,
                    "upstream_notice_too_large",
                )
                with package.extractfile(info) as stream:
                    data = stream.read()
            write_private(destination / filename, data)


def stage_verified_mongo_tools(
    source_dir, *, system=None, lock_path=None, upstream_lock_path=None
):
    resolved_lock = OPERATOR_LOCK if lock_path is None else lock_path
    resolved_upstream = LOCK if upstream_lock_path is None else upstream_lock_path
    target_system = _host_system() if system is None else system
    require(
        target_system in {"windows", "linux"},
        "only_windows_x64_ubuntu2404_x64_qualified",
    )
    lock = load_operator_lock(resolved_lock)
    verify_patch_file(lock, resolved_lock)
    historical = _historical_mongo_digests(resolved_upstream)

    root = unlinked_path(source_dir)
    require(root.is_dir(), "mongo_tools_dir_missing")
    nested = root / target_system
    if nested.exists() or nested.is_symlink():
        candidate = unlinked_path(nested)
        require(candidate.is_dir(), "mongo_tools_dir_missing")
    else:
        candidate = root

    target_spec = lock["build"]["targets"][target_system]
    staged_binaries = {}
    for filename, entry in target_spec["binaries"].items():
        data = _read_unlinked_regular(
            candidate / filename,
            limit=MAX_BINARY_BYTES,
            missing_code="operator_binary_missing",
            size_code="operator_binary_too_large",
        )
        digest = hashlib.sha256(data).hexdigest()
        require(digest not in historical, "historical_vulnerable_tool_refused")
        require(digest == entry["sha256"], "operator_binary_digest_mismatch")
        staged_binaries[filename] = (data, digest)

    staged_notices = {}
    for notice_name in lock["notices"]["required_source_files"]:
        notice_path = candidate / notice_name
        if not notice_path.exists() and not notice_path.is_symlink() and candidate != root:
            notice_path = root / notice_name
        staged_notices[notice_name] = _read_unlinked_regular(
            notice_path,
            limit=MAX_NOTICE_BYTES,
            missing_code="missing_upstream_notice",
            size_code="upstream_notice_too_large",
        )
    return lock, target_system, staged_binaries, staged_notices


def _write_staged_mongo_tools(destination, lock, target_system, binaries, notices):
    target_dir = initialize_directory(destination)
    installed = {}
    for filename, (data, digest) in binaries.items():
        written = write_private(target_dir / filename, data)
        if os.name != "nt":
            written.chmod(0o700)
        installed[filename] = {"sha256": digest, "bytes": len(data)}
    for notice_name, notice_data in notices.items():
        write_private(target_dir / notice_name, notice_data)
    provenance = {
        "distribution": lock["distribution"],
        "official_mongodb_binary": False,
        "variant": lock["variant"],
        "target": target_system,
        "upstream_repository": lock["upstream_source"]["repository"],
        "upstream_tag": lock["upstream_source"]["tag"],
        "upstream_commit": lock["upstream_source"]["commit"],
        "patch_file": lock["patch"]["file"],
        "patch_sha256": lock["patch"]["sha256"],
        "go_version": lock["toolchain"]["go_version"],
        "binaries": installed,
    }
    write_private(
        target_dir / "OPERATOR-BUILD-PROVENANCE.json",
        (json.dumps(provenance, indent=2, sort_keys=True) + "\n").encode("utf-8"),
    )
    return provenance


def install_verified_mongo_tools(
    source_dir,
    destination,
    *,
    system=None,
    lock_path=None,
    upstream_lock_path=None,
):
    lock, target_system, binaries, notices = stage_verified_mongo_tools(
        source_dir,
        system=system,
        lock_path=lock_path,
        upstream_lock_path=upstream_lock_path,
    )
    return _write_staged_mongo_tools(
        destination, lock, target_system, binaries, notices
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument(
        "--archive-directory",
        type=Path,
        help="Optional offline official release-archive cache for age",
    )
    parser.add_argument(
        "--mongo-tools-dir",
        type=Path,
        help="Directory of locally built and hash-verified 100.20.1-cinevault.1 mongo-tools artifacts",
    )
    parser.add_argument(
        "--age-only",
        action="store_true",
        help="Install only official age 1.3.2 (for verify/rotate hosts without mongo-tools)",
    )
    args = parser.parse_args(argv)
    try:
        system = _host_system()
        require(
            not (args.age_only and args.mongo_tools_dir is not None),
            "conflicting_install_options",
        )
        require(
            args.age_only or args.mongo_tools_dir is not None,
            "mongo_tools_dir_or_age_only_required",
        )
        upstream_lock = strict_json(unlinked_path(LOCK).read_text(encoding="utf-8"))
        age_entries = [
            entry
            for entry in upstream_lock["archives"]
            if entry["label"] == "age-" + system
        ]
        require(len(age_entries) == 1, "upstream_lock_incomplete")
        age_entry = age_entries[0]

        work = private_path(args.work_dir, directory=True)
        require(
            not unlinked_path(args.destination).exists(),
            "new_install_destination_required",
        )

        staged_mongo = None
        if args.mongo_tools_dir is not None:
            staged_mongo = stage_verified_mongo_tools(
                args.mongo_tools_dir, system=system
            )

        with tempfile.TemporaryDirectory(prefix="cvmb-install-", dir=work) as directory:
            filename = age_entry["url"].rsplit("/", 1)[1]
            age_path = (
                unlinked_path(args.archive_directory / filename)
                if args.archive_directory
                else Path(directory) / filename
            )
            if not args.archive_directory:
                with (
                    urllib.request.urlopen(age_entry["url"], timeout=30) as response,
                    age_path.open("xb") as output,
                ):
                    count = 0
                    while data := response.read(65536):
                        count += len(data)
                        require(
                            count <= 512 * 1024 * 1024,
                            "upstream_download_too_large",
                        )
                        output.write(data)
            with age_path.open("rb") as stream:
                require(
                    hashlib.file_digest(stream, "sha256").hexdigest()
                    == age_entry["sha256"],
                    "upstream_archive_digest_mismatch",
                )

            destination = initialize_directory(args.destination)
            extract_verified(age_path, age_entry, destination / "age")
            if staged_mongo is not None:
                lock, target_system, binaries, notices = staged_mongo
                _write_staged_mongo_tools(
                    destination / "mongodb", lock, target_system, binaries, notices
                )

        if staged_mongo is not None:
            receipt = {
                "status": "PINNED_TOOLS_INSTALLED",
                "age": upstream_lock["age"],
                "age_source": "upstream-official-release",
                "mongodb_tools": staged_mongo[0]["variant"],
                "mongodb_tools_source": staged_mongo[0]["distribution"],
            }
        else:
            receipt = {
                "status": "PINNED_AGE_INSTALLED",
                "age": upstream_lock["age"],
                "age_source": "upstream-official-release",
                "mongodb_tools": None,
            }
        print(json.dumps(receipt, sort_keys=True))
        return 0
    except Exception:  # noqa: BLE001 - do not print upstream paths or tool output.
        print(
            "Installation refused or failed; inspect versions, archive digests, operator mongo-tools artifacts and new destination."
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
