"""Checks for the subagent role prompts in agents/."""

import pathlib
import re
import unittest

from scripts.validate_handoff import validate


ROOT = pathlib.Path(__file__).resolve().parents[1]
AGENTS = ROOT / "agents"
ROLES = {
    "relay-builder": "builder",
    "relay-executor": "executor",
    "relay-reviewer": "reviewer",
}
RETURN_REASONS = {
    "COMPLETE",
    "REGRESSION",
    "CONFLICT",
    "MISMATCH",
    "BUDGET",
    "BLOCKED",
    "MISSING_BRIEF_FIELD",
}
_FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
_RECORD_RE = re.compile(r"```markdown\n(# Agent Pass Record\n.*?)```", re.DOTALL)
_REASON_ROW_RE = re.compile(r"^\| `([A-Z_]+)` \|", re.MULTILINE)
# Machine-specific paths must not reach a shared prompt.
_LOCAL_PATH_RE = re.compile(r"[A-Za-z]:\\|/Users/|/home/|~/")


def _read(name: str) -> str:
    return (AGENTS / f"{name}.md").read_text(encoding="utf-8")


def _frontmatter(text: str) -> dict:
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return {}
    fields = {}
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


def _fail_closed_record(text: str) -> str:
    match = _RECORD_RE.search(text)
    return match.group(1) if match else ""


class SubagentRoleTests(unittest.TestCase):
    def test_frontmatter_names_match_files(self):
        for name in ROLES:
            with self.subTest(name=name):
                fields = _frontmatter(_read(name))
                self.assertEqual(fields.get("name"), name)
                for key in ("description", "tools", "model"):
                    self.assertTrue(fields.get(key), f"missing {key}")

    def test_only_builder_can_edit(self):
        for name in ROLES:
            with self.subTest(name=name):
                tools = {t.strip() for t in _frontmatter(_read(name))["tools"].split(",")}
                self.assertEqual("Edit" in tools, name == "relay-builder")

    def test_prompts_use_the_protocol_validator_and_templates(self):
        for name in ROLES:
            with self.subTest(name=name):
                text = _read(name)
                for needle in (
                    "{{AGENT_RELAY_DIR}}/scripts/validate_handoff.py",
                    "--kind brief",
                    "--kind pass",
                    "{{AGENT_RELAY_DIR}}/assets/AGENT-PASS.md",
                    "Authority provenance:",
                    "Declared deviations:",
                ):
                    self.assertIn(needle, text)

    def test_prompts_carry_no_machine_paths(self):
        for name in ROLES:
            with self.subTest(name=name):
                self.assertIsNone(_LOCAL_PATH_RE.search(_read(name)))

    def test_return_reasons_use_the_documented_vocabulary(self):
        readme = (AGENTS / "README.md").read_text(encoding="utf-8")
        for reason in RETURN_REASONS:
            self.assertIn(f"`{reason}`", readme)
        for name in ROLES:
            with self.subTest(name=name):
                reasons = set(_REASON_ROW_RE.findall(_read(name)))
                self.assertTrue(reasons)
                self.assertLessEqual(reasons, RETURN_REASONS)
                self.assertIn("COMPLETE", reasons)

    def test_fail_closed_record_validates_as_a_pass(self):
        for name, role in ROLES.items():
            with self.subTest(name=name):
                record = _fail_closed_record(_read(name))
                self.assertTrue(record, "no fail-closed record found")
                self.assertEqual(validate(record, kind="pass"), [])
                self.assertIn(f"Role: {role}\n", record)
                self.assertIn("Return reason: MISSING_BRIEF_FIELD\n", record)
                self.assertIn("Execution status: SKIPPED\n", record)

    def test_fail_closed_record_check_is_discriminating(self):
        record = _fail_closed_record(_read("relay-builder"))
        broken = record.replace("Role: builder\n", "")
        self.assertIn("missing field: Role:", validate(broken, kind="pass"))
        broken = record.replace("Authority provenance: none", "Authority provenance: owner-grant")
        self.assertTrue(validate(broken, kind="pass"))


if __name__ == "__main__":
    unittest.main()
