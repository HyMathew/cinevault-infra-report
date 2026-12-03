"""Audit and transactionally stage the CineVault host firewall on Linux."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from ipaddress import IPv4Network
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import tempfile

from host_firewall_policy import (
    HOOKS, Ownership, PolicyError, chain_fingerprints, decode_json, fields, inspected_ownership,
    load_policy, remove, render, require,
)

ETC = Path("/etc/cinevault/firewall")
STATE = Path("/var/lib/cinevault-firewall")
LIB = Path("/usr/local/libexec")
ENTRY = LIB / "cinevault-host-firewall.py"
PROGRAM = ("/usr/bin/python3", "-E", "-s", "-B", str(ENTRY))
SYSTEMCTL = "/usr/bin/systemctl"
ARM_SECONDS = 240
FAMILIES = (4, 6)
CHANNEL = {4: "iptables", 6: "ip6tables"}
TOOL_ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"}
UTC = timezone.utc

BEFORE_CHECKS = (
    "console_login", "independent_ssh_login", "evaluator_vpn_scope",
    "historical_8080_scope", "isolated_rollback_exercise", "three_nodes_ready",
    "stable_v1_health", "cvdemo_health",
)
AFTER_CHECKS = (
    "fresh_ssh_login", "swarm_peers_healthy", "stable_v1_health",
    "cvdemo_trusted_tls_health", "private_services_not_published",
    "authorized_sources_verified", "unauthorized_source_drop_verified",
)


def system(command, *args, data=None, timeout=12, limit=512 * 1024):
    result = subprocess.run((command, *args), input=data, capture_output=True,
                            timeout=timeout, check=False, env=TOOL_ENV)
    require(result.returncode == 0, Path(command).name + " failed")
    require(len(result.stdout) <= limit, "tool output exceeded safety bound")
    return result.stdout


def require_root():
    require(sys.platform.startswith("linux") and os.geteuid() == 0, "root on the target Linux host is required")


def secure_dir(path):
    entry = path.lstat()
    require(stat.S_ISDIR(entry.st_mode) and entry.st_uid == 0 and not (entry.st_mode & 0o077),
            "private directory must be root-owned and inaccessible to other users")
    require(path.resolve() == path, "private directory must not be a symlink")


def secure_read(path, *, private=True, limit=512 * 1024):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        meta = os.fstat(stream.fileno())
        denied = 0o077 if private else 0o022
        require(stat.S_ISREG(meta.st_mode) and meta.st_uid == 0 and not (meta.st_mode & denied),
                "file must be a regular, root-owned protected file")
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, "protected file too large")
    return raw


def durable_write(path, data):
    fd, filename = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(filename, path)
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if os.path.exists(filename):
            os.unlink(filename)


@contextmanager
def lock():
    import fcntl

    require_root()
    secure_dir(STATE)
    fd = os.open(STATE / "lock", os.O_CREAT | os.O_NOFOLLOW | os.O_RDWR | os.O_NONBLOCK, 0o600)
    try:
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and not (s.st_mode & 0o077), "unsafe transaction lock")
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def state():
    path = STATE / "state.json"
    try:
        record = decode_json(secure_read(path))
    except FileNotFoundError:
        return None
    fields(record, ("id", "status", "armed_utc", "policy_sha256", "snapshot_sha256", "installed_sha256"))
    require(re.fullmatch(r"[a-f0-9]{16}", record["id"]) is not None, "invalid transaction identity")
    require(record["status"] in {"armed", "confirmed", "rolled-back"}, "unknown transaction status")
    return record


def set_state(record):
    durable_write(STATE / "state.json", (json.dumps(record, sort_keys=True) + "\n").encode())


def check_ssh_authentication(effective, configs):
    """Reject unreviewed SSH exceptions when a VPN subnet can reach port 22."""
    settings = dict(line.split(maxsplit=1) for line in effective.splitlines() if line.strip())
    required = {"pubkeyauthentication": "yes", **{name: "no" for name in (
        "passwordauthentication", "kbdinteractiveauthentication", "hostbasedauthentication",
        "gssapiauthentication", "permitemptypasswords",
    )}}
    require(all(settings.get(name) == expected for name, expected in required.items()),
            "VPN SSH scope requires key-only authentication")
    for index, config in enumerate(configs):
        for line in config.splitlines():
            tokens = line.split("#", 1)[0].split()
            if not tokens:
                continue
            directive = tokens[0].split("=", 1)[0].lower()
            require(directive != "match", "conditional SSH configuration requires review")
            if directive == "include":
                require(index == 0 and tokens[1:] == ["/etc/ssh/sshd_config.d/*.conf"],
                        "unexpected SSH configuration include")


def current_host(policy):
    require(not policy.fixture, "documentation fixture cannot target a live host")
    for family in FAMILIES:
        version = system("/usr/sbin/" + CHANNEL[family], "--version")
        require(b"(nf_tables)" in version, "xtables nf_tables backend required")
    address_data = json.loads(system("/usr/sbin/ip", "-j", "address", "show", "dev", policy.interface))
    require(len(address_data) == 1, "underlay interface not observed")
    address = address_data[0]
    require("UP" in address["flags"], "underlay interface is not up")
    ipv4 = [f"{a['local']}/{a['prefixlen']}" for a in address["addr_info"] if a["family"] == "inet"]
    require(ipv4 == [str(policy.node)], "IPv4 underlay differs from approved policy")
    require(all(a["scope"] == "link" for a in address["addr_info"] if a["family"] == "inet6"),
            "unexpected IPv6 host exposure")
    v6routes = json.loads(system("/usr/sbin/ip", "-6", "-j", "route", "show", "default"))
    require(not v6routes, "unexpected IPv6 default route")
    info = system("/usr/bin/docker", "--host", "unix:///var/run/docker.sock", "info",
                  "--format", "{{.Swarm.LocalNodeState}} {{.Swarm.ControlAvailable}}").decode().split()
    require(info == ["active", "true" if policy.role == "manager" else "false"],
            "Docker Swarm role differs from approved policy")
    if any(IPv4Network(source).prefixlen < 32 for source in policy.ssh):
        configs = [Path("/etc/ssh/sshd_config"), *sorted(Path("/etc/ssh/sshd_config.d").glob("*.conf"))]
        check_ssh_authentication(system("/usr/sbin/sshd", "-T").decode("ascii"),
                                 [path.read_text(encoding="utf-8") for path in configs])


def snapshot(family):
    return system("/usr/sbin/" + CHANNEL[family] + "-save", "-t", "filter").decode("ascii")


def restore(family, transaction, *, test=False):
    args = ("--wait", "5", "--noflush", *(("--test",) if test else ()))
    system("/usr/sbin/" + CHANNEL[family] + "-restore", *args, data=transaction.encode("ascii"))


def protected_input(name):
    secure_dir(ETC)
    require(re.fullmatch(r"[a-zA-Z0-9_-]+\.json", name) is not None, "configuration must be a filename in the protected directory")
    return secure_read(ETC / name)


def machine():
    return sha256(secure_read(Path("/etc/machine-id"), private=False).strip()).hexdigest()


def when(text):
    t = datetime.fromisoformat(text)
    require(t.utcoffset() is not None and t.utcoffset() == timedelta(0), "evidence timestamp must be UTC")
    return t


def check_evidence(raw, policy, *, after=None):
    evidence = decode_json(raw)
    applicable = AFTER_CHECKS if after else BEFORE_CHECKS
    fields(evidence, ("schema", "stage", "machine_sha256", "policy_sha256", "observed_utc",
                      "review_reference", "checks"))
    require(type(evidence["schema"]) is int and evidence["schema"] == 1
            and evidence["stage"] == ("after" if after else "before")
            and evidence["machine_sha256"] == machine() and evidence["policy_sha256"] == policy.digest,
            "approval does not match this host, policy, or stage")
    observed = when(evidence["observed_utc"])
    age = datetime.now(UTC) - observed
    require(timedelta(0) <= age <= timedelta(minutes=30), "approval evidence is stale or future")
    if after:
        require(observed >= when(after), "post-activation tests precede activation")
    require(isinstance(evidence["review_reference"], str)
            and re.fullmatch(r"[A-Za-z0-9_.-]{8,100}", evidence["review_reference"]),
            "review reference invalid")
    fields(evidence["checks"], applicable)
    require(all(evidence["checks"][name] is True for name in applicable), "required human or lab evidence is open")


def contexts(policy):
    current_host(policy)
    live = {}
    for family in FAMILIES:
        observed = snapshot(family)
        live[family] = (observed, inspected_ownership(observed))
    return live


def timer_name(record):
    return "cinevault-firewall-rollback-" + record["id"]


def timer_active(record):
    system(SYSTEMCTL, "is-active", "--quiet", timer_name(record) + ".timer")


def diagnostic(record):
    return {k: record[k] for k in ("id", "status", "armed_utc", "policy_sha256")}


def check_installation():
    require(Path(__file__).resolve() == ENTRY, "install the qualified runner before arming")
    for path in (ENTRY, LIB / "host_firewall_policy.py"):
        secure_read(path, private=False)


def apply(profile, approval):
    check_installation()
    raw = protected_input(profile)
    policy = load_policy(raw)
    check_evidence(protected_input(approval), policy)
    old = state()
    require(old is None or old["status"] == "rolled-back", "an active transaction or confirmed policy already exists")
    baseline = contexts(policy)
    require(len(baseline) == 2 and all(view == Ownership() for _, view in baseline.values()),
            "unexpected pre-existing managed state; manual review required")
    plans = {f: render(policy, f, view) for f, (_, view) in baseline.items()}
    for f, plan in plans.items():
        restore(f, plan, test=True)

    tx = secrets.token_hex(8)
    folder = STATE / tx
    folder.mkdir(mode=0o700)
    durable_write(folder / "policy.json", raw)
    record = {"id": tx, "status": "armed", "armed_utc": datetime.now(UTC).isoformat(),
              "policy_sha256": policy.digest, "snapshot_sha256": {}, "installed_sha256": {}}
    for f, (raw_snapshot, _) in baseline.items():
        evidence = raw_snapshot.encode("ascii")
        durable_write(folder / f"filter-v{f}.save", evidence)
        record["snapshot_sha256"][str(f)] = sha256(evidence).hexdigest()
    set_state(record)
    system("/usr/bin/systemd-run", "--quiet", "--collect", "--unit=" + timer_name(record),
           f"--on-active={ARM_SECONDS}s", "--timer-property=AccuracySec=1s",
           "--property=Type=exec", "--property=Restart=on-failure", "--property=RestartSec=5s",
           *PROGRAM, "rollback", tx)
    timer_active(record)
    for f, plan in plans.items():
        restore(f, plan)
    record["installed_sha256"] = installed_fingerprints()
    timer_active(record)
    set_state(record)
    return diagnostic(record)


def installed_fingerprints():
    fingerprints = {}
    for family in FAMILIES:
        observed = snapshot(family)
        require(inspected_ownership(observed).anchors == frozenset(HOOKS),
                "installed anchors differ from the qualified plan")
        fingerprints[str(family)] = chain_fingerprints(observed)
    return fingerprints


def staged_policy(record):
    folder = STATE / record["id"]
    secure_dir(folder)
    policy = load_policy(secure_read(folder / "policy.json"))
    require(policy.digest == record["policy_sha256"], "stored policy hash differs")
    return policy


def rollback(tx, manual=False):
    record = state()
    if record is None or record["id"] != tx or record["status"] == "rolled-back":
        return {"status": "no-matching-active-transaction"}
    if record["status"] == "confirmed" and not manual:
        return {"status": "already-confirmed"}
    # A Docker restart can temporarily detach an owned anchor. Preserve all
    # foreign chains, policies and rules. This runner only stages a first adoption.
    folder = STATE / tx
    secure_dir(folder)
    for f in FAMILIES:
        evidence = secure_read(folder / f"filter-v{f}.save")
        require(sha256(evidence).hexdigest() == record["snapshot_sha256"][str(f)]
                and inspected_ownership(evidence.decode("ascii")) == Ownership(),
                "baseline snapshot differs from the original ownership state")
    plans = {f: remove(inspected_ownership(snapshot(f), rollback=True)) for f in FAMILIES}
    for f, plan in plans.items():
        restore(f, plan, test=True)
    for f, plan in plans.items():
        restore(f, plan)
    require(all(inspected_ownership(snapshot(f), rollback=True) == Ownership() for f in FAMILIES),
            "rollback verification failed")
    record["status"] = "rolled-back"
    set_state(record)
    return diagnostic(record)


def confirm(tx, approval):
    record = state()
    require(record is not None and record["id"] == tx and record["status"] == "armed",
            "transaction is not awaiting confirmation")
    timer_active(record)
    policy = staged_policy(record)
    check_evidence(protected_input(approval), policy, after=record["armed_utc"])
    current_host(policy)
    require(installed_fingerprints() == record["installed_sha256"], "installed rules changed before confirmation")
    record["status"] = "confirmed"
    set_state(record)
    # The timer becomes a no-op as soon as the durable confirmed record exists.
    system(SYSTEMCTL, "stop", timer_name(record) + ".timer")
    return diagnostic(record)


def persist():
    record = state()
    if record is None or record["status"] == "rolled-back":
        return {"status": "no-confirmed-policy"}
    if record["status"] == "armed":
        return rollback(record["id"])
    policy = staged_policy(record)
    live = contexts(policy)
    plans = {}
    for f, (raw, view) in live.items():
        expected = record["installed_sha256"][str(f)]
        actual = chain_fingerprints(raw)
        require(all(expected.get(k) == v for k, v in actual.items()), "a managed chain has changed since confirmation")
        if view.anchors != frozenset(HOOKS):
            plans[f] = render(policy, f, view)
    for f, plan in plans.items():
        restore(f, plan, test=True)
    for f, plan in plans.items():
        restore(f, plan)
    require(installed_fingerprints() == record["installed_sha256"], "persisted rules could not be verified")
    return diagnostic(record)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "render"):
        p = args.add_parser(name, help="offline, no root and no network queries")
        p.add_argument("profile", type=Path)
        if name == "render":
            p.add_argument("--family", type=int, choices=FAMILIES, required=True)
    p = args.add_parser("audit", help="read-only host preflight and kernel syntax validation")
    p.add_argument("profile")
    p = args.add_parser("apply", help="first adoption only, with an attached rollback timer")
    p.add_argument("profile")
    p.add_argument("--approval", required=True)
    p = args.add_parser("confirm", help="persist an applied transaction after verification")
    p.add_argument("transaction")
    p.add_argument("--approval", required=True)
    p = args.add_parser("rollback", help="revert only chain ownership managed by this transaction")
    p.add_argument("transaction")
    p.add_argument("--remove-confirmed", action="store_true")
    args.add_parser("persist", help="systemd only, reconcile the last confirmed policy")
    options = parser.parse_args(argv)
    try:
        if options.command in {"validate", "render"}:
            with options.profile.open("rb") as stream:
                policy = load_policy(stream.read(64 * 1024 + 1))
            if options.command == "render":
                sys.stdout.write(render(policy, options.family))
                return 0
            result = {"status": "valid-offline", "role": policy.role,
                      "fixture": policy.fixture, "policy_sha256": policy.digest}
        elif options.command == "audit":
            require_root()
            policy = load_policy(protected_input(options.profile))
            live = contexts(policy)
            require(len(live) == 2, "one address family is missing")
            for f, (_, own) in live.items():
                restore(f, render(policy, f, own), test=True)
            result = {"status": "valid-kernel-syntax-no-commit", "role": policy.role,
                      "policy_sha256": policy.digest, "managed_hooks": {str(f): len(x[1].anchors) for f, x in live.items()}}
        else:
            with lock():
                if options.command == "apply":
                    result = apply(options.profile, options.approval)
                elif options.command == "confirm":
                    result = confirm(options.transaction, options.approval)
                elif options.command == "rollback":
                    result = rollback(options.transaction, options.remove_confirmed)
                else:
                    result = persist()
        print(json.dumps(result, sort_keys=True))
        return 0
    except PolicyError as exc:
        print("Firewall refused: " + str(exc), file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        print("Firewall refused: invalid local input or command failure", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
