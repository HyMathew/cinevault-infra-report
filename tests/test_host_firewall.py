"""Regression cases for the host firewall plan and staged adoption gates."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import host_firewall as runner
import host_firewall_policy as firewall


def fixture(role="web"):
    return (ROOT / "tools/host_firewall" / f"{role}.example.json").read_bytes()


class HostFirewallTests(unittest.TestCase):
    def test_scoped_ipv4_publications(self):
        policy = firewall.load_policy(fixture())
        plan = firewall.render(policy, 4)
        self.assertIn("--ctorigdstport 8080 -j RETURN", plan)
        self.assertIn("--ctorigdstport 8443 -j RETURN", plan)
        self.assertIn("--ctstate DNAT --ctdir ORIGINAL --ctorigdst", plan)
        self.assertNotIn("--dport 27017", plan)
        self.assertNotIn("--dport 8000", plan)
        self.assertIn("-A CVF-INPUT -j DROP", plan)
        self.assertNotIn("-j ACCEPT", plan)
        self.assertIn("-A CVF-PUBLISHED -j RETURN", plan)
        for _, peer in policy.peers:
            self.assertIn(f"-s {peer} -p esp -j RETURN", plan)

    def test_swarm_control_manager_only_and_ipv6_link_controls(self):
        for role in firewall.ROLES:
            with self.subTest(role=role):
                policy = firewall.load_policy(fixture(role))
                v4 = firewall.render(policy, 4)
                self.assertEqual(role == "manager", "2377,7946" in v4)
                self.assertEqual(role == "web", "--dport 8443" in v4)
                v6 = firewall.render(policy, 6)
                self.assertNotIn("--dport", v6)
                self.assertIn("--icmpv6-type 135 -m hl --hl-eq 255", v6)
                self.assertIn("-A CVF-INPUT -j DROP", v6)

    def test_rejects_broad_or_duplicate_private_sources(self):
        for values in (["0.0.0.0/0"], ["198.51.100.0/23"],
                       ["198.51.100.4/32", "198.51.100.4/32"], []):
            with self.subTest(values=values):
                cfg = json.loads(fixture())
                cfg["ssh_sources_v4"] = values
                with self.assertRaises((ValueError, firewall.PolicyError)):
                    firewall.load_policy(json.dumps(cfg).encode())

    def test_vpn_subnet_requires_key_only_ssh(self):
        cfg = json.loads(fixture())
        cfg["ssh_sources_v4"] = ["198.51.100.0/24"]
        policy = firewall.load_policy(json.dumps(cfg).encode())
        self.assertIn("-s 198.51.100.0/24 -p tcp -m tcp --dport 22 -j RETURN",
                      firewall.render(policy, 4))
        secure = ("pubkeyauthentication yes\npasswordauthentication no\n"
                  "kbdinteractiveauthentication no\nhostbasedauthentication no\n"
                  "gssapiauthentication no\npermitemptypasswords no\n")
        standard = ["Include /etc/ssh/sshd_config.d/*.conf\n", "PasswordAuthentication no\n"]
        runner.check_ssh_authentication(secure, standard)
        for effective, configs in (
            (secure.replace("passwordauthentication no", "passwordauthentication yes"), standard),
            (secure, [*standard, "Match User someone\nPasswordAuthentication yes\n"]),
            (secure, [*standard, "Include /tmp/other.conf\n"]),
        ):
            with self.subTest(effective=effective, configs=configs):
                with self.assertRaises(firewall.PolicyError):
                    runner.check_ssh_authentication(effective, configs)

    def test_conflict_detected_and_isolated_rollback_keeps_foreign_rules(self):
        baseline = "*filter\n:INPUT ACCEPT [0:0]\n:DOCKER-USER - [0:0]\n-A FORWARD -j DOCKER-USER\nCOMMIT\n"
        self.assertEqual(firewall.inspected_ownership(baseline), firewall.Ownership())
        external = baseline.replace("COMMIT", "-A INPUT -j ACCEPT\nCOMMIT")
        with self.assertRaises(firewall.PolicyError):
            firewall.inspected_ownership(external)
        self.assertEqual(firewall.remove(firewall.inspected_ownership(external, rollback=True)), "*filter\nCOMMIT\n")

    def test_existing_docker_encryption_guard_keeps_its_drop_decision(self):
        guard = ('-A INPUT -p udp -m policy --dir in --pol none -m udp --dport 4789 '
                 '-m bpf --bytecode "7,32 0 0 4294963252,7 0 0 0,64 0 0 4,116 0 0 8,'
                 '21 1 0 4096,6 0 0 0,6 0 0 4294967295" -j DROP')
        baseline = ("*filter\n:INPUT ACCEPT [0:0]\n:DOCKER-USER - [0:0]\n"
                    "-A FORWARD -j DOCKER-USER\n" + guard + "\nCOMMIT\n")
        self.assertEqual(firewall.inspected_ownership(baseline), firewall.Ownership())
        plan = firewall.render(firewall.load_policy(fixture()), 4)
        self.assertIn("-I INPUT 1 -j CVF-INPUT", plan)
        self.assertIn("--dports 7946,4789 -j RETURN", plan)
        self.assertNotIn(guard, plan)
        self.assertNotIn("-j ACCEPT", plan)
        for unexpected in (
            baseline.replace("-j DROP", "-j ACCEPT"),
            baseline.replace("--dport 4789", "--dport 7946"),
            baseline.replace(":INPUT ACCEPT", ":INPUT DROP"),
        ):
            with self.subTest(unexpected=unexpected):
                with self.assertRaises(firewall.PolicyError):
                    firewall.inspected_ownership(unexpected)

    def test_live_fixture_is_rejected_before_any_system_call(self):
        with patch.object(runner, "system") as system:
            with self.assertRaisesRegex(firewall.PolicyError, "documentation fixture"):
                runner.current_host(firewall.load_policy(fixture()))
            system.assert_not_called()


if __name__ == "__main__":
    unittest.main()
