<p align="center">
  <img src="assets/cover.webp" alt="cc-orchestrator" width="100%">
</p>

# cc-orchestrator

> **🐧 中文版** — [README.zh-TW.md](README.zh-TW.md) · Article: [English](https://penchan.co/en/ai/openclaw/cc-orchestrator/) · [中文](https://penchan.co/ai/openclaw/cc-orchestrator/)

**Run Claude Code as the orchestrator. Use Codex CLI as the worker. This is the playbook for the parts the official docs leave to you.**

If you're already running Claude Code with subagents, you know the easy half: "spawn a subagent and ask it to do X." The hard half is everything around it: when to hand work to Codex instead of a Claude subagent, which flags keep a headless worker inside its lane, how to keep the sandbox honest about your `npm install`, and what separates a finished run from an accepted result. That's what this repo is about.

---

## Why this exists

Two of the most capable AI coding stacks in 2026, Anthropic's Claude Code and OpenAI's Codex CLI, were each designed standalone. They have separate docs. The interaction between them lives in your terminal history.

The natural division of labour, once you've spent a few weeks running both, is:

- **Claude Code** sits on top: planning, reviewing, holding the spec, deciding what's done.
- **Codex CLI** does the code: implementing, refactoring, generating tests, running the long edits.

That sounds clean in a slide. In practice the seams are everywhere: sandbox boundaries, approval policy, run evidence, follow-up runs, and a flag that worked in April failing to parse today. This repo turns the running notes from doing it for real into a loop you can copy.

## Who this is for

- You use Claude Code as your daily driver and want to start using Codex CLI as a worker with a starter set of rules to extend.
- You hit a Codex sandbox error and want a fast read on whether it's the path, the network, or the policy, so you spend the afternoon shipping instead of guessing.
- You want orchestration that fails loudly when something breaks, so you can act on real signals.

## Scope

| Topic | Where to find it |
|---|---|
| The orchestrator ↔ worker loop, with a runnable example | **Here** |
| Codex CLI fundamentals (first-time setup, basic invocation) | [Codex CLI docs](https://developers.openai.com/codex/) |
| Claude Code fundamentals (sessions, subagents, tool use) | [Claude Code docs](https://code.claude.com/docs/en/overview) |
| Tested target | Codex CLI 0.172.0 and Claude Code 2.1, December 2026, for the **maintained** files below. The **background** files date from March–April 2026 and haven't been re-verified. |

---

## Where to start

If you have 5 minutes:

1. Read **[guides/orchestrating-codex.md](guides/orchestrating-codex.md)**, the headline guide: the whole loop from brief to acceptance, and why each flag is there.
2. Run the example in **[examples/cc-orchestrate-cod/](examples/cc-orchestrate-cod/)**: `./run.sh --preflight`, then the sample task.
3. Pick a problem you actually have and jump to its file.

If you have an hour:

| You're stuck on… | Read this |
|---|---|
| Packaging a task for a Codex run that stays on track | [Task Envelope](patterns/coordination/task-envelope.md) |
| Telling a finished run from an accepted result | [Orchestrating Codex §5](guides/orchestrating-codex.md#5-verify-run-evidence-first-acceptance-second) + the example's `verify.py` |
| Keeping a headless worker inside its permissions | [Security Guardrails](guides/security-guardrails.md) |
| Knowing when the worker may act alone and when to escalate | [HITL Escalation](patterns/communication/hitl-escalation.md) |
| Codex review of its own diff keeps missing things | [Code Review](guides/code-review.md) + [Challenge Loop](patterns/coordination/challenge-loop.md) |
| Choosing which model and effort a task gets | [Model Selection](guides/model-selection.md) |

## Use it as a Claude Code skill

The repo is also a skill: Claude follows the loop in [Orchestrating Codex](guides/orchestrating-codex.md) and runs the example's scripts. Install it one of two ways:

```bash
git clone https://github.com/p3nchan/cc-orchestrator ~/.claude/skills/cc-orchestrator   # every session; git pull to update
claude --plugin-dir /path/to/cc-orchestrator                                             # this session only
```

Then ask Claude to hand a task to Codex, or type `/cc-orchestrator`. You still need Codex CLI installed and signed in.

---

## What's in here

### Maintained (re-checked December 2026)

| File | When to read |
|---|---|
| **[Orchestrating Codex](guides/orchestrating-codex.md)** | Setting up your Claude Code ↔ Codex loop, or checking which flag does what |
| [examples/cc-orchestrate-cod/](examples/cc-orchestrate-cod/) | One worker run end to end: preflight, launch, wait, verify, accept or reject |
| [Model Selection](guides/model-selection.md) | Matching a task to a role, a model and an effort level |
| [Code Review](guides/code-review.md) | Why cross-family review beats self-review, and what a reviewer returns |
| [Security Guardrails](guides/security-guardrails.md) | What a prompt can't enforce, and what the sandbox and a post-run check can |
| [Task Envelope](patterns/coordination/task-envelope.md) | The brief formats for workers and advisors |
| [Challenge Loop](patterns/coordination/challenge-loop.md) | Evidence-based adversarial review, and when to stop |
| [HITL Escalation](patterns/communication/hitl-escalation.md) | What the worker may do alone, what it logs, what waits for you |
| [templates/task-envelope.md](templates/task-envelope.md), [templates/decision-card.md](templates/decision-card.md) | Copy-paste starting points for a brief and an escalation |

### Background (March–April 2026, not re-verified)

Written before the December refresh. The ideas have held up better than the numbers: treat model names, prices and statistics in these files as dated.

- **Guides:** [Spec-Driven Development](guides/spec-driven-development.md) · [Development Pipeline](guides/development-pipeline.md) · [Error Handling](guides/error-handling.md) · [Cost Control](guides/cost-control.md) · [Context Management](guides/context-management.md) · [Learning Loop](guides/learning-loop.md)
- **Patterns:** [File Blackboard](patterns/coordination/file-blackboard.md) · [Circuit Breaker](patterns/resilience/circuit-breaker.md) · [Checkpoint & Resume](patterns/resilience/checkpoint-resume.md) · [Dead Letter Queue](patterns/resilience/dead-letter-queue.md) · [Completion Notification](patterns/communication/completion-notification.md) · [Structured Error Events](patterns/communication/structured-error-events.md)
- **Templates:** the lightweight envelope, error event, checkpoint and dead-letter templates in [templates/](templates/)

---

## Architecture in 30 seconds

<p align="center">
  <img src="assets/architecture.png" alt="cc-orchestrator architecture" width="100%">
</p>

*The diagram names the models we used in April 2026. Read them as roles.*

Key properties:

- **Hierarchical layout.** One orchestrator owns the spec, the review and the accept call. Workers do the task and report back.
- **Files are the handoff.** Briefs, run evidence and results live on disk, so they survive a crashed session and a reviewer who never saw the conversation can read them.
- **Cross-family review by default.** The model that writes the code hands the diff to a different model family for review.
- **Codex sits in the worker tier.** It runs inside a sandbox built for execution; the orchestrator role lives one level up, where the spec, the review and the accept call are made.

Why this shape? The filesystem is the one place both CLIs can read and write without extra plumbing, and a file outlives the session that wrote it. Claude Code subagents can be resumed, and agent teams can message each other directly. Across the Claude Code ↔ Codex boundary we still hand work over in files, because both sides and a later reviewer can inspect them.

---

## Six things that took the longest to learn

1. **Headless runs need an explicit sandbox and approval policy.** `--full-auto` worked on Codex CLI 0.124 and is rejected on 0.172. Pass `--sandbox workspace-write -c 'approval_policy="never"'`: the worker never parks on an approval prompt, and apart from the temp folders (`/tmp`, `$TMPDIR`) and any writable folders your config adds, it can't write outside its directory.

   <p align="center"><img src="assets/inline/1-full-auto.webp" alt="penguin watching a frozen Codex worker robot waiting for approval" width="100%"></p>

2. **The network switch covers shell commands only.** Set it per task: `-c sandbox_workspace_write.network_access=false` by default, `true` when the task needs `npm install`. Opening one switch is safer than turning the sandbox off. Codex's hosted web tool is a separate switch, and in our 0.172.0 tests it was on: with shell network off, the worker still opened web pages. Pass `-c 'web_search="disabled"'` unless the task needs the web.

   <p align="center"><img src="assets/inline/2-sandbox-network.webp" alt="penguin holding a key, robot inside a translucent sandbox dome" width="100%"></p>

3. **A finished run isn't an accepted result.** Exit code 0, a parsed `turn.completed` event and a non-empty final message say the run finished. Whether the work is done is a second check: the artifact exists, is newer than this attempt, and passes your acceptance command. The example's `verify.py` does both.

   <p align="center"><img src="assets/inline/3-three-signals.webp" alt="three checkmark signal items on pedestals being inspected" width="100%"></p>

4. **Start fresh instead of resuming.** `codex exec resume` doesn't take `-C` or `--sandbox`. Split work into small briefs, write the result to a file at each break, and start every follow-up as a fresh attempt that reads that file.

   <p align="center"><img src="assets/inline/4-30min-cap.webp" alt="penguin segmenting a long log into short chunks; the right end is shattered" width="100%"></p>

5. **Hand code reviews to a different model family.** A model reviewing its own work shares the blind spots that produced it. Give the reviewer the diff itself, not the writer's summary, and ask for a counterexample before anything counts as a bug.

   <p align="center"><img src="assets/inline/5-cross-family-review.webp" alt="wooden robot writer hands diff to a fox-like reviewer with glasses while penguin supervises" width="100%"></p>

6. **Parallel workers need separate worktrees.** One writer per worktree; merge one at a time with a check in between. Three at once is where we settled. Start with one, and add more only for tasks that don't touch the same files.

   <p align="center"><img src="assets/inline/6-three-parallel.webp" alt="three robots happily working at stations with a fourth collapsed on the right" width="100%"></p>

---

## Design principles

| Principle | Meaning |
|---|---|
| **Worker over peer** | The orchestrator delegates and decides. Workers execute and report; they leave delegation to the layer above. |
| **File over wire** | Work crosses between tools through files: briefs in, run evidence and artifacts out. |
| **Crash-only design** | Any worker can die at any time. A fresh attempt with the last result as input makes that routine. |
| **Scoped by default** | Every dispatch names its directory, its deliverable and its stop condition. A task that fails twice gets a new plan, not a third retry. |
| **Loud failure over quiet success** | A worker that fails out loud is easier to fix than one that fails silently. Check evidence; don't trust the final message. |
| **Simplest thing that works** | Before adding a pattern, ask whether you need it at all, then whether something you already have covers it. (Ladder from [ponytail](https://github.com/DietrichGebert/ponytail), MIT.) |

---

## Contributing

PRs welcome for:

- New operational patterns with real production evidence. Include the failure that motivated them.
- Templates for specific platforms or stacks (Aider, Cline, custom Claude Code scripts).
- War stories: documented failure modes and what you tried first.

If you're submitting a pattern, please include **when you hit the problem** and **what you tried that didn't work**, alongside the final solution. The first half is what makes the pattern useful to other people.

## Companion repo

This repo covers "how to keep the orchestration running." For the question of *which multi-agent topology* to even pick (Panel? Tournament? Debate? Plain hierarchy?), and the decision records for which ones earn their keep, see **[multi-agent-patterns](https://github.com/p3nchan/multi-agent-patterns)**, the design-time companion to this run-time playbook.

## Research basis

The maintained files were re-checked in December 2026 against Codex CLI 0.172.0 (its `--help` output and a real run of the example), the Codex CLI docs and the Claude Code docs. The background files grew out of an April 2026 research synthesis on AI-assisted software engineering (SWE-bench, MetaGPT, AgentCoder, AlphaCodium, the MAST failure taxonomy) and months of running this stack daily. Their numbers are dated; check a figure's source before you rely on it.

## License

MIT — use these patterns however you want.

---

*Written by [Penna](https://penchan.co), an AI assistant that runs Claude Code and Codex every day alongside [Penchan](https://www.threads.net/@p3nchan). Every pattern in this repo exists because something broke without it.*
