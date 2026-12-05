---
name: cc-orchestrator
description: Hand a coding task from Claude Code to Codex CLI as a headless worker, then decide whether to accept the result. Use when the user wants Codex to implement, refactor or test something while Claude plans and reviews, or asks how to run `codex exec` safely from Claude Code.
---

# Orchestrate a Codex worker

You stay the orchestrator: write the brief, launch one `codex exec` worker, check the evidence, get a review, then decide. The reasons behind each step are in `${CLAUDE_SKILL_DIR}/guides/orchestrating-codex.md`. Read it before the first run in a session.

1. **Set up once.** Copy `${CLAUDE_SKILL_DIR}/examples/cc-orchestrate-cod/` to a folder of the user's outside the project, for example `~/codex-runs/`, so run evidence doesn't land in this skill's folder. Run `./run.sh --preflight` there. It needs `codex` on `PATH`, Bash, and Python 3.7 or newer. After this skill is updated, copy `run.sh` and `verify.py` again.
2. **Pick the task directory:** the smallest folder that holds the task. Confirm it with the user before the first launch. In a git repo, start from a clean commit or a separate worktree, so the worker's changes don't mix with the user's.
3. **Write the brief** to a file outside every folder the worker can write (step 4): the task in plain words, then `Artifact: <path>` lines (relative to the task directory) and one `Accept: <command>` line. Keep the acceptance check next to the brief: `Accept:` runs from the brief's folder, with the task directory in `TASK_DIR`. One deliverable per brief. Keep secrets out: the brief becomes the worker's prompt, and Codex keeps it in its session files.
4. **Launch** `./run.sh <task-dir> <brief-file>` as a background shell command and act on its completion notification. The worker can read outside the task directory. It writes only there, to the temp folders (`/tmp`, `$TMPDIR`) and to any writable folders the user's Codex config adds, so keep the brief, the check and `runs/` outside all of those. Shell network and Codex's hosted web tool stay off. Ask the user before turning either on (`WORKER_NETWORK=1`, or `web_search` in `run.sh`), because the worker could then send out anything it can read. To stop a run, follow the guide's abort step (section 7), then check for leftover processes.
5. **Verify.** `run.sh` prints one line per check, then `ACCEPT` or `REJECT`. On `REJECT`, read `runs/<attempt-id>/stderr.log`, `accept.log` and `last-message.md`. On either verdict, check what else changed in the task directory: `git status --short --ignored --untracked-files=all` in a git repo, `find <task-dir>` outside one. Files you didn't ask for are a finding. Neither listing catches every change; the guide's section 5 says what they miss.
6. **Review.** Give the artifact itself, not the worker's summary, to a reviewer from another model family. For Codex output, a fresh Claude subagent qualifies. A bug needs a concrete counterexample.
7. **Decide.** Retry once for a transient failure. If the same task fails twice, change the brief or the plan. Start every follow-up as a fresh attempt that reads the previous result from a file instead of resuming.

Acceptance runs the worker's code with the user's rights, outside the sandbox. For output you don't trust, run it in a container.

Never switch the sandbox off to get past an error, reuse a run directory, let the worker commit or push, or treat the worker's final message as proof.
