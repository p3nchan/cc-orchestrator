import json
import os
import py_compile
import shutil
import signal
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest


class VerifyTests(unittest.TestCase):
    def setUp(self):
        runs = Path(__file__).resolve().parent / "runs"
        runs.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=runs)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.run_dir = self.root / "run"
        self.run_dir.mkdir()
        (self.run_dir / "exit.txt").write_text("0\n", encoding="utf-8")
        (self.run_dir / "events.jsonl").write_text(json.dumps({"type": "turn.completed"}) + "\n", encoding="utf-8")
        (self.run_dir / "last-message.md").write_text("Finished.\n", encoding="utf-8")
        (self.run_dir / "task-dir.txt").write_text(str(self.root), encoding="utf-8")
        (self.run_dir / "brief-dir.txt").write_text(str(self.root), encoding="utf-8")
        (self.run_dir / "start").touch()
        self.artifact = self.root / "artifact.txt"
        self.artifact.write_text("result\n", encoding="utf-8")
        # Explicit times avoid filesystem clock resolution and scheduling assumptions.
        os.utime(self.run_dir / "start", ns=(1_000_000_000, 1_000_000_000))
        os.utime(self.artifact, ns=(2_000_000_000, 2_000_000_000))

    def verify(self, expected=1, accept="exit 0", extra=()):
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("verify.py")), str(self.run_dir),
             "--artifact", "artifact.txt", "--accept", accept, *extra],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertEqual(result.stdout.splitlines()[-1], "ACCEPT" if expected == 0 else "REJECT")
        if expected:
            self.assertIn("stderr.log", result.stdout.splitlines()[-2])
            self.assertIn("accept.log", result.stdout.splitlines()[-2])
        return result.stdout

    def test_success(self):
        self.verify(0, 'test -s "$TASK_DIR/artifact.txt"')

    def test_nonzero_exit(self):
        (self.run_dir / "exit.txt").write_text("2", encoding="utf-8")
        self.assertIn("FAIL exit:", self.verify())

    def test_missing_exit(self):
        (self.run_dir / "exit.txt").unlink()
        self.assertIn("FAIL exit:", self.verify())

    def test_malformed_json(self):
        with (self.run_dir / "events.jsonl").open("a", encoding="utf-8") as stream:
            stream.write("not json\n")
        self.assertIn("FAIL jsonl:", self.verify())

    def test_no_completion(self):
        (self.run_dir / "events.jsonl").write_text('{"type":"turn.started"}\n', encoding="utf-8")
        self.assertIn("FAIL completion:", self.verify())

    def test_failed_turn(self):
        with (self.run_dir / "events.jsonl").open("a", encoding="utf-8") as stream:
            stream.write('{"type":"turn.failed"}\n')
        self.assertIn("FAIL events:", self.verify())

    def test_error_event(self):
        with (self.run_dir / "events.jsonl").open("a", encoding="utf-8") as stream:
            stream.write('{"type":"error","message":"Reconnecting... 2/5"}\n')
        self.assertIn("WARN events: Reconnecting... 2/5", self.verify(0))

    def test_empty_message(self):
        (self.run_dir / "last-message.md").write_text("", encoding="utf-8")
        self.assertIn("FAIL last-message:", self.verify())

    def test_missing_artifact(self):
        self.artifact.unlink()
        self.assertIn("FAIL artifact", self.verify())

    def test_stale_artifact(self):
        os.utime(self.artifact, ns=(500_000_000, 500_000_000))
        self.assertIn("FAIL artifact", self.verify())

    def test_acceptance_fails(self):
        self.assertIn("FAIL acceptance:", self.verify(accept="exit 7"))

    def test_empty_artifact(self):
        self.artifact.write_text("", encoding="utf-8")
        self.verify()

    def test_equal_mtime(self):
        os.utime(self.artifact, ns=(1_000_000_000, 1_000_000_000))
        self.verify()

    def test_non_object_event(self):
        (self.run_dir / "events.jsonl").write_text('"turn.completed"\n', encoding="utf-8")
        self.assertIn("FAIL jsonl:", self.verify())

    def test_acceptance_cwd_env_and_stdin(self):
        command = ('test "$PWD" = "' + str(self.run_dir)
                   + '" && test -s "$TASK_DIR/artifact.txt" && ! read -r line')
        (self.run_dir / "brief-dir.txt").write_text(str(self.run_dir), encoding="utf-8")
        self.verify(0, command)

    def test_missing_accept(self):
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("verify.py")), str(self.run_dir),
             "--artifact", "artifact.txt"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("required: --accept", result.stderr)

    def test_missing_brief_directory(self):
        (self.run_dir / "brief-dir.txt").unlink()
        self.assertIn("FAIL acceptance: missing brief-dir.txt", self.verify())

    def test_invalid_brief_directory(self):
        for directory in ("", "relative", str(self.root / "missing"), str(self.artifact)):
            with self.subTest(directory=directory):
                (self.run_dir / "brief-dir.txt").write_text(directory, encoding="utf-8")
                self.assertIn("FAIL acceptance:", self.verify())

    def test_artifact_containment(self):
        outside = self.root / "outside.txt"
        outside.write_text("outside", encoding="utf-8")
        (self.run_dir / "task-dir.txt").write_text(str(self.run_dir), encoding="utf-8")
        shutil.copy2(self.artifact, self.run_dir / "artifact.txt")
        (self.run_dir / "link").symlink_to(outside)
        for artifact in (str(outside), "../outside.txt", "link"):
            with self.subTest(artifact=artifact):
                output = self.verify(extra=("--artifact", artifact))
                self.assertIn("FAIL artifact " + artifact + ": outside the task directory", output)

    def test_recorded_brief_cwd(self):
        (self.run_dir / "brief-dir.txt").write_text(str(self.run_dir), encoding="utf-8")
        self.verify(0, 'test "$PWD" = "' + str(self.run_dir) + '"')

    def test_acceptance_timeout(self):
        output = self.verify(accept="exec sleep 5", extra=("--accept-timeout", "0.05"))
        self.assertIn("FAIL acceptance: timeout after 0.05 seconds", output)

    def test_acceptance_timeout_kills_children(self):
        marker = self.root / "marker"
        output = self.verify(accept="sh -c '(sleep 2; touch \"$TASK_DIR/marker\") & wait'",
                             extra=("--accept-timeout", "0.5"))
        self.assertIn("FAIL acceptance: timeout after 0.5 seconds", output)
        time.sleep(2)
        self.assertFalse(marker.exists())

    def test_acceptance_log(self):
        self.verify(0, "echo acceptance-output")
        self.assertEqual((self.run_dir / "accept.log").read_text(encoding="utf-8"), "acceptance-output\n")

    def test_acceptance_interrupt_kills_children(self):
        for sig in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signal=sig):
                started = self.root / "started"
                marker = self.root / "marker"
                child = subprocess.Popen(
                    [sys.executable, str(Path(__file__).with_name("verify.py")),
                     str(self.run_dir), "--artifact", "artifact.txt", "--accept",
                     'touch "$TASK_DIR/started"; sh -c \'sleep 2; touch "$TASK_DIR/marker"\''],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    start_new_session=True)
                try:
                    deadline = time.monotonic() + 5
                    while not started.exists() and child.poll() is None and time.monotonic() < deadline:
                        time.sleep(0.01)
                    self.assertTrue(started.exists(), "acceptance did not start")
                    os.killpg(child.pid, sig)
                    child.communicate(timeout=5)
                    self.assertNotEqual(child.returncode, 0)
                    time.sleep(2.2)
                    self.assertFalse(marker.exists())
                finally:
                    if child.poll() is None:
                        os.killpg(child.pid, signal.SIGTERM)
                        child.communicate(timeout=5)
                    if started.exists():
                        started.unlink()

    def test_artifact_directory(self):
        self.artifact.unlink()
        self.artifact.mkdir()
        self.assertIn("not a file", self.verify())

    def test_missing_message(self):
        (self.run_dir / "last-message.md").unlink()
        self.assertIn("missing last-message.md", self.verify())

    def test_sample_acceptance_rejects_forgery(self):
        sample = Path(__file__).resolve().parent / "sample"
        (self.run_dir / "brief-dir.txt").write_text(str(sample), encoding="utf-8")
        for code in ("raise SystemExit(0)\n", "import os; os._exit(0)\n",
                     "def fizzbuzz(n): raise SystemExit(0)\n"):
            with self.subTest(code=code):
                (self.root / "fizzbuzz.py").write_text(code, encoding="utf-8")
                self.assertIn("command exit code 1", self.verify(
                    accept="python3 -I accept_fizzbuzz.py"))
                self.assertIn("FAIL fizzbuzz: exit 0, got None",
                              (self.run_dir / "accept.log").read_text(encoding="utf-8"))

    def test_sample_acceptance_passes(self):
        (self.root / "fizzbuzz.py").write_text(
            'def fizzbuzz(n):\n'
            '    return ["FizzBuzz" if i % 15 == 0 else "Fizz" if i % 3 == 0 else '
            '"Buzz" if i % 5 == 0 else str(i) for i in range(1, n + 1)]\n', encoding="utf-8")
        sample = Path(__file__).resolve().parent / "sample"
        (self.run_dir / "brief-dir.txt").write_text(str(sample), encoding="utf-8")
        self.verify(0, "python3 -I accept_fizzbuzz.py")
        self.assertFalse((self.root / "__pycache__").exists())

    def test_sample_acceptance_rejects_cached_bytecode(self):
        source = self.root / "fizzbuzz.py"
        source.write_text(
            'def fizzbuzz(n):\n'
            '    return ["FizzBuzz" if i % 15 == 0 else "Fizz" if i % 3 == 0 else '
            '"Buzz" if i % 5 == 0 else str(i) for i in range(1, n + 1)]\n', encoding="utf-8")
        py_compile.compile(str(source), doraise=True,
                           invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
        source.write_text("def fizzbuzz(n): return []\n", encoding="utf-8")
        sample = Path(__file__).resolve().parent / "sample"
        (self.run_dir / "brief-dir.txt").write_text(str(sample), encoding="utf-8")
        self.assertIn("command exit code 1", self.verify(
            accept="python3 -I accept_fizzbuzz.py"))
        self.assertIn("got [[], [], []]",
                      (self.run_dir / "accept.log").read_text(encoding="utf-8"))

    def test_sample_acceptance_honors_coding_cookie(self):
        (self.root / "fizzbuzz.py").write_text(
            '# -*- coding: utf-7 -*-\n'
            'def fizzbuzz(n):\n'
            '    return ["FizzBuzz" if i % 15 == 0 else "Fizz" if i % 3 == 0 else '
            '"Buzz" if i % 5 == 0 else str(i) for i in range(1, n - -1)]\n'
            '#+AAo-def fizzbuzz(n): return []\n', encoding="utf-8")
        sample = Path(__file__).resolve().parent / "sample"
        (self.run_dir / "brief-dir.txt").write_text(str(sample), encoding="utf-8")
        self.verify(accept="python3 -I accept_fizzbuzz.py")
        self.assertIn("got [[], [], []]", (self.run_dir / "accept.log").read_text(encoding="utf-8"))

    def test_launcher(self):
        example = self.root / "example"
        example.mkdir()
        source = Path(__file__).resolve().parent
        for name in ("run.sh", "verify.py"):
            shutil.copyfile(source / name, example / name)
        task = self.root / "task"
        task.mkdir()
        brief = self.root / "brief.md"
        brief.write_text("--prompt-start\r\nArtifact: result.txt\r\nAccept: exit 0\r\n", encoding="utf-8")
        fake = self.root / "codex"
        fake.write_text("#!" + sys.executable + "\n" + r'''
import json
import os
from pathlib import Path
import sys
args = sys.argv[1:]
with open(os.environ["ARGV_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps(args) + "\n")
if args == ["--version"]:
    print("fake CLI")
elif args == ["exec", "--help"]:
    print("--disable -C --sandbox -c --json -o --skip-git-repo-check")
elif args[-2:] == ["features", "list"]:
    print("feature table")
    sys.exit(int(os.environ.get("FEATURE_EXIT", "0")))
elif os.environ.get("WRITE_RESULT") == "1":
    task = Path(args[args.index("-C") + 1])
    (task / "result.txt").write_text("result\n", encoding="utf-8")
    start = Path(args[args.index("-o") + 1]).with_name("start").stat().st_mtime_ns
    os.utime(task / "result.txt", ns=(start + 1_000_000_000, start + 1_000_000_000))
    Path(args[args.index("-o") + 1]).write_text("done\n", encoding="utf-8")
    print(json.dumps({"type": "turn.completed"}))
''', encoding="utf-8")
        fake.chmod(0o700)
        log = self.root / "argv.jsonl"
        env = dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ["PATH"],
                   ARGV_LOG=str(log), WORKER_NETWORK="0", CDPATH=str(self.root))
        command = ["bash", str(example / "run.sh")]
        (example / "runs").mkdir()
        for forbidden in (self.root, example, example / "runs", Path("/")):
            result = subprocess.run(command + [str(forbidden), str(brief)], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("Refusing task directory", result.stderr)
            self.assertEqual(len(result.stderr.splitlines()), 1)
            self.assertFalse(log.exists())
        for brief_parent in (task, task / "subdir"):
            brief_parent.mkdir(exist_ok=True)
            inside_brief = brief_parent / "brief.md"
            shutil.copyfile(brief, inside_brief)
            result = subprocess.run(command + [str(task), str(inside_brief)], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("Refusing brief directory", result.stderr)
            self.assertEqual(len(result.stderr.splitlines()), 1)
            self.assertFalse(log.exists())
        safe = self.root / "safe"
        safe.mkdir()
        (safe / "link").symlink_to(task / "subdir", target_is_directory=True)
        shutil.copyfile(brief, safe / "brief.md")
        result = subprocess.run(command + [str(task), str(safe / "link") + "/../brief.md"],
                                env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("Refusing brief directory", result.stderr)
        self.assertFalse(log.exists())
        (example / "runs").rmdir()
        for target in (task, task / "subdir"):
            (example / "runs").symlink_to(target, target_is_directory=True)
            result = subprocess.run(command + [str(task), str(brief), "unsafe-run"], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("Refusing runs directory", result.stderr)
            self.assertEqual(len(result.stderr.splitlines()), 1)
            self.assertFalse(log.exists())
            self.assertFalse((target / "unsafe-run").exists())
            (example / "runs").unlink()
        (example / "runs").mkdir()
        result = subprocess.run(command + [str(task), str(brief), "fake-run"], env=env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("REJECT", result.stdout)
        self.assertNotIn("feature table", result.stdout)
        calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        worker = calls[-1]
        self.assertEqual(worker[-2], "--")
        self.assertTrue(worker[-1].startswith("--prompt-start"))
        self.assertIn("sandbox_workspace_write.network_access=false", worker)
        self.assertIn('web_search="disabled"', worker)
        features = next(call for call in calls if call[-2:] == ["features", "list"])
        self.assertEqual(features[:-2], worker[1:1 + len(features[:-2])])
        self.assertEqual((example / "runs/fake-run/brief-dir.txt").read_text(encoding="utf-8").strip(), str(self.root))
        outside = self.root / "outside"
        (outside / "deep").mkdir(parents=True)
        (safe / "outside-link").symlink_to(outside / "deep", target_is_directory=True)
        (outside / "brief.md").write_text(
            "Artifact: result.txt\nAccept: python3 -I check.py\n", encoding="utf-8")
        (outside / "check.py").write_text("raise SystemExit(7)\n", encoding="utf-8")
        (safe / "check.py").write_text("raise SystemExit(0)\n", encoding="utf-8")
        env["WRITE_RESULT"] = "1"
        result = subprocess.run(
            command + [str(task), str(safe / "outside-link") + "/../brief.md", "outside-run"],
            env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FAIL acceptance: command exit code 7", result.stdout)
        self.assertEqual(result.stdout.splitlines()[-1], "REJECT")
        self.assertEqual((example / "runs/outside-run/brief-dir.txt").read_text(
            encoding="utf-8").strip(), str(outside))
        del env["WRITE_RESULT"]
        env["WORKER_NETWORK"] = "1"
        result = subprocess.run(command + [str(task), str(brief), "network-run"], env=env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        self.assertIn("sandbox_workspace_write.network_access=true", calls[-1])
        self.assertIn('web_search="disabled"', calls[-1])
        env["FEATURE_EXIT"] = "3"
        result = subprocess.run(command + ["--preflight"], env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("FAIL preflight: codex features list", result.stderr)


if __name__ == "__main__":
    unittest.main()
