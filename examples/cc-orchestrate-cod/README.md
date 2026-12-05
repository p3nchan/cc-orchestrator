# Example: one Codex worker run, end to end

One orchestrator step, one `codex exec` worker, and a verifier that decides whether to accept the result. No framework: a Bash launcher, a Python checker, and a sample task. [Orchestrating Codex](../../guides/orchestrating-codex.md) explains why each piece is there.

Tested on Linux with Codex CLI 0.172.0 and Python 3.14, December 2026. It needs Bash and Python 3.7 or newer, standard library only; macOS hasn't been run yet.

## What's where

| Path | Who owns it |
|---|---|
| `sample/` | You, the orchestrator: the brief and the acceptance check. The worker can read this folder, and can't write to it as long as it sits outside the folders listed under [Your own task](#your-own-task). |
| `task/` | The worker: an empty folder it writes into. Outside it, the sandbox lets the worker write only to the temp folders (`/tmp`, `$TMPDIR`) and any writable folders your Codex config adds. |
| `runs/` | The launcher: one folder per attempt, holding the run evidence. Ignored by git. |

## Run it

```bash
cd examples/cc-orchestrate-cod
./run.sh --preflight                 # checks the flags exist and your settings parse
./run.sh ./task ./sample/brief.md    # runs the sample task and verifies it
```

The sample asks the worker for `fizzbuzz.py`. A passing run ends like this:

```
PASS exit: worker exit code 0
PASS jsonl: every line parsed as a JSON event
PASS completion: turn.completed observed
PASS events: no turn.failed events
PASS last-message: non-empty final message exists
PASS task-dir: recorded task directory exists
PASS artifact fizzbuzz.py: non-empty file is newer than start
PASS acceptance: command exit code 0
ACCEPT
```

To see a rejection without another model run, verify the same run against a file the worker didn't write:

```bash
python3 verify.py runs/<attempt-id> --artifact missing.py --accept "python3 -I accept_fizzbuzz.py"
# FAIL artifact missing.py: missing file
# FAIL acceptance: skipped because run or artifact checks failed
# Logs: runs/<attempt-id>/stderr.log and runs/<attempt-id>/accept.log
# REJECT
```

Before you run the sample again, empty `task/` (keep `task/.gitkeep`). The worker sees whatever the last attempt left there, and if it decides the old `fizzbuzz.py` is already fine, the file is older than the new attempt and the run is rejected as stale.

## Your own task

Write a brief with the task in plain words, then the lines the launcher reads:

```
Artifact: path/to/output.py
Accept: python3 -I check_output.py
```

- `Artifact:` paths are relative to the task directory and must stay inside it. Add one line per file.
- `Accept:` is one command. It runs after the worker exits, from the folder that holds the brief, with the task directory in the `TASK_DIR` environment variable, stdin closed, and a 300-second limit. On a timeout, Ctrl-C or SIGTERM, the verifier stops the command's whole process group; a process that starts its own session escapes that. Its output goes to `runs/<attempt-id>/accept.log`.
- The whole brief becomes the worker's prompt, and Codex keeps it in its session files. Keep secrets out of it.

Keep the brief, the acceptance check and `runs/` outside every folder the worker can write: the task directory, the temp folders (`/tmp`, `$TMPDIR`), and any writable folders your Codex config adds. A worker that can edit its test or its evidence can pass. The launcher refuses a brief whose folder is inside the task directory (it doesn't follow a brief file that is a symlink), a task directory that holds this example's `runs/`, and a `runs/` that resolves inside the task directory. It doesn't check the temp folders or your config's writable folders; that part is on you.

The acceptance command runs the worker's code with your rights, outside the sandbox. [`sample/accept_fizzbuzz.py`](sample/accept_fizzbuzz.py) shows the safer shape: it loads the worker's file by path in a child process under `python3 -I` and compares the output itself, so the worker's code can't exit early with a pass, and files in the task directory can't stand in for standard-library modules. A worker can still read the check and game it on purpose; that's what the cross-family review is for. When you don't trust the output, run acceptance in a container.

```bash
./run.sh <task-dir> <brief-file> [attempt-id]
WORKER_NETWORK=1 ./run.sh <task-dir> <brief-file>    # lets the worker's shell commands reach the network
```

The launcher also turns off Codex's hosted web tool, which in our 0.172.0 tests was on and wasn't covered by the network switch. If the task needs the web, change `web_search` in `run.sh` to `"live"`. With either on, anything the worker can read can leave the machine: see [Security Guardrails](../../guides/security-guardrails.md#keep-these-out-of-the-workers-reach).

Each attempt gets its own `runs/<attempt-id>/`, and the launcher refuses to reuse one. An attempt ID you pass must start with a letter or digit and use only letters, digits, dots, underscores and hyphens. Inside:

| File | What it holds |
|---|---|
| `events.jsonl` | The event stream |
| `last-message.md` | The worker's final message |
| `stderr.log` | The CLI's error output |
| `exit.txt` | The worker's exit code |
| `start` | The marker that makes older artifacts fail as stale |
| `task-dir.txt`, `brief-dir.txt` | Where the worker ran, and where acceptance runs |
| `accept.log` | The acceptance command's output |

These files can hold the brief, the commands the worker ran and their output. Read them before you share a run folder. Codex also keeps its own copy of each session in its home folder unless you add `--ephemeral` to the launch.

## What it doesn't do

No worker timeout, retry, resume, scheduler or cleanup. Those belong to your orchestrator, and the [guide](../../guides/orchestrating-codex.md) covers them. The verifier checks evidence; it doesn't review the code, and its freshness check compares timestamps, not authorship. Send the artifact to a reviewer from another model family before you accept it for real work.

Run the unit tests with `python3 -m unittest -v test_verify.py`. They use a fake `codex` and never call a model.
