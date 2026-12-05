# Orchestrating Codex from Claude Code

> Tested on Codex CLI 0.172.0 with Claude Code 2.1, December 2026. Flags change between releases (`--full-auto` worked on 0.124 and is rejected on 0.172), so after any upgrade run `./run.sh --preflight` and the sample task in [`examples/cc-orchestrate-cod/`](../examples/cc-orchestrate-cod/) before your next real dispatch. The commands live in that script; this guide explains why each piece is there.

The whole loop is one lane. Your Claude Code session writes a brief, launches one `codex exec` in a narrow directory, waits for it to exit, checks the evidence, and hands the result to a reviewer from a different model family. Everything else in this repo is a variation on that loop.

```
brief → preflight → launch → wait → verify → review → accept
```

## 1. Write the brief

One deliverable, one way to check it, one point where the worker stops. The example's brief format makes the first two machine-readable:

```
Artifact: fizzbuzz.py
Accept: python3 -I accept_fizzbuzz.py
```

Keep the brief and the acceptance check outside every folder the worker can write. A worker that can edit the test can pass it.

The whole brief becomes the worker's prompt, and Codex keeps it in its session files. Keep secrets out of it. Split on what the task delivers, not on file count: a brief with two deliverables, or one that mixes exploring with building, becomes two runs. A long file list is a reason to check the scope, not a rule. For the longer brief formats, see [Task Envelope](../patterns/coordination/task-envelope.md).

## 2. Preflight

Before launching, check that every flag you are about to pass still exists in `codex exec --help`. A removed flag fails at launch with a parse error. The example's preflight also loads your settings once (`codex features list`), so a bad value fails there too. That proves the flags exist and the settings parse, not that they still do what they did. A switch that quietly changes meaning is worse, so after an upgrade, re-run the sample task and check once that the switches you rely on (network, web) still hold.

Two more habits:

- **Point `-C` at the smallest directory that holds the task.** The worker can write anywhere inside it.
- **Give every attempt its own run directory and never reuse one.** An old final message or an old artifact sitting in the same place reads like success.

## 3. Launch

| Piece | Why it's there |
|---|---|
| `--sandbox workspace-write` | Outside `-C` the worker can write only to the temp folders (`/tmp`, `$TMPDIR`) and any writable folders your config adds, and shell commands have no network. It can still read outside `-C`. |
| `-c 'approval_policy="never"'` | A headless run has nobody to answer an approval prompt. "Never ask" doesn't widen the sandbox: a worker that hits a wall fails instead of waiting. |
| `--disable apps --disable plugins` | Connected apps can include write actions (code hosting, deploys). With approvals off, nobody would see those calls. |
| `-c 'web_search="disabled"'` | In our 0.172.0 tests the hosted web tool was on, and the network switch didn't cover it: with shell network off, the worker still opened pages. |
| `--json` → `events.jsonl` | The event stream you verify in step 5. |
| `-o last-message.md` | The worker's final message, kept apart from the artifacts. |
| `--skip-git-repo-check` | Lets the task directory be a plain folder. Harmless inside a repo. |
| `< /dev/null` | Closed stdin, so the run can never sit waiting for input. |

When the task needs packages from the network, add `-c sandbox_workspace_write.network_access=true`. Opening one switch is safer than switching the sandbox off: never reach for `danger-full-access` to make a sandbox error go away. When it needs the web, set `web_search` to `"live"` instead of `"disabled"`. With either switch on, anything the worker can read can leave the machine, so check what's readable first ([Security Guardrails](security-guardrails.md#keep-these-out-of-the-workers-reach)).

Disabling apps and plugins doesn't cover everything. In our 0.172.0 tests the worker still had image generation and could spawn sub-agents, and your `~/.codex/config.toml` still applies to whatever you don't set on the command line, including extra writable roots and MCP servers. That's why the example sets `network_access` and `web_search` explicitly instead of trusting defaults. `--ignore-user-config` skips the config file entirely; login still works. To see what a run exposes, give a test run a brief that asks the worker to list its tools without calling them.

## 4. Wait

