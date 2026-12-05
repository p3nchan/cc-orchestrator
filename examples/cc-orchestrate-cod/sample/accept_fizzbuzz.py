"""Orchestrator-owned acceptance check; run with python3 -I."""

import json
import os
import subprocess
import sys

# The worker's code runs in a child, so it can't set this process's exit code.
CHILD = """import json, sys
# Compile the source itself: a cached .pyc could hold different code.
namespace = {"__name__": "fizzbuzz"}
with open(sys.argv[1], "rb") as source:
    exec(compile(source.read(), sys.argv[1], "exec"), namespace)
print(json.dumps([namespace["fizzbuzz"](n) for n in (15, 0, -1)]))"""
EXPECTED = [["1", "2", "Fizz", "4", "Buzz", "Fizz", "7", "8", "Fizz",
             "Buzz", "11", "Fizz", "13", "14", "FizzBuzz"], [], []]


def main():
    path = os.path.join(os.environ["TASK_DIR"], "fizzbuzz.py")
    child = subprocess.run([sys.executable, "-I", "-c", CHILD, path],
                           capture_output=True, text=True)
    lines = child.stdout.splitlines()
    try:
        actual = json.loads(lines[-1]) if child.returncode == 0 and lines else None
    except ValueError:
        actual = None
    if actual != EXPECTED:
        print(f"FAIL fizzbuzz: exit {child.returncode}, got {actual!r}\n{child.stderr[-2000:]}")
        return 1
    print("PASS fizzbuzz: n=15, n=0 and n=-1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
