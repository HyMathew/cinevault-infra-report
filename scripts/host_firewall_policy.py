"""Compile the CineVault host firewall. Rendering does not inspect a live host."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import re
from dataclasses import dataclass

INPUT = "CVF-INPUT"
PUBLISHED = "CVF-PUBLISHED"
HOOKS = (("INPUT", INPUT), ("DOCKER-USER", PUBLISHED))
ROLES = frozenset({"web", "data", "manager"})
REAL_RANGES = tuple(map(ipaddress.IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
EXAMPLE_RANGES = tuple(map(ipaddress.IPv4Network, ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")))
DOCKER_OVERLAY_GUARD = re.compile(
    r'-A INPUT -p udp -m policy --dir in --pol none -m udp --dport 4789 '
    r'-m bpf --bytecode "7,32 0 0 4294963252,7 0 0 0,64 0 0 4,116 0 0 8,'
    r'21 1 0 [0-9]{1,8},6 0 0 0,6 0 0 4294967295" -j DROP'
)


class PolicyError(ValueError):
    """Fixed diagnostic. Private addresses are never included."""


def require(condition: bool, label: str) -> None:
    if not condition:
        raise PolicyError(label)


def decode_json(raw: bytes) -> dict:
    def unique(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result

    require(len(raw) <= 64 * 1024, "JSON file too large")
    result = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(result, dict), "JSON object required")
    return result


def fields(obj, keys) -> None:
    require(isinstance(obj, dict) and obj.keys() == set(keys), "unexpected or missing configuration field")


def parse_network(value, minimum, ranges):
    require(isinstance(value, str) and "/" in value, "canonical IPv4 CIDR required")
    network = ipaddress.IPv4Network(value, strict=True)
    require(str(network) == value and network.prefixlen >= minimum, "CIDR is not canonical or too broad")
    require(any(network.subnet_of(r) for r in ranges), "CIDR is outside permitted address space")
    return network


def parse_sources(values, minimum, ranges):
    require(isinstance(values, list) and len(values) <= 16, "source list invalid or too large")
    parsed = [parse_network(x, minimum, ranges) for x in values]
    require(not any(a.overlaps(b) for i, a in enumerate(parsed) for b in parsed[i + 1:]), "source CIDRs overlap")
    return tuple(map(str, sorted(parsed)))


@dataclass(frozen=True)
class Policy:
    role: str
    fixture: bool
    interface: str
    node: ipaddress.IPv4Interface
    peers: tuple[tuple[str, str], ...]
    ssh: tuple[str, ...]
    legacy: tuple[str, ...]
    demo: tuple[str, ...]
    digest: str

    @property
    def publication_sources(self):
        return ((8080, self.legacy), (8443, self.demo)) if self.role == "web" else ()


def load_policy(raw: bytes) -> Policy:
    cfg = decode_json(raw)
    fields(cfg, ("schema", "fixture", "role", "interface", "node_ipv4", "peers_ipv4",
                 "ssh_sources_v4", "legacy_web_sources_v4", "demo_https_sources_v4"))
    require(type(cfg["schema"]) is int and cfg["schema"] == 1 and type(cfg["fixture"]) is bool,
            "unsupported policy schema")
    require(isinstance(cfg["role"], str) and cfg["role"] in ROLES, "invalid node role")
    require(isinstance(cfg["interface"], str) and re.fullmatch(r"[a-z][a-z0-9]{0,14}", cfg["interface"])
            and cfg["interface"] != "lo", "invalid underlay interface")
    ranges = EXAMPLE_RANGES if cfg["fixture"] else REAL_RANGES
    node = ipaddress.IPv4Interface(cfg["node_ipv4"])
    require(isinstance(cfg["node_ipv4"], str) and str(node) == cfg["node_ipv4"]
            and node.network.prefixlen == 28 and any(node.network.subnet_of(r) for r in ranges),
            "node requires the observed canonical IPv4 /28 underlay")
    require(node.ip not in (node.network.network_address, node.network.broadcast_address), "invalid node address")
    fields(cfg["peers_ipv4"], ROLES - {cfg["role"]})
    peers = []
    for role, value in sorted(cfg["peers_ipv4"].items()):
        require(isinstance(value, str), "peer requires an exact IPv4 address")
        peer = ipaddress.IPv4Address(value)
        require(peer in node.network and peer not in {node.ip, node.network.broadcast_address, node.network.network_address},
                "peer is not a distinct host on this underlay")
        peers.append((role, str(peer) + "/32"))
    require(len({x[1] for x in peers}) == 2, "duplicate peer address")
    ssh = parse_sources(cfg["ssh_sources_v4"], 32, ranges)
    legacy = parse_sources(cfg["legacy_web_sources_v4"], 24, ranges)
    demo = parse_sources(cfg["demo_https_sources_v4"], 24, ranges)
    require(bool(ssh), "at least one verified IPv4 SSH source is required")
    require((bool(legacy) and bool(demo)) if cfg["role"] == "web" else not (legacy or demo),
            "each Web publication needs its own confirmed source set")
    return Policy(cfg["role"], cfg["fixture"], cfg["interface"], node, tuple(peers), ssh, legacy, demo,
                  hashlib.sha256(raw).hexdigest())


def chain_rules(policy: Policy, family: int) -> list[str]:
    inp, fwd = INPUT, PUBLISHED
    established = "-m conntrack --ctstate RELATED,ESTABLISHED"
    incoming = f"-i {policy.interface}"
    # Return allowed input to the host chain so Docker's encryption guards still run.
    lines = [f"-A {inp} -i lo -j RETURN", f"-A {inp} {established} -j RETURN",
             f"-A {fwd} {established} -j RETURN"]
    if family == 4:
        local = f"{policy.node.ip}/32"
        host = f"{incoming} -d {local}"
        for icmp_type in (3, 11, 12):
            lines.append(f"-A {inp} {incoming} -p icmp -m icmp --icmp-type {icmp_type} -j RETURN")
        for source in sorted({*policy.ssh, *(str(x[1]) for x in policy.peers)}):
            lines.append(f"-A {inp} {host} -s {source} -p icmp -m icmp --icmp-type 8 "
                         "-m limit --limit 8/sec --limit-burst 16 -j RETURN")
        for source in policy.ssh:
            lines.append(f"-A {inp} {host} -s {source} -p tcp -m tcp --dport 22 -j RETURN")
        for _, source in policy.peers:
            ports = "2377,7946" if policy.role == "manager" else "7946"
            lines.append(f"-A {inp} {host} -s {source} -p tcp -m multiport --dports {ports} -j RETURN")
            lines.append(f"-A {inp} {host} -s {source} -p udp -m multiport --dports 7946,4789 -j RETURN")
            lines.append(f"-A {inp} {host} -s {source} -p esp -j RETURN")
        forwarded = f"{incoming} -m conntrack --ctstate DNAT --ctdir ORIGINAL --ctorigdst {local}"
        for port, sources in policy.publication_sources:
            for source in sources:
                lines.append(f"-A {inp} {host} -s {source} -p tcp -m tcp --dport {port} -j RETURN")
                # RETURN allows Docker to make its own forwarding decision.
                lines.append(f"-A {fwd} -s {source} -p tcp {forwarded} --ctorigdstport {port} -j RETURN")
        lines.append(f"-A {fwd} {forwarded} -j DROP")
    elif family == 6:
        # Keep errors and on-link Neighbor Discovery. New peer/admin/app sessions
        # are IPv4-only in this policy because no authorized IPv6 source was observed.
        for icmp_type in (1, 2, 3, 4):
            lines.append(f"-A {inp} {incoming} -p ipv6-icmp -m icmp6 --icmpv6-type {icmp_type} -j RETURN")
        for icmp_type in (133, 134, 135, 136):
            lines.append(f"-A {inp} {incoming} -p ipv6-icmp -m icmp6 --icmpv6-type {icmp_type} "
                         "-m hl --hl-eq 255 -j RETURN")
        lines.append(f"-A {fwd} {incoming} -m conntrack --ctstate DNAT --ctdir ORIGINAL -j DROP")
    else:
        raise PolicyError("invalid address family")
    return [*lines, f"-A {inp} -j DROP", f"-A {fwd} -j RETURN"]


@dataclass(frozen=True)
class Ownership:
    chains: frozenset[str] = frozenset()
    anchors: frozenset[tuple[str, str]] = frozenset()


def inspected_ownership(snapshot: str, *, rollback: bool = False) -> Ownership:
    """Fail closed on unexpected host policy, foreign hooks or a changed Docker order."""
    lines = snapshot.splitlines()
    require(lines.count("*filter") == 1 and lines.count("COMMIT") == 1, "invalid filter table snapshot")
    if not rollback:
        require(any(x.startswith(":INPUT ACCEPT ") for x in lines), "unexpected INPUT default policy")
        require(any(x.startswith(":DOCKER-USER - ") for x in lines), "DOCKER-USER is absent")
        forwarding = [line for line in lines if line.startswith("-A FORWARD ")]
        hook = "-A FORWARD -j DOCKER-USER"
        require(forwarding.count(hook) == 1 and forwarding[0] == hook, "unexpected Docker forwarding order")
    chains = frozenset(chain for _, chain in HOOKS if any(line.startswith(f":{chain} - ") for line in lines))
    anchors = set()
    for parent, chain in HOOKS:
        expected = f"-A {parent} -j {chain}"
        rules = [line for line in lines if line.startswith(f"-A {parent} ")]
        own = [line for line in rules if line == expected]
        if not rollback:
            foreign = [line for line in rules if line != expected]
            require(not foreign or (parent == "INPUT" and all(DOCKER_OVERLAY_GUARD.fullmatch(line)
                                                             for line in foreign)),
                    "existing INPUT or DOCKER-USER policy differs from inventory")
        require(len(own) <= 1, "duplicate managed anchor")
        if own:
            require(chain in chains, "managed anchor refers to a missing chain")
            anchors.add((parent, chain))
        # Anchors allow exactly one inbound reference; no other component may use this namespace.
        matches = [line for line in lines if f" -j {chain}" in line or f" -g {chain}" in line]
        require(matches == own, "managed chain is referenced by a foreign rule")
    if not rollback:
        for line in lines:
            if line.startswith("-A " + INPUT + " ") or line.startswith("-A " + PUBLISHED + " "):
                require(line.rsplit(" -j ", 1)[-1] in {"RETURN", "DROP"}, "unexpected managed-chain action")
    return Ownership(chains, frozenset(anchors))


def render(policy: Policy, family: int, state: Ownership = Ownership()) -> str:
    lines = ["*filter", *(f":{chain} - [0:0]" for _, chain in HOOKS)]
    for parent, chain in HOOKS:
        if (parent, chain) in state.anchors:
            lines.append(f"-D {parent} -j {chain}")
        lines.append(f"-I {parent} 1 -j {chain}")
    return "\n".join([*lines, *chain_rules(policy, family), "COMMIT", ""])


def remove(state: Ownership) -> str:
    lines = ["*filter"]
    for parent, chain in HOOKS:
        if (parent, chain) in state.anchors:
            lines.append(f"-D {parent} -j {chain}")
        if chain in state.chains:
            lines.extend((f"-F {chain}", f"-X {chain}"))
    return "\n".join([*lines, "COMMIT", ""])

def chain_fingerprints(snapshot: str) -> dict[str, str]:
    """Hash canonical rules emitted by xtables-save, without packet counters."""
    result = {}
    for _, chain in HOOKS:
        if any(line.startswith(f":{chain} - ") for line in snapshot.splitlines()):
            lines = [line for line in snapshot.splitlines() if line.startswith(f"-A {chain} ")]
            result[chain] = hashlib.sha256("\n".join(lines).encode("ascii")).hexdigest()
    return result
