# Model Selection Guide

> Pick by the job and its risk first, by measured capability second, by price third. Model lineups change every few months; the method is the part of this guide that lasts.

---

## Roles, not tiers

| Role | Does | Needs most |
|---|---|---|
| **Orchestrator** | Holds the spec, splits the work, writes briefs, rules on reviews, accepts results | Judgment and a clean context. It doesn't do the bulk edits itself. |
| **Builder** | Implements, refactors, writes tests, runs the long edits | Strong coding at the effort the task needs |
| **Reviewer** | Reads the artifact against the spec and tries to break it | A different model family from the builder, and a fresh context |
| **Advisor** (optional) | Challenges a plan or spec before anything gets built | The strongest reasoning you have. It can be the reviewer's tool, run as a separate session. |

With one Claude Code seat and one Codex seat, that's enough: Claude Code orchestrates, Codex builds, and the reviewer is whichever family didn't write the change. A fresh Claude subagent reviews Codex's code; a fresh Codex run reviews code a Claude subagent wrote.

## Don't send code to the cheapest model by default

"Expensive model thinks, cheap model executes" breaks on code, because a subtle bug costs more than the tokens you saved. Route by what the change can break:

| The change… | Builder | Review |
|---|---|---|
| Has a known cause and a complete spec | Your normal builder at default effort | One fresh cross-family reviewer |
| Has an unknown cause, or is UI work | Your strongest model, higher effort | One reviewer, who reruns the repro |
| Touches money, keys, auth, security controls, or deletes or migrates data in bulk | Your strongest model, higher effort | Two reviewers who don't see each other's notes |
| Is mechanical and a script can check it (renames, format conversion) | The smallest model that passes the check | The script |

## Measure, don't recall

What you remember about a model is probably out of date. Before routing a kind of task to a model:

1. Check current evaluations for that kind of task, and their date.
2. Run a small probe: two or three real tasks from your own work, scored by your own acceptance checks.
3. Note cost and result per task. Re-run the probe after a model or CLI upgrade.

## Effort

Both CLIs expose a reasoning-effort setting. Builds start at the default. Raise effort for reviews, for debugging an unknown cause, and for plans you'll live with for a long time. Lowering effort is a fine trade for mechanical work and a bad one for review.

## Anti-patterns

- **One model for everything.** An orchestrator that also does the bulk edits fills its context and loses the thread.
- **The cheapest model as orchestrator.** Every bad split or vague brief multiplies downstream.
- **The same model as builder and final reviewer.** It shares the blind spots that produced the bug. See [Code Review](code-review.md).
- **Routing from memory.** Last quarter's ranking is not this quarter's.

---

*See also: [Code Review](code-review.md), [Orchestrating Codex](orchestrating-codex.md), [Task Envelope](../patterns/coordination/task-envelope.md)*
