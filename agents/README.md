# Subagent role prompts

Three subagent definitions that hold one Agent Relay role each for a pass under
[orchestrated delegation](../references/orchestrated-delegation.md):

| File | Role | Mutates | Returns |
| :--- | :--- | :--- | :--- |
| `relay-builder.md` | Builder | Only the brief's allowed surfaces | Agent Pass Record |
| `relay-executor.md` | Executor | Logs and evidence files only | Agent Pass Record |
| `relay-reviewer.md` | Reviewer | Nothing in the target | Agent Pass Record |

The dispatching agent holds Integrator authority (mission mode `orchestrate`) and is the only
writer to shared state.

## Contract

- **In:** a delegation brief built from [`assets/DELEGATION-BRIEF.md`](../assets/DELEGATION-BRIEF.md).
  Each agent first runs `scripts/validate_handoff.py --kind brief` on it, saving the output
  to `brief-check.log`, then checks what the validator does not (a record path in
  `Required deliverables`; for the Builder, a non-empty `Task` and `Allowed` and an
  authority source other than `none`). Validator exit 1 or a failed check stops the pass with
  `MISSING_BRIEF_FIELD`; any other failure to validate stops it with `BLOCKED`. Either way the
  agent writes a fixed fail-closed record that needs no filling in.
- **Out:** an Agent Pass Record built from [`assets/AGENT-PASS.md`](../assets/AGENT-PASS.md),
  written as the pass goes and checked with `scripts/validate_handoff.py --kind pass` before
  the agent returns.
- **Claim ceiling:** the brief's declared ceiling, and never above `EXECUTED`. The dispatching
  agent holds every returned claim at `ASSERTED` until it inspects the cited evidence.

## Pass-record extensions

The agents add three fields that `AGENT-PASS.md` does not define. All three are optional,
so records without them stay valid; `scripts/validate_handoff.py --kind pass` checks each
one when it is present.

- `Return reason:` why the pass ended, on the line after `Execution status:`:
  `COMPLETE`, `REGRESSION` (Builder), `CONFLICT` (Builder), `MISMATCH`, `BUDGET`, `BLOCKED`
  or `MISSING_BRIEF_FIELD`. This is a pass-level reason, separate from the cycle-level
  `Termination reason:`. The validator rejects other values and duplicates, `COMPLETE` with
  `Execution status: SKIPPED`, and `MISSING_BRIEF_FIELD` with any status but `SKIPPED`.
  This file owns the vocabulary; `RETURN_REASONS` in the validator mirrors it.
- `Authority provenance:` the brief's source carried unchanged, as the return contract
  requires, with its grant citations when grant-bearing.
- `Declared deviations:` the return contract's list of everything processed less than, or
  other than, the brief named. Required whenever `Return reason:` is present; `- none`
  counts.

## Installing

The files use the Claude Code subagent format (YAML frontmatter with `name`, `description`,
`tools` and `model`). They contain the placeholder `{{AGENT_RELAY_DIR}}` where a path to
this skill is needed. To install them, replace the placeholder with the absolute path of
this directory's parent and copy the files into `~/.claude/agents/` or a project's
`.claude/agents/`. Add any local rules (paths, environments, forbidden actions) after the
role text rather than editing it, so the role text stays shared.

Other agent CLIs can use the body text as a system prompt or prepend it to the brief.
