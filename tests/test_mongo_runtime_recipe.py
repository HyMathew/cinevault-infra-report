"""Static contract tests for the hardened staging MongoDB runtime recipe.

Checks docker/mongodb-staging/Dockerfile, docs/staging-mongodb.md,
stack.mongodb-staging.yaml, and tools/mongodb_backup/upstream.lock.json offline
without requiring Docker, VM access, or external packages.
"""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE = ROOT / "docker/mongodb-staging/Dockerfile"
DOC_FILE = ROOT / "docs/staging-mongodb.md"
STACK_FILE = ROOT / "stack.mongodb-staging.yaml"
BACKUP_LOCK = ROOT / "tools/mongodb_backup/upstream.lock.json"
QUALIFICATION_SOURCES = ROOT / ".github/qualification-sources.json"

BASE_IMAGE = (
    "mongo@sha256:"
    "d819ca7f8e564eb253ae6dc9cac330386c56e6919f3570a74c04f04679433117"
)
JSYAML_VERSION = "3.15.2"
JSYAML_SHA256 = (
    "7f005cf0b8ee639b4557e0e321dc067c1f2aa0a442d096e03f2ab53353738794"
)
REMOVED_TOOLS = (
    "bsondump",
    "mongodump",
    "mongoexport",
    "mongofiles",
    "mongoimport",
    "mongorestore",
    "mongostat",
    "mongotop",
)
REMOVED_PACKAGES = (
    "mongodb-org",
    "mongodb-org-tools",
    "mongodb-database-tools",
)


def parse_dockerfile(text: str) -> list[tuple[str, str]]:
    """Parse a Dockerfile into logical (INSTRUCTION, argument) tuples."""
    instructions: list[tuple[str, str]] = []
    buffer: list[str] = []
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not buffer and (not stripped or stripped.startswith("#")):
            continue
        if buffer and stripped.startswith("#"):
            continue
        if stripped.endswith("\\"):
            buffer.append(stripped[:-1].rstrip())
            continue
        buffer.append(stripped)
        joined = " ".join(part for part in buffer if part)
        buffer.clear()
        parts = joined.split(None, 1)
        if parts:
            instructions.append((parts[0].upper(), parts[1] if len(parts) > 1 else ""))
    if buffer:
        joined = " ".join(part for part in buffer if part)
        parts = joined.split(None, 1)
        if parts:
            instructions.append((parts[0].upper(), parts[1] if len(parts) > 1 else ""))
    return instructions


def extract_mongo_service_block(stack_text: str) -> str:
    """Extract the `mongo:` service block from stack.mongodb-staging.yaml."""
    match = re.search(
        r"^  mongo:\n(.*?)(?=^  [a-zA-Z0-9_-]+:|\Z)",
        stack_text,
        flags=re.MULTILINE | re.DOTALL,
    )
    if match is None:
        raise AssertionError("mongo service block not found in stack.mongodb-staging.yaml")
    return match.group(1)


