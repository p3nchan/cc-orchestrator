#!/usr/bin/env python3
"""Verify run evidence, contained fresh artifacts, and required acceptance from the recorded brief directory."""

import argparse
import json
import os
from pathlib import Path
import signal
import subprocess


def main():
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--artifact", action="append", required=True)
    parser.add_argument("--accept", required=True)
    parser.add_argument("--accept-timeout", type=float, default=300)
    args = parser.parse_args()
    run = args.run_dir
    results = []

    def check(name, passed, reason):
        results.append(passed)
        print(f"{'PASS' if passed else 'FAIL'} {name}: {reason}", flush=True)

    try:
        code = int((run / "exit.txt").read_text(encoding="utf-8").strip())
        check("exit", code == 0, f"worker exit code {code}")
    except (OSError, ValueError) as exc:
        check("exit", False, str(exc))

    completed = False
    failures = []
    try:
        with (run / "events.jsonl").open(encoding="utf-8") as stream:
            for number, line in enumerate(stream, 1):
                event = json.loads(line)
                if not isinstance(event, dict):
                    raise ValueError(f"line {number}: event must be an object")
                kind = event.get("type")
                completed |= kind == "turn.completed"
                if kind == "turn.failed":
                    failures.append(kind)
                if kind == "error":
                    print(f"WARN events: {event.get('message', 'error event without message')}", flush=True)
        check("jsonl", True, "every line parsed as a JSON event")
    except (OSError, ValueError) as exc:
        check("jsonl", False, str(exc))
    check("completion", completed, "turn.completed observed" if completed else "missing turn.completed event")
    check("events", not failures, ", ".join(failures) if failures else "no turn.failed events")

    try:
        path = run / "last-message.md"
        if not path.exists():
            raise ValueError("missing last-message.md")
        if not path.is_file():
            raise ValueError("last-message.md is not a file")
        if path.stat().st_size == 0:
            raise ValueError("empty last-message.md")
        check("last-message", True, "non-empty final message exists")
    except (OSError, ValueError) as exc:
        check("last-message", False, str(exc))

    task_dir = None
    try:
        directory = (run / "task-dir.txt").read_text(encoding="utf-8").strip()
        if not directory:
            raise ValueError("empty task-dir.txt")
        candidate = Path(directory)
        if not candidate.is_absolute() or not candidate.is_dir():
            raise ValueError("task-dir.txt must name an existing absolute task directory")
        task_dir = candidate.resolve()
        check("task-dir", True, "recorded task directory exists")
    except (OSError, ValueError) as exc:
        check("task-dir", False, str(exc))

    for artifact in args.artifact:
        try:
            if task_dir is None:
                raise ValueError("task directory unavailable")
            path = (task_dir / artifact).resolve()
            if Path(artifact).is_absolute() or task_dir not in path.parents:
                raise ValueError("outside the task directory")
            if not path.exists():
                raise ValueError("missing file")
            if not path.is_file():
                raise ValueError("not a file")
            if path.stat().st_size == 0:
                raise ValueError("empty file")
            if path.stat().st_mtime_ns <= (run / "start").stat().st_mtime_ns:
                raise ValueError("stale file: modification time is not newer than start")
            check(f"artifact {artifact}", True, "non-empty file is newer than start")
        except (OSError, ValueError) as exc:
            check(f"artifact {artifact}", False, str(exc))

    if all(results):
        try:
            recorded_cwd = run / "brief-dir.txt"
            if not recorded_cwd.exists():
                raise ValueError("missing brief-dir.txt")
            directory = recorded_cwd.read_text(encoding="utf-8").strip()
            if not directory:
                raise ValueError("empty brief-dir.txt")
            accept_cwd = Path(directory)
            if not accept_cwd.is_absolute() or not accept_cwd.is_dir():
                raise ValueError("brief-dir.txt must name an existing absolute directory")
            env = dict(os.environ, TASK_DIR=str(task_dir))
            with (run / "accept.log").open("w", encoding="utf-8") as log:
                # This executes worker-written code with the caller's rights, outside the sandbox.
                # A process that starts its own session escapes this cleanup.
                with subprocess.Popen(args.accept, shell=True, cwd=accept_cwd,
                                      env=env, stdin=subprocess.DEVNULL, stdout=log,
                                      stderr=subprocess.STDOUT, start_new_session=True) as child:
                    try:
                        child.wait(timeout=args.accept_timeout)
                    except BaseException:
                        os.killpg(child.pid, signal.SIGKILL)
                        child.wait()
                        raise
            check("acceptance", child.returncode == 0, f"command exit code {child.returncode}")
        except subprocess.TimeoutExpired:
            check("acceptance", False, f"timeout after {args.accept_timeout:g} seconds")
        except (OSError, ValueError) as exc:
            check("acceptance", False, str(exc))
    else:
        check("acceptance", False, "skipped because run or artifact checks failed")
    accepted = all(results)
    if not accepted:
        print(f"Logs: {run / 'stderr.log'} and {run / 'accept.log'}", flush=True)
    print("ACCEPT" if accepted else "REJECT")
    return 0 if accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
