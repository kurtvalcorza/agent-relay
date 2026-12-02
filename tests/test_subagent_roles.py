"""Checks for the subagent role prompts in agents/."""

import pathlib
import re
import unittest

from scripts.validate_handoff import RETURN_REASONS, validate


ROOT = pathlib.Path(__file__).resolve().parents[1]
AGENTS = ROOT / "agents"
ROLES = {
    "relay-builder": "builder",
    "relay-executor": "executor",
    "relay-reviewer": "reviewer",
}
# Exact tool sets: a role that gains an editing tool fails here.
TOOLS = {
    "relay-builder": {"Read", "Write", "Edit", "Bash", "Glob", "Grep"},
    "relay-executor": {"Read", "Write", "Bash", "Glob", "Grep"},
    "relay-reviewer": {"Read", "Write", "Bash", "Glob", "Grep"},
}
# Return reasons each role must be able to give, besides COMPLETE.
REQUIRED_REASONS = {"MISSING_BRIEF_FIELD", "BLOCKED", "BUDGET", "COMPLETE"}
# Sentences that carry the fail-closed and return-contract behaviour. Removing or
# weakening one of them must fail a test.
REQUIRED_PHRASES = (
    "Validator exit 0 and every check holds: continue.",
    "Validator exit 1, or a check fails: stop with `Return reason: MISSING_BRIEF_FIELD`.",
    "stop with `Return reason: BLOCKED`.",
    "Required deliverables` names the path for your Agent Pass Record",
    "do not paste the validator's error lines into the record",
    "`Return reason:` one value from the table above",
    "Carry the brief's `Authority provenance` into your record unchanged.",
    "`orchestrator-judgment` is the dispatching agent's own authorization, never the owner's.",
    "record the doubt as a finding",
    "`Declared deviations:` a bulleted list",
    "residual risk and environment-specific gaps",
    "Before returning, run `validate_handoff.py --kind pass` on the record.",
)
ROLE_PHRASES = {
    "relay-builder": (
        "the `Authority provenance` source is not `none`",
        "`Task` lists at least one step;",
        "names at least one surface;",
        "Never push, open or update a PR",
    ),
    "relay-executor": (
        "gives the exact commands or procedure;",
        "is an out-of-lane finding: record it, never fix it.",
        "An unreleased session is a `BLOCKED` return",
    ),
    "relay-reviewer": (
        "A brief that names no lens means `standard`; that is not a reason to stop.",
        "**Never modify the reviewed target.**",
        "never `FIXED` or `DEFERRED`",
    ),
}
_FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
_RECORD_RE = re.compile(r"```markdown\n(# Agent Pass Record\n.*?)```", re.DOTALL)
_REASON_ROW_RE = re.compile(r"^\| `([^`]+)` \|", re.MULTILINE)
# Machine-specific paths must not reach a shared prompt.
_LOCAL_PATH_RE = re.compile(r"\b[A-Za-z]:[\\/]|/Users/|/home/|~/")
_UNFILLED_RE = re.compile(r"\[[^\]\n]*\]|<[^>\n]*>")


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

    def test_tool_sets_are_exact(self):
        for name, expected in TOOLS.items():
            with self.subTest(name=name):
                tools = {t.strip() for t in _frontmatter(_read(name))["tools"].split(",")}
                self.assertEqual(tools, expected)

    def test_prompts_use_the_protocol_validator_and_templates(self):
        for name in ROLES:
            with self.subTest(name=name):
                text = _read(name)
                for needle in (
                    "{{AGENT_RELAY_DIR}}/scripts/validate_handoff.py",
                    "--kind brief",
                    "--kind pass",
                    "{{AGENT_RELAY_DIR}}/assets/AGENT-PASS.md",
                    "brief-check.log",
                ):
                    self.assertIn(needle, text)

    def test_references_carry_the_install_prefix(self):
        for name in ROLES:
            with self.subTest(name=name):
                bare = re.findall(r"`(references/[^`]+)`", _read(name))
                self.assertEqual(bare, [])

    def test_fail_closed_and_return_contract_sentences_present(self):
        for name in ROLES:
            text = " ".join(_read(name).split())
            for phrase in REQUIRED_PHRASES + ROLE_PHRASES[name]:
                with self.subTest(name=name, phrase=phrase[:40]):
                    self.assertIn(" ".join(phrase.split()), text)

    def test_prompts_carry_no_machine_paths(self):
        for name in ROLES:
            with self.subTest(name=name):
                self.assertIsNone(_LOCAL_PATH_RE.search(_read(name)))

    def test_return_reasons_use_the_documented_vocabulary(self):
        readme = (AGENTS / "README.md").read_text(encoding="utf-8")
        vocabulary = {r.upper() for r in RETURN_REASONS}
        for reason in vocabulary:
            self.assertIn(f"`{reason}`", readme)
        for name in ROLES:
            with self.subTest(name=name):
                reasons = set(_REASON_ROW_RE.findall(_read(name)))
                self.assertLessEqual(reasons, vocabulary)
                self.assertLessEqual(REQUIRED_REASONS, reasons)

    def test_fail_closed_record_validates_for_both_stop_reasons(self):
        for name, role in ROLES.items():
            record = _fail_closed_record(_read(name))
            with self.subTest(name=name):
                self.assertTrue(record, "no fail-closed record found")
                self.assertIn(f"Role: {role}\n", record)
                self.assertIn("Execution status: SKIPPED\n", record)
            for reason in ("MISSING_BRIEF_FIELD", "BLOCKED"):
                with self.subTest(name=name, reason=reason):
                    filled = record.replace(
                        "Return reason: MISSING_BRIEF_FIELD", f"Return reason: {reason}"
                    )
                    self.assertEqual(validate(filled, kind="pass"), [])

    def test_fail_closed_record_needs_no_filling_in(self):
        for name in ROLES:
            with self.subTest(name=name):
                record = _fail_closed_record(_read(name))
                self.assertIsNone(_UNFILLED_RE.search(record))

    def test_fail_closed_record_check_is_discriminating(self):
        record = _fail_closed_record(_read("relay-builder"))
        for old, new in (
            ("Role: builder\n", ""),
            ("Authority provenance: none", "Authority provenance: owner-grant"),
            ("Return reason: MISSING_BRIEF_FIELD", "Return reason: NO-GO"),
            ("Execution status: SKIPPED", "Execution status: RAN"),
        ):
            with self.subTest(change=new or old.strip()):
                self.assertTrue(validate(record.replace(old, new), kind="pass"))


if __name__ == "__main__":
    unittest.main()