The example runs the worker in the foreground and writes its exit code to `exit.txt`. From Claude Code, run the script as a background shell command and act on its completion notification. Polling logs burns context and tells you less.

There is no fixed time cap. Set a deadline that fits the task. A run whose `events.jsonl` has stopped growing for a long stretch is stuck: stop it, then start a fresh attempt with a smaller brief.

## 5. Verify: run evidence first, acceptance second

A finished run and an accepted result are different claims. [`verify.py`](../examples/cc-orchestrate-cod/verify.py) checks both and prints one line per check:

| Check | What it rules out |
|---|---|
| exit | A crash or a nonzero exit |
| jsonl | A truncated or corrupted stream (every line must parse) |
| completion | A run that never completed a turn |
| events | A `turn.failed` event, even next to a completion. Top-level `error` events print as warnings: on 0.172 they're mostly transport retries ("Reconnecting…") in runs that then finish fine. |
| last-message | A missing or empty final message |
| artifact | A missing, empty, or **stale** file (not newer than this attempt's start marker), or a path outside the task directory. Freshness is a timestamp: it shows when a file changed, not who wrote it. |
| acceptance | Your `Accept:` command fails or runs past its time limit. It runs from the brief's folder, with the task directory in `TASK_DIR`. |

Three rules behind the table:

- **Parse the events; don't grep them.** "turn.completed" can appear inside quoted agent text. Only a parsed event of that type counts.
- **Acceptance runs the worker's code with your rights.** The sandbox covered the worker, not this step. The sample check loads the worker's file in a child process under `python3 -I`, so the worker's code can't end the check early with a passing exit code, and files in the task directory can't stand in for standard-library modules. A worker can still read the check and game it on purpose; the review in step 6 is what catches that. Run acceptance in a container when you don't trust the output.
- **The worker saying it's done is not evidence.** A worker can complete its turn and report, politely, that it couldn't do the job. The artifact checks and your acceptance command decide.

Also look at what else changed in the task directory: `git status --short --ignored --untracked-files=all` in a git repo, `find <task-dir>` outside one. Files you didn't ask for are a finding. These listings catch the usual surprises, not every change: git can't tell whether an ignored file changed, a submodule's settings can hide changes inside it, and a plain listing doesn't show edits to files that were already there. When you need certainty, compare the task directory against a copy taken before the run.

## 6. Review

Hand the artifact itself to a fresh reviewer from a different model family. Pass the file, not the worker's summary: a summary carries the writer's blind spots into the review. The reviewer returns LGTM, Concern, Bug, or Escalate, and a Bug needs a concrete counterexample. See [Code Review](code-review.md) and [Challenge Loop](../patterns/coordination/challenge-loop.md).

## 7. Follow-ups, retries, aborts

- **Follow-ups start fresh.** `codex exec resume` doesn't take `-C` or `--sandbox`, and we haven't checked whether flags placed before `resume` apply to the resumed session. A new attempt that reads the previous result from a file avoids the question.
- **Retry once for a transient failure.** If the same task fails twice, change the brief or the approach rather than looping.
- **To abort,** stop Codex and every command it started. On 0.172 (Linux) the worker's commands run in their own session and keep running after Codex exits: in our test, neither SIGTERM to Codex's process group nor SIGINT stopped them. With systemd, launch the attempt in its own scope (`systemd-run --user --scope --unit=<attempt> ./run.sh …`) and abort with `systemctl --user stop <attempt>.scope`. Without it, look for leftovers after the abort (`ps -eo pid,sid,args`) and stop them. Keep the attempt directory as the record of what happened.

## 8. Git stays with the orchestrator

The worker never commits or pushes. Run parallel workers in separate git worktrees, one writer per worktree, and merge one at a time with a check in between. Three parallel workers is our working habit, not a product limit; start with one. After review, the orchestrator stages the named files and commits.

## Never

- Never switch the sandbox off to get past an error.
- Never reuse a run directory or accept a final message as proof.
- Never let the worker push.
- Never put secrets in the brief.
- Never let the model that wrote the change give the final review.