class TestMongoRuntimeRecipe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dockerfile_raw = DOCKERFILE.read_bytes()
        cls.dockerfile_text = cls.dockerfile_raw.decode("utf-8")
        cls.instructions = parse_dockerfile(cls.dockerfile_text)
        cls.doc_text = DOC_FILE.read_text(encoding="utf-8")
        cls.stack_text = STACK_FILE.read_text(encoding="utf-8")
        cls.mongo_block = extract_mongo_service_block(cls.stack_text)

    def _by_op(self, op: str) -> list[str]:
        return [arg for name, arg in self.instructions if name == op]

    def _run_script(self) -> str:
        runs = self._by_op("RUN")
        self.assertEqual(len(runs), 1, "Expected a single minimal hardening RUN layer")
        return runs[0]

    def test_line_endings_are_lf(self):
        self.assertNotIn(b"\r\n", self.dockerfile_raw)
        self.assertNotIn(b"\r\n", DOC_FILE.read_bytes())
        self.assertNotIn(b"\r\n", Path(__file__).read_bytes())

    def test_exact_base_and_jsyaml_patch_preserved(self):
        froms = self._by_op("FROM")
        self.assertEqual(froms, ["scratch AS yaml-package", BASE_IMAGE])

        adds = self._by_op("ADD")
        self.assertEqual(len(adds), 1)
        self.assertIn(f"--checksum=sha256:{JSYAML_SHA256}", adds[0])
        self.assertIn(f"js-yaml-{JSYAML_VERSION}.tgz /js-yaml.tgz", adds[0])

        envs = " ".join(self._by_op("ENV"))
        self.assertIn(f"JSYAML_VERSION={JSYAML_VERSION}", envs)
        self.assertIn(f"JSYAML_CHECKSUM={JSYAML_SHA256}", envs)

        args = self._by_op("ARG")
        self.assertIn("SOURCE_DATE_EPOCH=1795219200", args)

        run = self._run_script()
        self.assertIn(
            "--mount=type=bind,from=yaml-package,source=/js-yaml.tgz,target=/run/js-yaml.tgz,readonly",
            run,
        )
        self.assertIn('sha256sum -c -', run)
        self.assertIn('test "$(readlink /js-yaml.js)" = /opt/js-yaml/dist/js-yaml.js', run)
        self.assertIn('test "$(jq -r .version /opt/js-yaml/package.json)" = "$JSYAML_VERSION"', run)

    def test_removes_gosu_entrypoint_and_database_tools_in_dependency_order(self):
        run = self._run_script()
        self.assertIn("rm -- /usr/local/bin/gosu /usr/local/bin/docker-entrypoint.sh", run)

        meta_purge = "dpkg --log=/dev/null --purge mongodb-org mongodb-org-tools"
        tools_purge = "dpkg --log=/dev/null --purge mongodb-database-tools"
        self.assertIn(meta_purge, run)
        self.assertIn(tools_purge, run)
        self.assertLess(
            run.index(meta_purge),
            run.index(tools_purge),
            "Metapackages must be purged before mongodb-database-tools",
        )

    def test_recipe_verifies_dpkg_mongod_mongosh_and_absences(self):
        run = self._run_script()
        self.assertIn('test -z "$(dpkg --audit)"', run)
        self.assertIn(
            'apt-get -o Debug::NoLocking=1 -o Dir::Cache::pkgcache="" '
            '-o Dir::Cache::srcpkgcache="" check',
            run,
        )
        for pkg in REMOVED_PACKAGES:
            self.assertIn(pkg, run)
        self.assertIn(
            'test "$(dpkg-query -W -f=\'${Status}\' mongodb-org-server)" = "install ok installed"',
            run,
        )
        self.assertIn('test "$(id -u mongodb)" = 999', run)
        self.assertIn('test "$(id -g mongodb)" = 999', run)
        self.assertIn("test -x /usr/bin/mongod", run)
        self.assertIn("mongod --version | grep -Fq 'db version v8.0.38'", run)
        self.assertIn('test -x "$(command -v mongosh)"', run)
        self.assertIn("MONGOSH_DISABLE_TELEMETRY=1 mongosh --version", run)
        self.assertIn("test ! -e /usr/local/bin/gosu", run)
        self.assertIn("test ! -e /usr/local/bin/docker-entrypoint.sh", run)
        self.assertIn('test -z "$(command -v gosu || true)"', run)
        self.assertIn('test -z "$(command -v docker-entrypoint.sh || true)"', run)
        for tool in REMOVED_TOOLS:
            self.assertIn(tool, run)
        self.assertIn('test ! -e "/usr/bin/$tool"', run)
        self.assertIn('test -z "$(command -v "$tool" || true)"', run)
        # POSIX sh `set -e` ignores non-zero exit from negated `! cmd` pipelines.
        self.assertNotRegex(run, r"(?:^|[;\n])\s*!\s+command\s+-v\b")

    def test_deterministic_timestamps_without_extra_dependencies(self):
        run = self._run_script()
        self.assertIn("--mount=type=tmpfs,target=/tmp", run)
        self.assertIn("--log=/dev/null", run)
        self.assertIn('touch -d "@$SOURCE_DATE_EPOCH" /opt/js-yaml /opt/js-yaml/dist', run)
        self.assertIn('-exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +', run)

    def test_no_bypass_force_flags_heuristic_removals_or_scanner_exclusions(self):
        run = self._run_script()
        forbidden_patterns = (
            r"--force",
            r"autoremove",
            r"\bapt-get\s+(?:update|install|remove|purge|upgrade)\b",
            r"\bapt\s+(?:update|install|remove|purge)\b",
            r"\b(?:curl|wget|npm|pip)\b",
            r"\brm\s+[^;]*(?:/usr/lib|/lib/|mongodb-org-server|mongosh|/usr/bin/mongod\b)",
            r"grype|syft|ignore",
        )
        for pattern in forbidden_patterns:
            with self.subTest(pattern=pattern):
                self.assertIsNone(
                    re.search(pattern, run, flags=re.IGNORECASE),
                    f"Forbidden construct matched in RUN: {pattern}",
                )

        # Allowlist check: only the exact unused files and packages are removed.
        rm_invocations = re.findall(r"\brm\s+[^;]+", run)
        self.assertEqual(
            rm_invocations,
            ["rm -- /usr/local/bin/gosu /usr/local/bin/docker-entrypoint.sh"],
        )
        purge_invocations = re.findall(r"\bdpkg\s+[^;]*--purge\s+[^;]+", run)
        self.assertEqual(
            purge_invocations,
            [
                "dpkg --log=/dev/null --purge mongodb-org mongodb-org-tools",
                "dpkg --log=/dev/null --purge mongodb-database-tools",
            ],
        )

        # Ensure no scanner ignore/config file was introduced in root or recipe dir.
        for candidate_dir in (ROOT, DOCKERFILE.parent):
            for name in (".grype.yaml", ".grype.yml", "grype.yaml", "grype.yml", ".syft.yaml"):
                self.assertFalse(
                    (candidate_dir / name).exists(),
                    f"Unexpected scanner config file: {candidate_dir / name}",
                )

    def test_dedicated_nonroot_mongod_defaults_and_no_new_ports(self):
        users = self._by_op("USER")
        self.assertEqual(users, ["999:999"])

        entrypoints = self._by_op("ENTRYPOINT")
        self.assertEqual(len(entrypoints), 1)
        entrypoint = json.loads(entrypoints[0])
        self.assertEqual(entrypoint, ["/usr/bin/mongod"])

        cmds = self._by_op("CMD")
        self.assertEqual(len(cmds), 1)
        cmd = json.loads(cmds[0])
        self.assertIsInstance(cmd, list)
        self.assertIn("--auth", cmd)
        self.assertIn("--bind_ip", cmd)
        self.assertEqual(cmd[cmd.index("--bind_ip") + 1], "127.0.0.1")
        self.assertNotIn("--bind_ip_all", cmd)
        self.assertIn("--tlsMode", cmd)
        self.assertEqual(cmd[cmd.index("--tlsMode") + 1], "requireTLS")
        self.assertNotIn("--tlsCertificateKeyFile", cmd)

        self.assertEqual(self._by_op("EXPOSE"), [], "Recipe must not expose new ports")

    def test_stack_contract_unchanged_and_free_of_removed_binaries(self):
        self.assertIn('user: "999:999"', self.mongo_block)
        self.assertIn("read_only: true", self.mongo_block)
        self.assertIn("cap_drop: [ALL]", self.mongo_block)
        self.assertIn("entrypoint: [mongod]", self.mongo_block)
        self.assertIn("--auth", self.mongo_block)
        self.assertIn("--keyFile", self.mongo_block)
        self.assertIn("--tlsMode", self.mongo_block)
        self.assertIn("requireTLS", self.mongo_block)
        self.assertIn("--tlsCertificateKeyFile", self.mongo_block)
        self.assertIn("--tlsCAFile", self.mongo_block)
        self.assertIn("- mongosh", self.mongo_block)
        self.assertNotRegex(
            self.mongo_block, re.compile(r"^\s*ports\s*:", re.MULTILINE)
        )

        for forbidden in ("gosu", "docker-entrypoint", *REMOVED_TOOLS):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.mongo_block)

    def test_portable_operator_backup_and_qualification_manifest_preserved(self):
        lock = json.loads(BACKUP_LOCK.read_text(encoding="utf-8"))
        self.assertEqual(lock["mongodb_tools"], "100.20.0")
        self.assertEqual(lock["age"], "1.3.2")
        self.assertEqual(lock["mongo_servers"], ["8.0.34", "8.0.38"])

        qual = json.loads(QUALIFICATION_SOURCES.read_text(encoding="utf-8"))
        self.assertEqual(set(qual), {"api", "web"})
        for role, sha in qual.items():
            self.assertRegex(sha, r"^[0-9a-f]{40}$", role)

    def test_documentation_covers_hardening_limits_and_unexecuted_status(self):
        required_snippets = (
            "06:27 UTC",
            "40 avis High et 3 Critical",
            "/usr/local/bin/gosu",
            "1.24.6",
            "mongodb-database-tools",
            "100.20.1",
            "golang.org/x/net",
            "0.61.0",
            "USER 999:999",
            'ENTRYPOINT ["/usr/bin/mongod"]',
            "squashed",
            "all-layers",
            "tools/mongodb_backup",
            "100.20.0",
            "docker buildx build --network none --provenance=false --sbom=false --platform linux/amd64",
            "rejeu local du couple Magnum Opus",
        )
        for snippet in required_snippets:
            with self.subTest(snippet=snippet):
                self.assertIn(snippet, self.doc_text)


if __name__ == "__main__":
    unittest.main()
