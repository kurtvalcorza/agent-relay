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
  Each agent first runs `scripts/validate_handoff.py --kind brief` on it and refuses to start
  when that fails, or when `Required deliverables` names no path for the pass record.
- **Out:** an Agent Pass Record built from [`assets/AGENT-PASS.md`](../assets/AGENT-PASS.md),
  written as the pass goes and checked with `scripts/validate_handoff.py --kind pass` before
  the agent returns.
- **Claim ceiling:** the brief's declared ceiling, and never above `EXECUTED`. The dispatching
  agent holds every returned claim at `ASSERTED` until it inspects the cited evidence.

## Pass-record extensions

The agents add three fields that `AGENT-PASS.md` does not define. The validator accepts
fields it does not know, so the records stay valid.

- `Return reason:` why the pass ended, on the line after `Execution status:`:
  `COMPLETE`, `REGRESSION` (Builder), `CONFLICT` (Builder), `MISMATCH`, `BUDGET`, `BLOCKED`
  or `MISSING_BRIEF_FIELD`. This is a pass-level reason, separate from the cycle-level
  `Termination reason:`.
- `Authority provenance:` the brief's source carried unchanged, as the return contract
  requires. The validator already checks this field when present.
- `Declared deviations:` the return contract's list of everything processed less than, or
  other than, the brief named.

## Installing

The files use the Claude Code subagent format (YAML frontmatter with `name`, `description`,
`tools` and `model`). They contain the placeholder `{{AGENT_RELAY_DIR}}` where a path to
this skill is needed. To install them, replace the placeholder with the absolute path of
this directory's parent and copy the files into `~/.claude/agents/` or a project's
`.claude/agents/`. Add any local rules (paths, environments, forbidden actions) after the
role text rather than editing it, so the role text stays shared.

Other agent CLIs can use the body text as a system prompt or prepend it to the brief.
