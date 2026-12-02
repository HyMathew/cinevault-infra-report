"""Bounded framing and subprocess streams; cryptography belongs solely to age."""

import hashlib
import json
import os
import platform
import stat
import struct
import subprocess
import threading
import time
from contextlib import contextmanager, suppress
from datetime import datetime
from pathlib import Path

from .build_mongo_tools import OPERATOR_LOCK, load_operator_lock
from .security import database_name, require, strict_json, unlinked_path

MAGIC = b"CVMB1\n"
MAX_HEADER = 1024 * 1024
MAX_TOOL_BYTES = 128 * 1024 * 1024
CHUNK = 65536
TOOLS_VERSION = "100.20.1-cinevault.1"
HISTORICAL_TOOLS_VERSIONS = frozenset({"100.20.0"})
SUPPORTED_MANIFEST_TOOLS_VERSIONS = (
    frozenset({TOOLS_VERSION}) | HISTORICAL_TOOLS_VERSIONS
)
AGE_VERSION = "v1.3.2"
UPSTREAM_LOCK = Path(__file__).with_name("upstream.lock.json")
MONGO_RESTORE_TARGETS = {
    "8.0.34": frozenset({"8.0.34", "8.0.38"}),
    "8.0.38": frozenset({"8.0.38"}),
}


def deadline_check(deadline):
    require(time.monotonic() < deadline, "operation_deadline_exceeded")


def read_exact(stream, count):
    result = bytearray()
    while len(result) < count:
        chunk = stream.read(count - len(result))
        require(bool(chunk), "truncated_envelope")
        result.extend(chunk)
    return bytes(result)


def validate_manifest(value):
    require(
        isinstance(value, dict)
        and set(value)
        == {
            "format",
            "source_database",
            "created_utc",
            "mongo_version",
            "tools_version",
            "source_instance_sha256",
            "inventory",
        },
        "invalid_manifest",
    )
    require(
        type(value["format"]) is int
        and value["format"] == 1
        and isinstance(value["tools_version"], str)
        and value["tools_version"] in SUPPORTED_MANIFEST_TOOLS_VERSIONS,
        "unsupported_manifest_version",
    )
    database_name(value["source_database"])
    require(isinstance(value["created_utc"], str), "invalid_capture_time")
    captured = datetime.fromisoformat(value["created_utc"])
    require(
        captured.utcoffset() is not None and captured.utcoffset().total_seconds() == 0,
        "utc_capture_time_required",
    )
    require(
        isinstance(value["mongo_version"], str)
        and value["mongo_version"] in MONGO_RESTORE_TARGETS,
        "unsupported_mongo_version",
    )
    inventory = value["inventory"]
    require(
        isinstance(inventory, dict) and set(inventory) == {"revision", "collections"},
        "invalid_inventory",
    )
    require(
        type(inventory["revision"]) is int and 0 <= inventory["revision"] < 2**63 - 1,
        "invalid_coordinator_revision",
    )
    require(
        isinstance(inventory["collections"], dict)
        and "coordination" in inventory["collections"]
        and 1 <= len(inventory["collections"]) <= 128,
        "invalid_collection_inventory",
    )
    import re

    require(
        isinstance(value["source_instance_sha256"], str)
        and re.fullmatch(r"[0-9a-f]{64}", value["source_instance_sha256"]),
        "invalid_source_instance_digest",
    )

    for name, collection in inventory["collections"].items():
        require(
            re.fullmatch(r"[a-z][a-z0-9_]{0,62}", name) is not None,
            "invalid_collection_name",
        )
        require(
            set(collection)
            == {
                "count",
                "documents_sha256",
                "options_sha256",
                "indexes_sha256",
                "index_count",
            },
            "invalid_collection_inventory",
        )
        require(
            type(collection["count"]) is int
            and collection["count"] >= 0
            and type(collection["index_count"]) is int
            and collection["index_count"] >= 1,
            "invalid_inventory_count",
        )
        for key in ("documents_sha256", "options_sha256", "indexes_sha256"):
            require(
                isinstance(collection[key], str)
                and re.fullmatch(r"[0-9a-f]{64}", collection[key]),
                "invalid_inventory_digest",
            )
    return value


