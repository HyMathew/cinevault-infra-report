"""Render the single-host, source-restricted demonstration proxy from observed lab facts."""

import argparse
import ipaddress
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "docker/caddy-demo/Caddyfile.template"
RFC1918 = tuple(
    ipaddress.ip_network(value)
    for value in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)


def render(address, vpn_cidr, operator_source):
    destination = ipaddress.ip_address(address)
    network = ipaddress.ip_network(vpn_cidr, strict=True)
    peer = ipaddress.ip_address(operator_source)
    if (
        destination.version != 4
        or network.version != 4
        or peer.version != 4
        or network.prefixlen < 24
        or not any(destination in scope for scope in RFC1918)
        or not any(network.subnet_of(scope) for scope in RFC1918)
        or peer not in network
        or peer == destination
    ):
        raise ValueError(
            "Require the private worker and an observed IPv4 VPN prefix /24 or narrower."
        )
    template = TEMPLATE.read_bytes()
    if template.count(b"@@DEMO_ADDRESS@@") != 2 or template.count(b"@@VPN_CIDR@@") != 1:
        raise ValueError("Unexpected proxy template")
    return template.replace(b"@@DEMO_ADDRESS@@", str(destination).encode()).replace(
        b"@@VPN_CIDR@@", str(network).encode()
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--address", required=True)
    parser.add_argument("--vpn-cidr", required=True)
    parser.add_argument("--operator-source", required=True)
    args = parser.parse_args(argv)
    try:
        sys.stdout.buffer.write(
            render(args.address, args.vpn_cidr, args.operator_source)
        )
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