def header(value):
    data = json.dumps(
        validate_manifest(value), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    require(len(data) <= MAX_HEADER, "manifest_too_large")
    return MAGIC + struct.pack(">I", len(data)) + data


def read_header(stream):
    require(read_exact(stream, len(MAGIC)) == MAGIC, "invalid_envelope_magic")
    length = struct.unpack(">I", read_exact(stream, 4))[0]
    require(0 < length <= MAX_HEADER, "manifest_length_invalid")
    return validate_manifest(strict_json(read_exact(stream, length)))


class Child:
    """Every blocking pipe is bounded by a watchdog and every child is reaped."""

    def __init__(self, args, *, deadline, stdin=None, stdout=None):
        deadline_check(deadline)
        self.deadline = deadline
        self.process = subprocess.Popen(
            [str(arg) for arg in args],
            stdin=stdin,
            stdout=stdout,
            stderr=subprocess.DEVNULL,
            shell=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.timer = threading.Timer(max(0.01, deadline - time.monotonic()), self._kill)
        self.timer.daemon = True
        self.timer.start()

    def _kill(self):
        if self.process.poll() is None:
            with suppress(ProcessLookupError):
                self.process.kill()

    def __enter__(self):
        return self

    def finish(self):
        result = self.process.wait(timeout=max(0.01, self.deadline - time.monotonic()))
        deadline_check(self.deadline)
        require(result == 0, "external_tool_failed")

    def __exit__(self, *_):
        self.timer.cancel()
        self._kill()
        self.process.wait()
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
            if stream is not None:
                # Buffered writers can flush into an already failed peer during
                # cleanup; preserve the original checked failure and reap both.
                with suppress(OSError):
                    stream.close()


def _host_system():
    require(
        platform.machine().lower() in {"amd64", "x86_64"}
        and platform.system() in {"Windows", "Linux"},
        "unsupported_tool_platform",
    )
    return "windows" if platform.system() == "Windows" else "linux"


def _load_upstream_lock(lock_path=None):
    path = unlinked_path(UPSTREAM_LOCK if lock_path is None else lock_path)
    require(path.exists() and stat.S_ISREG(path.stat().st_mode), "upstream_lock_missing")
    return strict_json(path.read_text(encoding="utf-8"))


def _historical_mongo_digests(upstream_lock_path=None):
    lock = _load_upstream_lock(upstream_lock_path)
    digests = set()
    for entry in lock.get("archives", []):
        if isinstance(entry.get("label"), str) and entry["label"].startswith("mongo-"):
            for spec in entry.get("binaries", {}).values():
                if isinstance(spec, dict) and isinstance(spec.get("sha256"), str):
                    digests.add(spec["sha256"])
    return frozenset(digests)


def _pinned_tool_spec(
    role, system, *, operator_lock_path=None, upstream_lock_path=None
):
    require(role in {"age", "mongodump", "mongorestore"}, "unsupported_tool_role")
    require(system in {"windows", "linux"}, "unsupported_tool_platform")
    if role == "age":
        lock = _load_upstream_lock(upstream_lock_path)
        label = "age-" + system
        matches = [
            entry for entry in lock.get("archives", []) if entry.get("label") == label
        ]
        require(len(matches) == 1, "upstream_lock_incomplete")
        filename = "age.exe" if system == "windows" else "age"
        binary = matches[0].get("binaries", {}).get(filename)
        require(
            isinstance(binary, dict)
            and isinstance(binary.get("sha256"), str)
            and "v" + str(lock.get("age")) == AGE_VERSION,
            "upstream_lock_incomplete",
        )
        return {
            "role": "age",
            "filename": filename,
            "version": AGE_VERSION,
            "sha256": binary["sha256"],
            "git_commit": None,
            "go_version": None,
        }
    lock = load_operator_lock(
        OPERATOR_LOCK if operator_lock_path is None else operator_lock_path
    )
    require(lock["variant"] == TOOLS_VERSION, "operator_lock_invalid")
    filename = f"{role}.exe" if system == "windows" else role
    binary = lock["build"]["targets"][system]["binaries"].get(filename)
    require(
        isinstance(binary, dict) and binary.get("role") == role,
        "operator_lock_invalid",
    )
    return {
        "role": role,
        "filename": filename,
        "version": lock["variant"],
        "sha256": binary["sha256"],
        "git_commit": lock["build"]["git_commit"],
        "go_version": lock["toolchain"]["go_version"],
    }


def _digest_unlinked_executable(path):
    expected = path.stat()
    require(stat.S_ISREG(expected.st_mode), "tool_missing")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    digest = hashlib.sha256()
    size = 0
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        current = unlinked_path(path).stat()
        require(
            stat.S_ISREG(opened.st_mode)
            and (opened.st_dev, opened.st_ino)
            == (expected.st_dev, expected.st_ino)
            == (current.st_dev, current.st_ino),
            "tool_file_changed",
        )
        while data := stream.read(CHUNK):
            size += len(data)
            require(size <= MAX_TOOL_BYTES, "tool_size_invalid")
            digest.update(data)
    require(size > 0, "tool_size_invalid")
    return digest.hexdigest()


def executable(path, version, *, role=None, mongo=False, system=None):
    if role is None:
        require(not mongo, "tool_role_required")
        resolved_role = "age"
    else:
        require(role in {"age", "mongodump", "mongorestore"}, "unsupported_tool_role")
        resolved_role = role
        if mongo:
            require(
                resolved_role in {"mongodump", "mongorestore"}, "tool_role_mismatch"
            )
    target_system = _host_system() if system is None else system
    spec = _pinned_tool_spec(resolved_role, target_system)
    require(
        isinstance(version, str) and version == spec["version"],
        "tool_version_not_pinned",
    )
    require(
        path is not None and Path(path).is_absolute(), "absolute_tool_path_required"
    )
    path = unlinked_path(path)
    require(path.exists() and stat.S_ISREG(path.stat().st_mode), "tool_missing")
    require(path.name == spec["filename"], "tool_filename_mismatch")
    actual_digest = _digest_unlinked_executable(path)
    if resolved_role in {"mongodump", "mongorestore"}:
        require(
            actual_digest not in _historical_mongo_digests(),
            "historical_vulnerable_tool_refused",
        )
    require(actual_digest == spec["sha256"], "tool_digest_mismatch")

    result = subprocess.run(
        [str(path), "--version"],
        capture_output=True,
        timeout=10,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    require(result.returncode == 0, "tool_version_failed")
    text = result.stdout.decode("utf-8", errors="strict").strip()
    if resolved_role == "age":
        require(text == spec["version"], "tool_version_not_pinned")
    else:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        require(
            bool(lines) and lines[0] == f"{resolved_role} version: {spec['version']}",
            "tool_version_not_pinned",
        )
        for line in lines[1:]:
            lower = line.lower()
            if lower.startswith("git version:"):
                require(
                    line.split(":", 1)[1].strip() == spec["git_commit"],
                    "tool_version_not_pinned",
                )
            elif lower.startswith("go version:"):
                require(
                    line.split(":", 1)[1].strip() == spec["go_version"],
                    "tool_version_not_pinned",
                )
    return path


def pump(source, target, deadline):
    digest = hashlib.sha256()
    size = 0
    while True:
        deadline_check(deadline)
        data = source.read(CHUNK)
        if not data:
            break
        if target is not None:
            target.write(data)
        digest.update(data)
        size += len(data)
    return size, digest.hexdigest()


@contextmanager
def ciphertext_snapshot(path, workspace, deadline):
    path = unlinked_path(path)
    expected = path.stat()
    require(stat.S_ISREG(expected.st_mode), "ciphertext_file_required")
    # Private fresh copy is the sole input to both passes; input is never reopened.
    destination = workspace / "snapshot.age"
    with (
        os.fdopen(
            os.open(
                path,
                os.O_RDONLY
                | getattr(os, "O_BINARY", 0)
                | getattr(os, "O_NOFOLLOW", 0)
                | getattr(os, "O_NONBLOCK", 0),
            ),
            "rb",
        ) as source,
        os.fdopen(
            os.open(
                destination,
                os.O_RDWR | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0),
                0o600,
            ),
            "w+b",
        ) as copy,
    ):
        opened = os.fstat(source.fileno())
        current = unlinked_path(path).stat()
        require(
            stat.S_ISREG(opened.st_mode)
            and (opened.st_dev, opened.st_ino)
            == (expected.st_dev, expected.st_ino)
            == (current.st_dev, current.st_ino),
            "ciphertext_file_changed",
        )
        _, digest = pump(source, copy, deadline)
        copy.flush()
        deadline_check(deadline)
        copy.seek(0)
        yield copy, digest


def authenticate(age, identity, ciphertext, deadline):
    ciphertext.seek(0)
    with Child(
        [age, "--decrypt", "--identity", identity],
        deadline=deadline,
        stdin=ciphertext,
        stdout=subprocess.PIPE,
    ) as child:
        value = read_header(child.process.stdout)
        size, digest = pump(child.process.stdout, None, deadline)
        child.finish()
    require(size > 0, "empty_mongo_archive")
    ciphertext.seek(0)
    return value, size, digest


def encrypt_dump(age, recipients, dump_args, manifest, output, deadline):
    with Child(
        [age, "--encrypt", "--recipients-file", recipients],
        deadline=deadline,
        stdin=subprocess.PIPE,
        stdout=output,
    ) as encryptor:
        encryptor.process.stdin.write(header(manifest))
        with Child(
            dump_args,
            deadline=deadline,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
        ) as dump:
            size, digest = pump(dump.process.stdout, encryptor.process.stdin, deadline)
            dump.finish()
        require(size > 0, "empty_mongo_archive")
        encryptor.process.stdin.close()
        encryptor.finish()
    return size, digest


def restore_stream(age, identity, ciphertext, restore_args, expected, deadline):
    ciphertext.seek(0)
    with Child(
        [age, "--decrypt", "--identity", identity],
        deadline=deadline,
        stdin=ciphertext,
        stdout=subprocess.PIPE,
    ) as decryptor:
        require(
            read_header(decryptor.process.stdout) == expected[0],
            "verified_snapshot_changed",
        )
        with Child(
            restore_args,
            deadline=deadline,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
        ) as restore:
            observed = pump(decryptor.process.stdout, restore.process.stdin, deadline)
            decryptor.finish()
            restore.process.stdin.close()
            restore.finish()
    require(observed == expected[1:], "verified_snapshot_changed")


def rotate_stream(age, identity, ciphertext, recipients, expected, output, deadline):
    ciphertext.seek(0)
    with Child(
        [age, "--decrypt", "--identity", identity],
        deadline=deadline,
        stdin=ciphertext,
        stdout=subprocess.PIPE,
    ) as decryptor:
        require(
            read_header(decryptor.process.stdout) == expected[0],
            "verified_snapshot_changed",
        )
        with Child(
            [age, "--encrypt", "--recipients-file", recipients],
            deadline=deadline,
            stdin=subprocess.PIPE,
            stdout=output,
        ) as encryptor:
            encryptor.process.stdin.write(header(expected[0]))
            observed = pump(decryptor.process.stdout, encryptor.process.stdin, deadline)
            decryptor.finish()
            encryptor.process.stdin.close()
            encryptor.finish()
    require(observed == expected[1:], "verified_snapshot_changed")
