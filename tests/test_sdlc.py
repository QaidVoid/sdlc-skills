"""End-to-end tests for sdlc/bin/sdlc in throwaway jj and git repositories."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
from datetime import datetime, timezone
from pathlib import Path

import yaml

CLI = Path(__file__).resolve().parents[1] / "sdlc" / "bin" / "sdlc"
TEMPLATE = CLI.parents[1] / "templates" / "config.toml"

TASK = """---
schema: sdlc-task/2
id: E01-T01
epic: E01
story: E01-S01
status: queued
risk: low
test_first: true
depends_on: []
commit: ""
---

# E01-T01 Add feature

## Goal

Add the feature function.

## Covers

- AC-01

## Interface

`feature_x()` returns 1.

## Files in scope

- src/

## Tests in scope

- tests/

## Steps

1. Add the function.

## Commit subject

feat(core): add feature function
"""


class Project:
    """A temporary repository with an initialized .sdlc/ directory."""

    def __init__(self, vcs: str):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "proj"
        self.root.mkdir()
        self.vcs = vcs
        home = Path(self.tmp.name)
        jj_config = home / "jj.toml"
        jj_config.write_text('[user]\nname = "Test"\nemail = "test@example.com"\n')
        self.env = dict(os.environ, JJ_CONFIG=str(jj_config), GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Test",
                        GIT_AUTHOR_EMAIL="test@example.com", GIT_COMMITTER_NAME="Test",
                        GIT_COMMITTER_EMAIL="test@example.com")
        self.write("src/lib.py", "def base():\n    return 0\n")
        self.write("README.md", "project\n")
        if vcs == "jj":
            self.sh("jj", "git", "init")
            self.sh("jj", "commit", "-m", "chore: initial")
        else:
            self.sh("git", "init", "-q")
            self.sh("git", "add", "-A")
            self.sh("git", "commit", "-qm", "chore: initial")
        self.sdlc("init")
        config = TEMPLATE.read_text()
        for old, new in (('build = []', 'build = "true"'),
                         ('test = []', "test = \"sh -c 'test ! -f .sdlc/FAIL && test ! -f FAIL'\""),
                         ('verify = []', 'verify = "true"'),
                         ('test_focused = ""', 'test_focused = "grep -q {filter} src/lib.py"'),
                         ('add_prefixes = [', 'add_prefixes = ["true add", '),
                         # The suite was written against these wider panels.
                         ('low = ["correctness", "tests"]',
                          'low = ["correctness", "tests", "standards", "design"]'),
                         ('parallel_tasks = 3', 'parallel_tasks = 1'),
                         ('close_critics = ["integration", "correctness", "adversary"]',
                          'close_critics = ["integration", "correctness", "design", "perf", '
                          '"adversary"]')):
            assert old in config, old
            config = config.replace(old, new)
        (self.root / ".sdlc/config.toml").write_text(config)
        self.write(".sdlc/BRIEF.md", "---\nschema: sdlc-brief/2\n---\n\n# Need\n\nA feature.\n")
        self.write(".sdlc/orientation/INDEX.md", "# Orientation\n")

    def close(self) -> None:
        self.tmp.cleanup()

    def write(self, name: str, text: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def sh(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        proc = subprocess.run(args, cwd=self.root, env=self.env, capture_output=True, text=True)
        if check and proc.returncode != 0:
            raise AssertionError(f"{args} failed:\n{proc.stdout}\n{proc.stderr}")
        return proc

    def sdlc(self, *args: str, code: int | None = 0) -> str:
        proc = subprocess.run(["python3", str(CLI), *args], cwd=self.root, env=self.env,
                              capture_output=True, text=True)
        if code is not None and proc.returncode != code:
            raise AssertionError(f"sdlc {' '.join(args)} exited {proc.returncode}, "
                                 f"expected {code}:\n{proc.stdout}\n{proc.stderr}")
        return proc.stdout + proc.stderr

    def field(self, output: str, key: str) -> str:
        for line in output.splitlines():
            if line.startswith(f"{key}: "):
                return line.split(": ", 1)[1]
        raise AssertionError(f"{key} not in output:\n{output}")

    def config_sha(self) -> str:
        return self.sdlc("config-sha").strip()

    def spec(self, task: str = TASK) -> None:
        self.write(".sdlc/specs/INDEX.md", "---\nschema: sdlc-spec/2\nmode: build\n---\n# Spec\n")
        self.write(".sdlc/specs/E01-core/EPIC.md",
                   "---\nschema: sdlc-epic/2\nid: E01\nstatus: draft\nbase_rev: ''\n---\n# E01\n")
        self.write(".sdlc/specs/E01-core/STORY-01-feature.md",
                   "---\nschema: sdlc-story/2\nid: E01-S01\nepic: E01\n---\n# Story\n\n"
                   "## Acceptance criteria\n\n- AC-01: feature_x returns 1.\n")
        self.write(".sdlc/specs/E01-core/TASK-01-feature.md", task)

    def report(self, round_dir: Path, role: str, kind: str, status: str,
               name: str | None = None, **fields) -> Path:
        data = {"schema": "sdlc-report/2", "run": round_dir.parent.name,
                "round": int(round_dir.name.split("-")[1]), "kind": kind, "role": role,
                "status": status, "config_sha": self.config_sha(), "notes": "done"}
        manifest = round_dir / "snapshot.json"
        if not manifest.is_file():
            manifest = round_dir / "baseline.sha256"
        if manifest.is_file():
            data["baseline"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
        if kind == "builder":
            data["approach"] = "Return `1` from `feature_x`. It fits the existing module."
        data.update(fields)
        for finding in data.get("findings") or []:
            if finding.get("severity") in ("critical", "major") and "proof" not in finding:
                finding.setdefault("scenario", "Calling it with the cited input returns the wrong value.")
        if kind == "verifier":
            path = round_dir / "verify" / f"{name or role[2:]}.check.md"
        else:
            path = round_dir / f"{name or role}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n\n# Notes\n")
        return path

    def clean_critic(self, round_dir: Path, role: str, **fields) -> Path:
        subject = (round_dir / "subject.txt").read_text().splitlines()
        return self.report(round_dir, role, "critic", "CLEAN", findings=[],
                           coverage={"paths": subject, "dimensions": ["all"]}, **fields)

    def start_task(self) -> Path:
        self.spec()
        self.sdlc("set", "E01", "status=clean")
        self.sdlc("gates")
        base = self.sdlc("base").strip()
        self.sdlc("set", "E01", f"base_rev={base}")
        out = self.sdlc("new-run", "T", "--task", "E01-T01")
        return self.root / self.field(out, "round")

    def build_round_one(self, buggy: bool = True) -> Path:
        rnd = self.start_task()
        self.sdlc("set", "E01-T01", "status=tests")
        self.write("tests/feature.txt", "feature_x returns 1\n")
        self.report(rnd, "test-author", "test-author", "COMPLETE",
                    tests=["tests/feature.txt"], filter="feature_x", covers=["AC-01"])
        self.sdlc("run", str(rnd / "red"), "test_focused", "--filter", "feature_x", code=1)
        self.sdlc("freeze", str(rnd / "tests.sha256"), "tests/feature.txt")
        body = "    return items[len(items)]\n" if buggy else "    return 1\n"
        self.write("src/lib.py", "def base():\n    return 0\n\n\ndef feature_x(items=(1,)):\n" + body)
        self.report(rnd, "builder", "builder", "COMPLETE", changed=["src/lib.py"])
        return rnd

    def gate(self, rnd: Path) -> None:
        for key in ("build", "test", "verify"):
            self.sdlc("run", str(rnd / "checks"), key)
        self.sdlc("run", str(rnd / "checks"), "test_focused", "--filter", "feature_x",
                  "--repeat", "2")

    def orient(self, *args: str) -> Path:
        """Run one orientation round to COMPLETE, with one confirmed claim per scout."""
        rnd = self.root / self.field(self.sdlc("new-run", "O", *args), "round")
        self.sdlc("snapshot", str(rnd))
        claim = {"id": "F001", "severity": "info", "claim": "entry point",
                 "ref": "src/lib.py:1", "quote": "def base():"}
        for role in (rnd / "roles.txt").read_text().split():
            self.report(rnd, role, "scout", "COMPLETE", findings=[claim],
                        coverage={"paths": ["."], "dimensions": ["layout"]})
            self.report(rnd, f"v-{role}", "verifier", "COMPLETE",
                        verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "seen"}])
        if self.field(self.sdlc("reconcile", str(rnd)), "verdict") != "COMPLETE":
            raise AssertionError(f"the orientation round {rnd} did not reconcile to COMPLETE")
        return rnd


class JjFlow(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_state_is_untracked_and_phases_advance(self) -> None:
        p = self.p
        listed = p.sh("jj", "file", "list").stdout
        self.assertNotIn(".sdlc", listed)
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "spec")
        p.spec()
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "spec-review")
        p.sdlc("set", "E01", "status=clean")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "gates")
        p.sdlc("gates")
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "task")
        self.assertEqual(p.field(out, "target"), "E01-T01")

    def test_full_task_rework_then_commit(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        out = p.sdlc("snapshot", str(rnd))
        self.assertEqual(p.field(out, "roles"), "correctness tests standards design")
        p.sdlc("packet", str(rnd), "correctness")
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS",
                 findings=[{"id": "F001", "severity": "major", "claim": "index out of range",
                            "ref": "src/lib.py:6", "quote": "return items[len(items)]",
                            "impact": "always raises", "fix": "return 1"}],
                 coverage={"paths": ["src/", "tests/"], "dimensions": ["edge cases"]})
        p.clean_critic(rnd, "tests", checks=[f".sdlc/runs/{rnd.parent.name}/round-01/checks/test-1.receipt.json"])
        p.clean_critic(rnd, "standards")
        p.clean_critic(rnd, "design")
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "len is past the end"}])
        p.sdlc("check-report", str(rnd / "correctness.md"), str(rnd / "verify/correctness.check.md"))
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        self.assertEqual(p.field(out, "open"), "correctness#F001")

        out = p.sdlc("new-round", str(rnd.parent))
        rnd2 = p.root / p.field(out, "round")
        p.write("src/lib.py", "def base():\n    return 0\n\n\ndef feature_x(items=(1,)):\n    return 1\n")
        p.report(rnd2, "builder", "builder", "COMPLETE", changed=["src/lib.py"],
                 responses=[{"key": "correctness#F001", "action": "fixed", "note": "returns 1"}])
        p.sdlc("snapshot", str(rnd2))
        p.gate(rnd2)
        bad = p.clean_critic(rnd2, "correctness")
        self.assertIn("previous must mark", p.sdlc("check-report", str(bad), code=1))
        p.clean_critic(rnd2, "correctness", previous=[{"id": "F001", "status": "fixed"}])
        p.clean_critic(rnd2, "tests")
        p.clean_critic(rnd2, "standards")
        p.clean_critic(rnd2, "design")
        p.report(rnd2, "v-correctness", "verifier", "COMPLETE", verdicts=[],
                 fixes=[{"id": "F001", "verdict": "FIXED", "reason": "returns 1"}])
        out = p.sdlc("reconcile", str(rnd2))
        self.assertEqual(p.field(out, "verdict"), "COMPLETE")

        p.sdlc("set", "E01-T01", "status=clean")
        task = p.root / ".sdlc/specs/E01-core/TASK-01-feature.md"
        original = task.read_text()
        task.write_text(original.replace("feat(core): add feature function",
                                         "feat(core): add feature for E01-T01"))
        self.assertIn("subject mentions", p.sdlc("check-commit", "E01-T01", code=1))
        task.write_text(original)
        out = p.sdlc("check-commit", "E01-T01")
        command = p.field(out, "commit")
        p.sh("sh", "-c", command)
        out = p.sdlc("record-commit", "E01-T01")
        self.assertTrue(p.field(out, "committed"))
        verification = (p.root / ".sdlc/specs/E01-core/TASK-01-feature.VERIFICATION.md").read_text()
        reports = verification.split("## Reports\n")[1]
        self.assertIn("round-01/correctness.md", reports)
        self.assertNotIn("packet.md", reports)
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "close")

    def test_change_after_review_blocks_commit(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        for role in ("correctness", "tests", "standards", "design"):
            p.clean_critic(rnd, role)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        p.write("src/lib.py", "def base():\n    return 0\n\n\ndef feature_x(items=(1,)):\n    return 2\n")
        out = p.sdlc("check-commit", "E01-T01", code=1)
        self.assertIn("changed after the final review", out)
        p.write("src/other.py", "x = 1\n")
        out = p.sdlc("check-commit", "E01-T01", code=1)
        self.assertIn("differs from the reviewed snapshot", out)

    def test_validator_rejects_weak_evidence(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.write(".sdlc/FAIL", "")
        p.sdlc("run", str(rnd / "checks"), "test", code=1)
        (p.root / ".sdlc/FAIL").unlink()
        receipt = f".sdlc/runs/{rnd.parent.name}/round-01/checks/test-1.receipt.json"
        path = p.clean_critic(rnd, "tests", checks=[receipt])
        self.assertIn("is CLEAN but", p.sdlc("check-report", str(path), code=1))
        path = p.report(rnd, "correctness", "critic", "FINDINGS",
                        findings=[{"id": "F001", "severity": "major", "claim": "c",
                                   "ref": "src/lib.py:6", "quote": "(", "impact": "i", "fix": "f"}],
                        coverage={"paths": ["src/"], "dimensions": ["d"]})
        out = p.sdlc("check-report", str(path), code=1)
        self.assertIn("quote does not match", out)
        self.assertIn("coverage.paths misses subject files: tests/feature.txt", out)
        path = p.report(rnd, "correctness", "critic", "FINDINGS",
                        findings=[{"id": "F001", "severity": "major", "claim": "c",
                                   "ref": "src/lib.py:2", "quote": "return items[len(items)]",
                                   "impact": "i", "fix": "f"}],
                        coverage={"paths": ["."], "dimensions": ["d"]})
        self.assertIn("The quote is at line 6", p.sdlc("check-report", str(path), code=1))
        log = p.root / receipt.replace(".receipt.json", ".log")
        log.write_text("all good\n")
        path = p.clean_critic(rnd, "standards", checks=[receipt])
        self.assertIn("log is missing or was edited", p.sdlc("check-report", str(path), code=1))

    def test_unsure_goes_to_arbiter_and_gate_failure_reworks(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS",
                 findings=[{"id": "F001", "severity": "critical", "claim": "c",
                            "ref": "src/lib.py:6", "quote": "return items[len(items)]",
                            "impact": "i", "fix": "f"},
                           {"id": "F002", "severity": "nit", "claim": "name",
                            "ref": "src/lib.py:5", "quote": "def feature_x(items=(1,)):",
                            "impact": "i", "fix": "f"}],
                 coverage={"paths": ["."], "dimensions": ["d"]})
        p.clean_critic(rnd, "tests")
        p.clean_critic(rnd, "standards")
        p.clean_critic(rnd, "design")
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "UNSURE", "reason": "depends on callers"}])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "ARBITRATE")
        p.report(rnd, "arbiter", "arbiter", "COMPLETE",
                 rulings=[{"key": "correctness#F001", "ruling": "UPHELD",
                           "reason": "default argument hits it", "fix": "return 1"}])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        data = yaml.safe_load((rnd / "RECONCILED.md").read_text().split("---\n")[1])
        self.assertEqual(data["upheld"], ["correctness#F001"])
        self.assertEqual([f["key"] for f in data["followups"]], ["correctness#F002"])

        out = p.sdlc("new-round", str(rnd.parent))
        rnd2 = p.root / p.field(out, "round")
        p.write(".sdlc/FAIL", "")
        p.report(rnd2, "builder", "builder", "COMPLETE",
                 responses=[{"key": "correctness#F001", "action": "fixed", "note": "n"}])
        p.write("src/lib.py", "def base():\n    return 0\n\n\ndef feature_x(items=(1,)):\n    return 1\n")
        p.sdlc("snapshot", str(rnd2))
        p.sdlc("run", str(rnd2 / "checks"), "test", code=1)
        out = p.sdlc("reconcile", str(rnd2))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        self.assertIn("gate#test-1", p.field(out, "open"))

    def test_missing_verifier_reruns_and_blocked_report_needs_user(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS",
                 findings=[{"id": "F001", "severity": "major", "claim": "c",
                            "ref": "src/lib.py:6", "quote": "return items[len(items)]",
                            "impact": "i", "fix": "f"}],
                 coverage={"paths": ["."], "dimensions": ["d"]})
        p.clean_critic(rnd, "tests")
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "RERUN")
        self.assertEqual(p.field(out, "missing"), "standards, design, v-correctness")
        p.report(rnd, "standards", "critic", "BLOCKED", findings=[],
                 coverage={"paths": ["."], "dimensions": ["d"]}, notes="needs the style guide")
        p.clean_critic(rnd, "design")
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "r"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "NEEDS_USER")

    def test_test_dispute_is_arbitrated(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.report(rnd, "builder", "builder", "COMPLETE", changed=["src/lib.py"],
                 test_disputes=[{"path": "tests/feature.txt", "reason": "contradicts AC-01"}])
        p.sdlc("snapshot", str(rnd))
        p.write(".sdlc/FAIL", "")
        p.sdlc("run", str(rnd / "checks"), "test", code=1)
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "ARBITRATE")
        p.report(rnd, "arbiter", "arbiter", "COMPLETE",
                 rulings=[{"key": "test#tests/feature.txt", "ruling": "UPHELD",
                           "reason": "the test asserts the wrong value", "fix": "assert 1"}])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        self.assertIn("test#tests/feature.txt", p.field(out, "open"))

    def test_rounds_max_blocks(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace("rounds_max = 3", "rounds_max = 1"))
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        p.write(".sdlc/FAIL", "")
        p.sdlc("run", str(rnd / "checks"), "test", code=1)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "BLOCKED")
        self.assertIn("follows REWORK only", p.sdlc("new-round", str(rnd.parent), code=2))

    def test_dependency_receipt_widens_scope(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.write("Cargo.toml", "[package]\nname = 'x'\n")
        p.write("Cargo.lock", "# lock\n")
        p.sdlc("snapshot", str(rnd))
        self.assertIn("supply", (rnd / "roles.txt").read_text())
        p.gate(rnd)
        for role in ("correctness", "tests", "standards", "design", "supply"):
            p.clean_critic(rnd, role)
        p.sdlc("reconcile", str(rnd))
        out = p.sdlc("check-commit", "E01-T01", code=1)
        self.assertIn("changed without an `sdlc run --dep` command that recorded it", out)
        p.sdlc("run", str(rnd / "deps"), "--dep", "true add nom")
        p.sdlc("check-commit", "E01-T01")
        out = p.sdlc("run", str(rnd / "deps"), "--dep", "true add nom; rm -rf /", code=2)
        self.assertIn("no shell operators", out)

    def test_research_run_completes_with_findings(self) -> None:
        p = self.p
        out = p.sdlc("new-run", "O")
        rnd = p.root / p.field(out, "round")
        p.sdlc("snapshot", str(rnd))
        claim = {"id": "F001", "severity": "info", "claim": "entry point",
                 "ref": "src/lib.py:1", "quote": "def base():"}
        for role in ("cartographer", "pipewright", "toolsmith", "warden"):
            p.report(rnd, role, "scout", "COMPLETE", findings=[claim],
                     coverage={"paths": ["src/"], "dimensions": ["layout"]})
            p.report(rnd, f"v-{role}", "verifier", "COMPLETE",
                     verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "seen"}])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "COMPLETE")
        self.assertEqual(p.field(out, "results"), "4 findings")

    def test_spec_lint_finds_cycles_and_bad_subjects(self) -> None:
        p = self.p
        p.spec(TASK.replace("depends_on: []", "depends_on: [E01-T02]"))
        p.write(".sdlc/specs/E01-core/TASK-02-more.md",
                TASK.replace("E01-T01", "E01-T02").replace("depends_on: []", "depends_on: [E01-T01]")
                .replace("feat(core): add feature function", "Added stuff."))
        out = p.sdlc("status")
        self.assertIn("dependency cycle", out)
        self.assertIn("subject must be", out)
        self.assertEqual(p.field(out, "phase"), "spec")


class Regressions(unittest.TestCase):
    """Each test pins a defect found in independent review."""

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_receipts_do_not_hide_the_previous_round(self) -> None:
        p = self.p
        rnd = p.build_round_one()
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS",
                 findings=[{"id": "F001", "severity": "major", "claim": "index out of range",
                            "ref": "src/lib.py:6", "quote": "return items[len(items)]",
                            "impact": "always raises", "fix": "return 1"}],
                 coverage={"paths": ["src/", "tests/"], "dimensions": ["edge cases"]})
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "len is past the end"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "REWORK")
        rnd2 = p.root / p.field(p.sdlc("new-round", str(rnd.parent)), "round")
        p.sdlc("snapshot", str(rnd2))
        p.gate(rnd2)
        receipt = (rnd2 / "checks/build-1.receipt.json").relative_to(p.root).as_posix()
        honest = p.clean_critic(rnd2, "correctness", checks=[receipt],
                                previous=[{"id": "F001", "status": "fixed"}])
        p.sdlc("check-report", str(honest))
        silent = p.clean_critic(rnd2, "correctness", checks=[receipt])
        self.assertIn("previous must mark", p.sdlc("check-report", str(silent), code=1))

    def complete_round(self, rnd: Path) -> None:
        p = self.p
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        for role in ("correctness", "tests", "standards", "design"):
            p.clean_critic(rnd, role)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")

    def test_park_frees_the_working_copy(self) -> None:
        p = self.p
        p.build_round_one(buggy=False)
        out = p.sdlc("park", "E01-T01")
        self.assertIn("restore: jj edit", out)
        p.sdlc("base")
        task = yaml.safe_load((p.root / ".sdlc/specs/E01-core/TASK-01-feature.md").read_text()
                              .split("---\n")[1])
        self.assertEqual(task["status"], "blocked")

    def test_missing_gate_receipts_block_completion_and_commit(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        self.complete_round(rnd)
        shutil.rmtree(rnd / "checks")
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "RERUN")
        self.assertIn("gate:build", p.field(out, "missing"))
        self.assertIn("not COMPLETE", p.sdlc("check-commit", "E01-T01", code=1))

    def test_reopen_after_failed_commit_gate(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        self.complete_round(rnd)
        p.write("src/lib.py", "def base():\n    return 0\n\n\ndef feature_x(items=(1,)):\n    return 1 \n")
        p.sdlc("check-commit", "E01-T01", code=1)
        p.sdlc("new-round", str(rnd.parent), code=2)
        out = p.sdlc("new-round", "--reopen", str(rnd.parent))
        self.complete_round(p.root / p.field(out, "round"))
        p.sdlc("check-commit", "E01-T01")

    def test_record_commit_rejects_unreviewed_content(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        self.complete_round(rnd)
        p.write("src/lib.py", "def base():\n    return 0\n\n\ndef feature_x(items=(1,)):\n    return 9\n")
        p.sh("jj", "commit", "-m", "feat(core): add feature function")
        out = p.sdlc("record-commit", "E01-T01", code=1)
        self.assertIn("differs from the reviewed snapshot", out)

    def test_jj_commit_command_handles_special_paths(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.write("src/[id]/page (copy).py", "x = 1\n")
        self.complete_round(rnd)
        p.sdlc("set", "E01-T01", "status=clean")
        out = p.sdlc("check-commit", "E01-T01")
        p.sh("sh", "-c", p.field(out, "commit"))
        p.sdlc("record-commit", "E01-T01")

    def test_deletion_after_review_blocks_commit(self) -> None:
        p = self.p
        p.write("src/other.py", "y = 2\n")
        p.sh("jj", "commit", "-m", "chore: add other")
        rnd = p.build_round_one(buggy=False)
        self.complete_round(rnd)
        (p.root / "src/other.py").unlink()
        self.assertIn("differs from the reviewed snapshot", p.sdlc("check-commit", "E01-T01", code=1))

    def finding_round(self, rnd: Path, verdict: str = "CONFIRMED", extra: list | None = None) -> None:
        p = self.p
        p.report(rnd, "correctness", "critic", "FINDINGS",
                 findings=[{"id": "F001", "severity": "major", "claim": "c",
                            "ref": "src/lib.py:6", "quote": "return items[len(items)]",
                            "impact": "i", "fix": "f"}] + (extra or []),
                 coverage={"paths": ["."], "dimensions": ["d"]})
        p.clean_critic(rnd, "tests")
        p.clean_critic(rnd, "standards")
        p.clean_critic(rnd, "design")
        verdicts = [{"id": "F001", "verdict": verdict, "reason": "r"}]
        verdicts += [{"id": f["id"], "verdict": "CONFIRMED", "reason": "r"} for f in extra or []
                     if f["severity"] in ("critical", "major")]
        p.report(rnd, "v-correctness", "verifier", "COMPLETE", verdicts=verdicts)

    def test_gate_failure_carries_open_findings_and_followups_survive(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        minor = {"id": "F002", "severity": "minor", "claim": "minor issue", "ref": "src/lib.py:1",
                 "quote": "def base():", "impact": "i", "fix": "f"}
        self.finding_round(rnd, extra=[minor])
        p.sdlc("reconcile", str(rnd))
        self.assertIn("correctness#F002", (p.root / ".sdlc/FOLLOWUPS.md").read_text())
        rnd2 = p.root / p.field(p.sdlc("new-round", str(rnd.parent)), "round")
        p.report(rnd2, "builder", "builder", "COMPLETE",
                 responses=[{"key": "correctness#F001", "action": "fixed", "note": "n"}])
        p.sdlc("snapshot", str(rnd2))
        p.write(".sdlc/FAIL", "")
        p.sdlc("run", str(rnd2 / "checks"), "test", code=1)
        out = p.sdlc("reconcile", str(rnd2))
        self.assertIn("correctness#F001", p.field(out, "open"))

    def test_dismissed_finding_stays_dismissed(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        self.finding_round(rnd, verdict="UNSURE")
        p.sdlc("reconcile", str(rnd))
        p.report(rnd, "arbiter", "arbiter", "COMPLETE",
                 rulings=[{"key": "correctness#F001", "ruling": "DISMISSED", "reason": "fine"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        rnd2 = p.root / p.field(p.sdlc("new-round", "--reopen", str(rnd.parent)), "round")
        p.sdlc("snapshot", str(rnd2))
        p.gate(rnd2)
        self.finding_round(rnd2)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd2)), "verdict"), "COMPLETE")

    def test_gates_run_on_base_when_dirty_and_build_failure_blocks(self) -> None:
        p = self.p
        p.spec()
        p.sdlc("set", "E01", "status=clean")
        p.write("FAIL", "")
        out = p.sdlc("gates")
        self.assertIn("Running gates on the base revision", out)
        self.assertIn("advisory: none", out)
        self.assertNotIn("sdlc-gates", p.sh("jj", "workspace", "list").stdout)
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('build = "true"', 'build = "false"'))
        p.sdlc("gates", code=1)
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "blocked")

    def test_malformed_and_blocked_reports_do_not_crash(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", ["CLEAN"], findings=[{"id": {"F001": 1}}])
        p.report(rnd, "tests", "critic", "BLOCKED", notes="needs fixtures")
        p.clean_critic(rnd, "standards")
        out = p.sdlc("reconcile", str(rnd))
        self.assertIn("invalid: .sdlc/runs", out)
        path = p.report(rnd, "correctness", "critic", "FINDINGS",
                        findings=[{"id": "F001", "severity": "major", "claim": "c",
                                   "ref": "src/lib.py:2-6", "quote": "return 0\n\n\ndef feature_x(items=(1,)):",
                                   "impact": "i", "fix": "f"}],
                        coverage={"paths": ["."], "dimensions": ["d"]})
        p.sdlc("check-report", str(path))
        p.sdlc("check-report", str(rnd / "tests.md"))


class Style(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_reports_reject_filler_dashes_and_bloat(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        cover = {"paths": ["."], "dimensions": ["d"]}

        def critic(claim: str, fix: str = "Return `1`.") -> str:
            path = p.report(rnd, "correctness", "critic", "FINDINGS", coverage=cover,
                            findings=[{"id": "F001", "severity": "major", "claim": claim,
                                       "ref": "src/lib.py:6", "quote": "return items[len(items)]",
                                       "impact": "Every call raises.", "fix": fix}])
            return p.sdlc("check-report", str(path), code=None)

        out = critic("Error handling could potentially be improved \u2014 it is not robust.")
        self.assertIn('"could potentially" is filler', out)
        self.assertIn('"robust" is filler', out)
        self.assertIn("replace the em dash", out)
        out = critic("Indexing past the end raises; callers crash.")
        self.assertIn("replace the semicolon", out)
        out = critic(" ".join(["word"] * 31) + ".")
        self.assertIn("31 words, the limit is 30", out)
        out = critic("`items[len(items)]` raises IndexError for every input.",
                     fix="Replace it with `return 1; // ok` and add a test.")
        self.assertIn("PASS", out)

    def test_lint_prose_and_spec_and_subject(self) -> None:
        p = self.p
        good = p.write("notes/good.md", "---\nx: 1\n---\nThe parser rejects `a; b` input.\n")
        bad = p.write("notes/bad.md", "We will leverage various tools, etc.\n")
        self.assertIn("PASS", p.sdlc("lint-prose", str(good)))
        out = p.sdlc("lint-prose", str(bad), code=1)
        for phrase in ("leverage", "various", "etc."):
            self.assertIn(f'"{phrase}"', out)
        p.spec(TASK.replace("Add the feature function.", "Add a comprehensive feature.")
               .replace("feat(core): add feature function", "feat(core): add robust feature"))
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "spec")
        self.assertIn('"comprehensive" is filler', out)
        self.assertIn('subject: "robust" is filler', out)


class Engineering(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_builder_must_state_approach_and_earn_limitations(self) -> None:
        p = self.p
        rnd = p.start_task()
        path = p.report(rnd, "builder", "builder", "COMPLETE",
                        limitations=[{"what": "Slow on huge input."}])
        text = path.read_text().replace("approach:", "unused:")
        path.write_text(text)
        out = p.sdlc("check-report", str(path), code=1)
        self.assertIn("approach is required", out)
        self.assertIn("the constraint that forces it", out)

    def test_rewrite_mode_needs_a_perf_plan_and_perf_on_every_task(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "build"', 'mode = "rewrite"'))
        p.spec()
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "spec")
        self.assertIn("PERF.md is required", out)
        sections = "\n\n".join(f"## {title}\n\n{body}" for title, body in (
            ("Workloads", "| Workload | Input | Command |\n| --- | --- | --- |\n| sort | 1 GB | `bench sort` |"),
            ("Reference", "| Workload | Reference | Measured how |\n| --- | --- | --- |\n| sort | 9.1 s | hyperfine |"),
            ("Targets", "| Workload | Target | Stretch |\n| --- | --- | --- |\n| sort | 0.9 s | 0.1 s |"),
            ("Designs considered", "- Radix sort on prefixes: 10x estimate, chosen."),
            ("Chosen design", "Radix sort on 8-byte prefixes with a merge pass."),
            ("Floor", "Reading 1 GB at 10 GB/s takes 0.1 s.")))
        p.write(".sdlc/specs/PERF.md", "---\nschema: sdlc-perf/1\n---\n\n# Plan\n\n" + sections + "\n")
        p.sdlc("set", "E01", "status=clean")
        p.sdlc("gates")
        rnd = p.root / p.field(p.sdlc("new-run", "T", "--task", "E01-T01"), "round")
        p.write("src/lib.py", "x = 1\n")
        self.assertIn("perf", p.field(p.sdlc("snapshot", str(rnd)), "roles").split())

    def test_brief_with_multiline_placeholder_is_unfinished(self) -> None:
        p = self.p
        shutil.copyfile(TEMPLATE.parent / "BRIEF.md", p.root / ".sdlc/BRIEF.md")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "brief")


class Hardening(unittest.TestCase):
    """Regression tests for the defects the multi-model self-review confirmed."""

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def snapped(self, buggy: bool = False) -> Path:
        rnd = self.p.build_round_one(buggy=buggy)
        self.p.sdlc("snapshot", str(rnd))
        self.p.gate(rnd)
        return rnd

    def complete(self, rnd: Path) -> None:
        for role in ("correctness", "tests", "standards", "design"):
            self.p.clean_critic(rnd, role)
        self.assertEqual(self.p.field(self.p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")

    def test_blocked_verifier_without_verdicts_needs_the_user(self) -> None:
        p = self.p
        rnd = self.snapped(buggy=True)
        p.report(rnd, "correctness", "critic", "FINDINGS", coverage={"paths": ["."], "dimensions": ["d"]},
                 findings=[{"id": "F001", "severity": "major", "claim": "c", "ref": "src/lib.py:6",
                            "quote": "return items[len(items)]", "impact": "i", "fix": "f"}])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.report(rnd, "v-correctness", "verifier", "BLOCKED", notes="Needs the spec.")
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "NEEDS_USER")

    def test_corrupt_state_fails_cleanly(self) -> None:
        p = self.p
        rnd = self.snapped()
        (rnd.parent / "run.json").write_text("{not json")
        out = p.sdlc("reconcile", str(rnd), code=2)
        self.assertIn("cannot read", out)
        self.assertNotIn("Traceback", out)
        (p.root / ".sdlc/cycle.json").write_text("[]")
        self.assertIn("expected a JSON object", p.sdlc("status", code=2))

    def test_set_cannot_mark_a_task_committed(self) -> None:
        p = self.p
        p.spec()
        self.assertIn("only `sdlc record-commit`", p.sdlc("set", "E01-T01", "status=committed", code=2))
        self.assertIn("only `sdlc record-commit`", p.sdlc("set", "E01-T01", "commit=abc", code=2))
        self.assertIn("not valid YAML", p.sdlc("set", "E01-T01", "depends_on=[a", code=2))

    def test_invalid_evidence_reruns_before_arbitration(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.report(rnd, "builder", "builder", "COMPLETE", model=None,
                 test_disputes=[{"path": "tests/feature.txt", "reason": "contradicts the spec"}])
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "CLEAN", findings=[], coverage={"paths": ["."], "dimensions": ["d"]},
                 checks=["/etc/passwd"])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "RERUN")
        self.assertIn("relative to the project", out)

    def test_reconcile_needs_a_snapshot(self) -> None:
        p = self.p
        rnd = p.start_task()
        (rnd / "checks").mkdir()
        self.assertIn("no snapshot", p.sdlc("reconcile", str(rnd), code=2))

    def test_interrupted_snapshot_can_be_retried_and_deletions_count(self) -> None:
        p = self.p
        rnd = p.start_task()
        (p.root / "README.md").unlink()
        (rnd / "subject.txt").write_text("stale\n")
        (rnd / "snapshot.json.partial").write_text("{}")
        out = p.sdlc("snapshot", str(rnd))
        self.assertIn("subject: 0 files", out)
        self.assertEqual(json.loads((rnd / "snapshot.json").read_text())["changed"], ["README.md"])

    def test_commands_that_rewrite_reviewed_files_fail_the_round(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace(
            "[commands]\n", "[commands]\nfmt = \"sh -c 'test ! -f .sdlc/FMT || echo formatted >> src/lib.py'\"\n", 1))
        rnd = self.snapped()
        p.write(".sdlc/FMT", "")
        out = p.sdlc("run", str(rnd / "checks"), "fmt", code=2)
        self.assertIn("modified reviewed files", out)
        receipt = json.loads((rnd / "checks/fmt-1.receipt.json").read_text())
        self.assertEqual(receipt["drift"], ["src/lib.py"])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        self.assertIn("drift#tree", p.field(out, "open"))

    def test_filters_and_denied_dependencies_are_refused(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace("deny = []", 'deny = ["leftpad"]'))
        rnd = p.start_task()
        self.assertIn("a filter may hold", p.sdlc("run", str(rnd / "red"), "test_focused", "--filter",
                                                  "x'; touch pwned; '", code=2))
        self.assertIn("deny forbids: leftpad", p.sdlc("run", str(rnd / "deps"), "--dep",
                                                      "true add leftpad@1.0", code=2))

    def test_manifest_edited_after_its_package_manager_command_is_refused(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.write("Cargo.toml", "[package]\nname = 'x'\n")
        p.sdlc("run", str(rnd / "deps"), "--dep", "true add nom")
        p.sdlc("run", str(rnd / "deps"), "--dep", "true add serde")
        self.assertTrue((rnd / "deps/dependency-2.receipt.json").is_file())
        p.write("Cargo.toml", "[package]\nname = 'x'\n[dependencies]\nhand = '1'\n")
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        for role in ("correctness", "tests", "standards", "design", "supply"):
            p.clean_critic(rnd, role)
        p.sdlc("reconcile", str(rnd))
        out = p.sdlc("check-commit", "E01-T01", code=1)
        self.assertIn("Cargo.toml changed after its package-manager command", out)

    def test_frozen_tests_red_runs_and_extra_commit_files(self) -> None:
        p = self.p
        rnd = self.snapped()
        self.complete(rnd)
        frozen = rnd / "tests.sha256"
        self.assertIn("frozen files unchanged", p.sdlc("freeze", "--check", str(frozen)))
        self.assertIn("manifest not found", p.sdlc("freeze", "--check", str(rnd / "nope.sha256"), code=2))
        p.write("tests/feature.txt", "edited\n")
        self.assertIn("frozen files changed", p.sdlc("freeze", "--check", str(frozen), code=1))
        p.write("tests/feature.txt", "feature_x returns 1\n")
        for receipt in (rnd / "red").glob("*.receipt.json"):
            receipt.write_text(json.dumps({"key": "test_focused", "exit_code": 1}))
        self.assertIn("no failing red run recorded", p.sdlc("check-commit", "E01-T01", code=1))

    def test_record_commit_refuses_unreviewed_files(self) -> None:
        p = self.p
        rnd = self.snapped()
        self.complete(rnd)
        p.sdlc("set", "E01-T01", "status=clean")
        p.write("README.md", "sneaked in\n")
        p.sh("jj", "commit", "-m", "feat(core): add feature function")
        out = p.sdlc("record-commit", "E01-T01", code=1)
        self.assertIn("never reviewed: README.md", out)

    def test_advisory_keys_come_from_receipts_not_frontmatter(self) -> None:
        p = self.p
        p.spec()
        p.sdlc("set", "E01", "status=clean")
        p.sdlc("gates")
        verify = p.root / ".sdlc/VERIFY.md"
        verify.write_text(verify.read_text().replace("advisory: []", "advisory:\n- test"))
        rnd = p.root / p.field(p.sdlc("new-run", "T", "--task", "E01-T01"), "round")
        p.write("src/lib.py", "x = 1\n")
        p.write(".sdlc/FAIL", "")
        p.sdlc("snapshot", str(rnd))
        p.sdlc("run", str(rnd / "checks"), "test", code=1)
        self.assertIn("gate#test-1", p.field(p.sdlc("reconcile", str(rnd)), "open"))

    def test_new_cycle_resumes_after_an_interruption(self) -> None:
        p = self.p
        partial = p.root / ".sdlc/archive/001.partial"
        partial.mkdir(parents=True)
        (partial / "new-cycle.json").write_text(json.dumps({"cycle": 1, "committed": False, "first_epic": 1}))
        shutil.move(str(p.root / ".sdlc/BRIEF.md"), str(partial / "BRIEF.md"))
        out = p.sdlc("new-cycle", "--mode", "build")
        self.assertIn("resuming", out)
        self.assertTrue((p.root / ".sdlc/archive/001/BRIEF.md").is_file())
        self.assertFalse(partial.exists())
        self.assertIn("cycle: 2", p.sdlc("status"))

    def test_spec_review_subject_follows_new_files(self) -> None:
        p = self.p
        p.spec()
        rnd = p.root / p.field(p.sdlc("new-run", "S", "--epic", "E01"), "round")
        p.write(".sdlc/specs/E01-core/STORY-02-more.md", "---\nid: E01-S02\n---\n# More\n")
        p.sdlc("snapshot", str(rnd))
        self.assertIn(".sdlc/specs/E01-core/STORY-02-more.md", (rnd / "subject.txt").read_text())

    def test_agents_cannot_publish(self) -> None:
        self.assertIn("unrecognized arguments: --publish",
                      self.p.sdlc("run", str(self.p.root / ".sdlc/pr/publish"), "--publish", code=2))

    def test_verdict_settings_are_frozen_at_the_snapshot(self) -> None:
        p = self.p
        rnd = self.snapped(buggy=True)
        p.report(rnd, "correctness", "critic", "FINDINGS", coverage={"paths": ["."], "dimensions": ["d"]},
                 findings=[{"id": "F001", "severity": "major", "claim": "c", "ref": "src/lib.py:6",
                            "quote": "return items[len(items)]", "impact": "i", "fix": "f"}])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "r"}])
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('block_on = ["critical", "major"]', 'block_on = ["critical"]'))
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "REWORK")
        config.write_text(config.read_text().replace('block_on = ["critical"]', 'block_on = ["severe"]'))
        rnd2 = p.root / p.field(p.sdlc("new-round", str(rnd.parent)), "round")
        self.assertIn("block_on must list severities", p.sdlc("snapshot", str(rnd2), code=2))
        self.assertFalse((rnd2 / "snapshot.json").exists())

    def test_commands_get_an_allowlisted_environment_with_secrets_masked(self) -> None:
        p = self.p
        p.env.update(SDLC_TEST_TOKEN="hunter2secret", SDLC_TEST_PLAIN="visible", OTHER_VAR="leaked")
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace(
            "[commands]\n", '[commands]\nenvdump = "echo T=$SDLC_TEST_TOKEN P=$SDLC_TEST_PLAIN O=${OTHER_VAR:-unset}"\n', 1)
            .replace("env_pass = []", 'env_pass = ["SDLC_TEST_*"]'))
        p.sdlc("run", str(p.root / ".sdlc/envcheck"), "envdump")
        log = (p.root / ".sdlc/envcheck/envdump-1.log").read_text()
        self.assertEqual(log.strip(), "T=[masked] P=visible O=unset")

    @unittest.skipUnless(sys.platform.startswith("linux"), "the subreaper is Linux only")
    def test_processes_a_command_leaves_behind_are_stopped(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace(
            "[commands]\n", '[commands]\nleak = "setsid sleep 317 & sleep 318 & echo started"\n', 1))
        out = p.sdlc("run", str(p.root / ".sdlc/leak"), "leak")
        self.assertIn("stopped 2 processes", out)
        self.assertEqual(json.loads((p.root / ".sdlc/leak/leak-1.receipt.json").read_text())["orphans"], 2)
        alive = [d for d in Path("/proc").iterdir() if d.name.isdigit()
                 and (d / "cmdline").exists() and b"sleep\x0031" in (d / "cmdline").read_bytes()]
        self.assertEqual(alive, [])

    def test_citations_survive_a_git_commit(self) -> None:
        p = Project("git")
        try:
            rnd = p.build_round_one(buggy=True)
            p.sdlc("snapshot", str(rnd))
            p.sh("git", "add", "-A")
            p.sh("git", "commit", "-qm", "chore: move the base")
            p.write("README.md", "rewritten\n")
            path = p.report(rnd, "correctness", "critic", "FINDINGS", coverage={"paths": ["."], "dimensions": ["d"]},
                            findings=[{"id": "F001", "severity": "minor", "claim": "c", "ref": "README.md:1",
                                       "quote": "project", "impact": "i", "fix": "f"}])
            self.assertIn("PASS", p.sdlc("check-report", str(path)))
        finally:
            p.close()


    def test_blocked_report_findings_are_still_validated(self) -> None:
        p = self.p
        rnd = self.snapped()
        path = p.report(rnd, "correctness", "critic", "BLOCKED", notes="Needs the spec.",
                        findings=[{"id": "F001", "severity": "major", "claim": "c", "ref": "src/lib.py:1",
                                   "quote": "not on that line", "impact": "i", "fix": "f"}])
        self.assertIn("quote does not match", p.sdlc("check-report", str(path), code=1))

    def test_close_run_reviews_everything_since_the_epic_started(self) -> None:
        p = self.p
        rnd = self.snapped()
        self.complete(rnd)
        p.sdlc("set", "E01-T01", "status=clean")
        p.sh("sh", "-c", p.field(p.sdlc("check-commit", "E01-T01"), "commit"))
        p.sdlc("record-commit", "E01-T01")
        close = p.root / p.field(p.sdlc("new-run", "X", "--epic", "E01"), "round")
        out = p.sdlc("snapshot", str(close))
        self.assertEqual(sorted((close / "subject.txt").read_text().split()), ["src/lib.py", "tests/feature.txt"])
        self.assertIn("integration", p.field(out, "roles"))

    def test_install_check_catches_missing_runtime_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for skill in CLI.parents[2].glob("sdlc*"):
                if skill.is_dir():
                    shutil.copytree(skill, Path(tmp) / skill.name)
            (Path(tmp) / "sdlc/references/style.md").unlink()
            proc = subprocess.run(["python3", str(Path(tmp) / "sdlc/bin/sdlc"), "check-install", tmp],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("style.md is missing", proc.stdout)


class Notary(unittest.TestCase):
    """The notary signs receipts for commands it ran, and every check demands the signature."""

    def setUp(self) -> None:
        self.p = Project("jj")
        self.home = self.p.root.parent / "notary"
        self.p.env["SDLC_NOTARY_DIR"] = str(self.home)
        self.server: subprocess.Popen | None = None

    def tearDown(self) -> None:
        self.stop()
        self.p.close()

    def start(self) -> None:
        self.server = subprocess.Popen(["python3", str(CLI), "notary", str(self.p.root), "--sandbox", "none"],
                                       env=self.p.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for _ in range(200):
            if (self.home / "notary.sock").exists():
                return
            time.sleep(0.05)
        self.fail(f"the notary did not start: {self.server.stdout.read().decode()}")

    def stop(self) -> None:
        if self.server is not None:
            self.server.terminate()
            self.server.wait()
            self.server.stdout.close()
            self.server = None

    def test_receipts_need_the_notary_signature(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        self.start()
        p.gate(rnd)
        receipt = rnd / "checks/test-1.receipt.json"
        self.assertTrue(receipt.with_name("test-1.receipt.json.sig").is_file())
        for role in ("correctness", "tests", "standards", "design"):
            p.clean_critic(rnd, role)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")

        data = json.loads(receipt.read_text())
        receipt.write_text(json.dumps(dict(data, duration_s=0.5), indent=2) + "\n")
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "RERUN")
        self.assertIn("signature does not match", out)
        receipt.with_name("test-1.receipt.json.sig").unlink()
        self.assertIn("not signed by the notary", p.sdlc("reconcile", str(rnd)))

        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace("[commands]\n", "[commands]\nextra = \"true\"\n", 1))
        self.assertIn("restart it to accept the change", p.sdlc("run", str(rnd / "checks"), "test", code=2))
        self.stop()
        self.assertFalse((self.home / "notary.sock").exists())
        self.assertIn("the notary is not running", p.sdlc("run", str(rnd / "checks"), "test", code=2))
        p.sdlc("notary", str(p.root), "--forget")
        p.sdlc("run", str(rnd / "checks"), "test")
        self.assertFalse((rnd / "checks/test-1.receipt.json.sig").exists())

    def test_runner_refuses_other_commands_and_projects(self) -> None:
        p = self.p
        self.start()
        conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        conn.connect(str(self.home / "notary.sock"))
        with conn, conn.makefile("rwb") as stream:
            stream.write(json.dumps({"root": str(p.root), "cwd": str(p.root),
                                     "argv": ["set", "E01-T01", "status=committed", "--root", str(p.root)]}).encode() + b"\n")
            stream.flush()
            self.assertIn("only `sdlc run` and `sdlc gates`", stream.readline().decode())
        conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        conn.connect(str(self.home / "notary.sock"))
        with conn, conn.makefile("rwb") as stream:
            stream.write(json.dumps({"root": "/", "cwd": "/", "argv": ["gates", "--root", "/"]}).encode() + b"\n")
            stream.flush()
            self.assertIn("is not served", stream.readline().decode())


class Snapshots(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_snapshot_hashes_only_changes_and_vouches_for_the_rest(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        snap = json.loads((rnd / "snapshot.json").read_text())
        self.assertEqual(sorted(snap["files"]), ["src/lib.py", "tests/feature.txt"])
        self.assertEqual(snap["changed"], ["src/lib.py", "tests/feature.txt"])
        cover = {"paths": ["."], "dimensions": ["d"]}

        def cite(ref: str, quote: str) -> str:
            path = p.report(rnd, "correctness", "critic", "FINDINGS", coverage=cover,
                            findings=[{"id": "F001", "severity": "minor", "claim": "c",
                                       "ref": ref, "quote": quote, "impact": "i", "fix": "f"}])
            return p.sdlc("check-report", str(path), code=None)

        self.assertIn("PASS", cite("README.md:1", "project"))
        self.assertIn("PASS", cite("src/lib.py:6", "return items[len(items)]"))
        p.write(".sdlc/notes.md", "scratch\n")
        self.assertIn("not in the round snapshot", cite(".sdlc/notes.md:1", "scratch"))
        p.sh("jj", "describe", "-m", "chore: move the base")
        p.sh("jj", "new")
        p.write("README.md", "rewritten\n")
        self.assertIn("PASS", cite("README.md:1", "project"))
        self.assertIn("quote does not match", cite("README.md:1", "rewritten"))
        self.assertIn("PASS", cite("src/lib.py:6", "return items[len(items)]"))


class Legacy(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_rounds_and_maps_from_older_versions_keep_working(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        (rnd / "snapshot.json").unlink()
        rows = []
        for name in ("README.md", "src/lib.py", "tests/feature.txt"):
            data = (p.root / name).read_bytes()
            rows.append(f"{hashlib.sha256(data).hexdigest()}\t{len(data.decode().splitlines())}\t{name}")
        (rnd / "baseline.sha256").write_text("\n".join(rows) + "\n")
        path = p.report(rnd, "correctness", "critic", "FINDINGS", coverage={"paths": ["."], "dimensions": ["d"]},
                        findings=[{"id": "F001", "severity": "minor", "claim": "c", "ref": "README.md:1",
                                   "quote": "project", "impact": "i", "fix": "f"}])
        self.assertIn("PASS", p.sdlc("check-report", str(path)))
        p.sdlc("run", str(rnd / "checks"), "build")
        index = p.root / ".sdlc/orientation/INDEX.md"
        index.rename(p.root / ".sdlc/ORIENTATION.md")
        index.parent.rmdir()
        out = p.sdlc("status")
        self.assertNotEqual(p.field(out, "phase"), "orient")
        self.assertIn("move .sdlc/ORIENTATION.md to .sdlc/orientation/INDEX.md", out)


class Scratch(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_commands_and_gates_use_project_scratch_not_system_tmp(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace(
            "[commands]\n", "[commands]\nprobe = \"sh -c 'echo $TMPDIR; touch $TMPDIR/x'\"\n", 1))
        out_dir = p.root / ".sdlc/probe"
        p.sdlc("run", str(out_dir), "probe")
        logged = (out_dir / "probe-1.log").read_text().strip()
        self.assertTrue(logged.startswith(str(p.root / ".sdlc/tmp/run-probe-")), logged)
        self.assertFalse(Path(logged).exists())
        p.spec()
        p.sdlc("set", "E01", "status=clean")
        p.write("src/dirty.py", "x = 1\n")
        out = p.sdlc("gates")
        self.assertIn(str(p.root / ".sdlc/tmp/gates-"), out)
        self.assertEqual(list((p.root / ".sdlc/tmp").iterdir()), [])

    def test_tmp_creates_and_cleans_scratch_dirs(self) -> None:
        p = self.p
        made = Path(p.sdlc("tmp", "notes").strip())
        self.assertEqual(made.parent, p.root / ".sdlc/tmp")
        self.assertTrue(made.name.startswith("notes-"))
        self.assertNotIn(".sdlc", p.sh("jj", "file", "list").stdout)
        p.sdlc("tmp", "--clean")
        self.assertFalse((p.root / ".sdlc/tmp").exists())


class ReviewMode(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_review_mode_stops_after_the_report(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        text = config.read_text().replace('mode = "build"', 'mode = "review"')
        for key in ("build", "test", "verify"):
            text = "\n".join(f"{key} = []" if line.startswith(f"{key} = ") else line
                             for line in text.splitlines())
        config.write_text(text + "\n")
        shutil.copyfile(TEMPLATE.parent / "BRIEF.md", p.root / ".sdlc/BRIEF.md")
        (p.root / ".sdlc/orientation/INDEX.md").unlink()
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "orient")
        p.write(".sdlc/orientation/INDEX.md", "# Orientation\n")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "review")
        p.write(".sdlc/review/INDEX.md", "# Review\n\nAll good.\n")
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "done")
        self.assertIn("Change nothing", out)
        config.write_text(config.read_text().replace('mode = "review"', 'mode = "reveiw"'))
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "blocked")

    def test_init_sets_the_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(["python3", str(CLI), "init", "--root", tmp, "--mode", "review"],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn('mode = "review"', (Path(tmp) / ".sdlc/config.toml").read_text())
            proc = subprocess.run(["python3", str(CLI), "init", "--root", tmp, "--mode", "nope"],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)


class ReviewReport(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")
        config = self.p.root / ".sdlc/config.toml"
        text = config.read_text().replace('mode = "build"', 'mode = "review"')
        text = "\n".join('researchers = ["sentinel", "bugcatcher"]' if line.startswith("researchers =")
                         else line for line in text.splitlines())
        config.write_text(text + "\n")

    def tearDown(self) -> None:
        self.p.close()

    def test_research_round_survives_a_commit(self) -> None:
        p = self.p
        rnd = p.root / p.field(p.sdlc("new-run", "R", "--slug", "full"), "round")
        p.write("src/extra.py", "x = 1\n")
        p.sdlc("snapshot", str(rnd))
        p.sh("jj", "commit", "-m", "feat: add extra")
        p.write("src/lib.py", "changed\n")
        cover = {"paths": ["src/"], "dimensions": ["d"]}
        finding = {"id": "F001", "severity": "major", "claim": "Base returns the wrong value.",
                   "ref": "src/lib.py:2", "quote": "return 0", "impact": "Callers break.", "fix": "Return 1."}
        p.report(rnd, "sentinel", "researcher", "COMPLETE", coverage=cover, findings=[finding])
        p.report(rnd, "bugcatcher", "researcher", "COMPLETE", coverage=cover, findings=[])
        p.report(rnd, "v-sentinel", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "Line 2 returns 0."}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        p.write("src/extra.py", "x = 2\n")
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "NEEDS_USER")

    def test_review_splits_into_area_files_and_needs_a_summary(self) -> None:
        p = self.p
        rnd = p.root / p.field(p.sdlc("new-run", "R", "--slug", "full"), "round")
        p.sdlc("snapshot", str(rnd))
        cover = {"paths": ["src/"], "dimensions": ["d"]}
        crash = {"id": "F001", "severity": "critical", "claim": "Base returns the wrong value.",
                 "ref": "src/lib.py:2", "quote": "return 0", "impact": "Callers break.",
                 "fix": "Return 1."}
        p.report(rnd, "sentinel", "researcher", "COMPLETE", coverage=cover, findings=[crash])
        p.report(rnd, "bugcatcher", "researcher", "COMPLETE", coverage=cover, findings=[
            dict(crash), dict(crash, id="F002", severity="nit", claim="Name is short.",
                              ref="src/lib.py:1", quote="def base():"),
            dict(crash, id="F003", severity="major", claim="False alarm.")])
        p.report(rnd, "v-sentinel", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "Line 2 returns 0."}])
        p.report(rnd, "v-bugcatcher", "verifier", "COMPLETE", verdicts=[
            {"id": "F001", "verdict": "CONFIRMED", "reason": "Seen."},
            {"id": "F003", "verdict": "REFUTED", "reason": "Not a defect.", "ref": "src/lib.py:1",
             "quote": "def base():"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        p.sdlc("review-report", str(rnd))
        review = p.root / ".sdlc/review"
        self.assertEqual(sorted(f.name for f in review.iterdir()),
                         ["INDEX.md", "correctness.md", "questions.md", "refuted.md", "security.md"])
        index = (review / "INDEX.md").read_text()
        self.assertEqual(index.count("Base returns the wrong value."), 1)
        self.assertIn("[security](security.md) | 1 | 0 | 0 | 0", index)
        security = (review / "security.md").read_text()
        self.assertIn("also found by: `bugcatcher#F001`", security)
        self.assertIn("**Verifier.** Line 2 returns 0.", security)
        self.assertIn("## Nits", (review / "correctness.md").read_text())
        self.assertIn("False alarm.", (review / "refuted.md").read_text())
        self.assertTrue((rnd.parent / "FINAL" / "INDEX.md").is_file())
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "review")
        (review / "INDEX.md").write_text(index.replace(
            index.split("## Summary\n\n")[1].split("\n")[0], "One critical defect in `base`."))
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "done")
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "review"', 'mode = "audit"'))
        p.spec()
        out = p.sdlc("status")
        self.assertIn("review finding bugcatcher#F001 has no owner", out)
        self.assertIn("review finding sentinel#F001 has no owner", out)
        self.assertNotIn("F003", out)
        story = p.root / ".sdlc/specs/E01-core/STORY-01-feature.md"
        story.write_text(story.read_text().replace(
            "epic: E01\n", "epic: E01\nsource_findings: [sentinel#F001, atlas#F009]\n"))
        p.write(".sdlc/specs/CHANGES/C0001-defer.md", "# C0001 Defer\n\n## Rejected or deferred\n\n"
                "- bugcatcher#F001: the same defect as sentinel#F001.\n")
        out = p.sdlc("status")
        self.assertNotIn("has no owner", out)
        self.assertIn("unknown finding atlas#F009", out)


class FolderOfRepos(unittest.TestCase):
    def test_folder_snapshot_includes_each_repos_review_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["python3", str(CLI), "init", "--root", tmp, "--mode", "review"],
                           check=True, capture_output=True)
            for name, text in (("svc/src/app.py", "x = 1\n"), ("svc/.sdlc/review/INDEX.md", "# Review\n"),
                               ("svc/.sdlc/orientation/INDEX.md", "# Map\n"),
                               ("svc/.sdlc/review/security.md", "# Security\n"),
                               ("svc/.sdlc/config.toml", "mode = 'review'\n"),
                               ("svc/.sdlc/runs/R0001-x/run.json", "{}\n"), ("svc/.git/HEAD", "ref\n")):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text)
            out = subprocess.run(["python3", str(CLI), "new-run", "R", "--root", tmp],
                                 capture_output=True, text=True, check=True).stdout
            rnd = root / next(line.split(": ", 1)[1] for line in out.splitlines()
                              if line.startswith("round: "))
            subprocess.run(["python3", str(CLI), "snapshot", str(rnd), "--root", tmp],
                           capture_output=True, text=True, check=True)
            files = sorted(json.loads((rnd / "snapshot.json").read_text())["files"])
            self.assertEqual(files, ["svc/.sdlc/orientation/INDEX.md", "svc/.sdlc/review/INDEX.md",
                                     "svc/.sdlc/review/security.md", "svc/src/app.py"])


class Workspace(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repos"
        self.root.mkdir()
        jj_config = Path(self.tmp.name) / "jj.toml"
        jj_config.write_text('[user]\nname = "Test"\nemail = "test@example.com"\n')
        self.env = dict(os.environ, JJ_CONFIG=str(jj_config))
        for name, size in (("small", 1), ("big", 50)):
            repo = self.root / name
            repo.mkdir()
            (repo / "main.py").write_text("x = 1\n" * size)
            subprocess.run(["jj", "git", "init"], cwd=repo, env=self.env, capture_output=True, check=True)
        (self.root / "notes").mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def sdlc(self, *args: str, cwd: Path | None = None, code: int = 0) -> str:
        proc = subprocess.run(["python3", str(CLI), *args], cwd=cwd or self.root, env=self.env,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        return proc.stdout + proc.stderr

    def test_workspace_sets_up_every_repository_and_gates_the_folder(self) -> None:
        out = self.sdlc("init", "--workspace", "--mode", "review")
        self.assertIn("added [workspace] with 2 repositories", out)
        config = tomllib.loads((self.root / ".sdlc/config.toml").read_text())
        self.assertEqual(config["workspace"]["repos"], ["big", "small"])
        for name in ("big", "small"):
            repo_config = (self.root / name / ".sdlc/config.toml").read_text()
            self.assertNotIn("[workspace]", repo_config)
            self.assertIn('mode = "review"', repo_config)
            tracked = subprocess.run(["jj", "file", "list"], cwd=self.root / name, env=self.env,
                                     capture_output=True, text=True).stdout
            self.assertNotIn(".sdlc", tracked)
        self.assertFalse((self.root / "notes/.sdlc").exists())
        self.assertIn("kept its existing .sdlc/", self.sdlc("init", "--workspace", "--mode", "review"))
        status = self.sdlc("status")
        self.assertIn("workspace: 2 repositories (2 orient)", status)
        self.assertIn("phase: repos", status)
        self.assertIn("target: big, small", status)
        for name in ("big", "small"):
            state = self.root / name / ".sdlc"
            (state / "orientation").mkdir()
            (state / "orientation/INDEX.md").write_text("# Map\n")
            (state / "review").mkdir()
            (state / "review/INDEX.md").write_text("# Review\n\nNothing blocking.\n")
        status = self.sdlc("status")
        self.assertIn("(2 done)", status)
        self.assertIn("phase: orient", status)

    def test_workspace_refuses_a_repository_root(self) -> None:
        out = self.sdlc("init", "--workspace", "--root", str(self.root / "big"), code=2)
        self.assertIn("is itself a repository", out)


class ReviewMerge(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")
        config = self.p.root / ".sdlc/config.toml"
        text = config.read_text().replace('mode = "build"', 'mode = "review"')
        text = "\n".join('researchers = ["sentinel", "bugcatcher"]' if line.startswith("researchers =")
                         else line for line in text.splitlines())
        config.write_text(text + "\n")

    def tearDown(self) -> None:
        self.p.close()

    def review_run(self, slug: str, subject: str, ref: str, quote: str) -> Path:
        p = self.p
        rnd = p.root / p.field(p.sdlc("new-run", "R", "--slug", slug, "--subject", subject), "round")
        p.sdlc("snapshot", str(rnd))
        cover = {"paths": [subject], "dimensions": ["d"]}
        finding = {"id": "F001", "severity": "major", "claim": f"Defect in {subject}.", "ref": ref,
                   "quote": quote, "impact": "Callers break.", "fix": "Fix it."}
        p.report(rnd, "sentinel", "researcher", "COMPLETE", coverage=cover, findings=[finding])
        p.report(rnd, "bugcatcher", "researcher", "COMPLETE", coverage=cover, findings=[])
        p.report(rnd, "v-sentinel", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "Seen."}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        return rnd

    def test_several_runs_merge_into_one_review(self) -> None:
        p = self.p
        core = self.review_run("core", "src", "src/lib.py:2", "return 0")
        docs = self.review_run("docs", "README.md", "README.md:1", "project")
        self.assertIn("name each run once", p.sdlc("review-report", str(core), str(core), code=2))
        out = p.sdlc("review-report", str(core), str(docs))
        self.assertIn("2 runs", out)
        review = p.root / ".sdlc/review"
        security = (review / "security.md").read_text()
        self.assertIn("`R0001-core/sentinel#F001`", security)
        self.assertIn("`R0002-docs/sentinel#F001`", security)
        index = (review / "INDEX.md").read_text()
        meta = yaml.safe_load(index.split("---\n")[1])
        self.assertEqual([r["run"] for r in meta["runs"]], ["R0001-core", "R0002-docs"])
        self.assertIn("`R0002-docs/bugcatcher`", index)
        for rnd in (core, docs):
            self.assertTrue((rnd.parent / "FINAL" / "INDEX.md").is_file())
        (review / "INDEX.md").write_text(index.replace(
            index.split("## Summary\n\n")[1].split("\n")[0], "Two major defects."))
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "done")
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "review"', 'mode = "audit"'))
        p.spec()
        story = p.root / ".sdlc/specs/E01-core/STORY-01-feature.md"
        story.write_text(story.read_text().replace(
            "epic: E01\n", "epic: E01\nsource_findings: [R0001-core/sentinel#F001]\n"))
        out = p.sdlc("status")
        self.assertIn("review finding R0002-docs/sentinel#F001 has no owner", out)
        self.assertNotIn("R0001-core/sentinel#F001 has no owner", out)
        self.assertNotIn("unknown finding", out)


class Research(unittest.TestCase):
    OPTIONS = """---
schema: sdlc-options/1
---

# Options

## Question

Rewrite the parser in Rust, or keep it.

## Option: Do nothing

- **Value:** Keeps a working parser.
- **Cost:** None now.
- **Risk:** Memory bugs keep appearing.
- **Reversibility:** Fully reversible.
- **First value:** None.
- **Evidence:** `prior-art#F001`.

## Option: Replace one module at a time

- **Value:** Removes the bug class in the lexer first.
- **Cost:** 3 to 5 epics, from the spike rate.
- **Risk:** The FFI boundary adds overhead.
- **Reversibility:** Each module can be reverted.
- **First value:** After the first epic.
- **Evidence:** Spike `lexer`.

## Recommendation

Replace one module at a time, with medium confidence.
"""
    ROADMAP = """---
schema: sdlc-roadmap/1
---

# Roadmap

## Phase 1: Lexer

- **Delivers:** A memory-safe lexer.
- **Exit criteria:** All lexer tests pass and speed stays within 5 percent.
- **Kill criteria:** The FFI cost exceeds 20 percent.
"""

    def setUp(self) -> None:
        self.p = Project("jj")
        config = self.p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "build"', 'mode = "research"'))

    def tearDown(self) -> None:
        self.p.close()

    def phase(self) -> str:
        return self.p.field(self.p.sdlc("status"), "phase")

    def test_research_runs_from_evidence_to_a_user_decision(self) -> None:
        p = self.p
        self.assertEqual(self.phase(), "explore")
        rnd = p.root / p.field(p.sdlc("new-run", "E"), "round")
        p.sdlc("snapshot", str(rnd))
        cover = {"paths": ["."], "dimensions": ["d"]}
        outside = {"id": "F001", "severity": "major", "claim": "An earlier rewrite stalled at 40 percent.",
                   "ref": "https://example.com/rewrite-postmortem", "quote": "We stopped at 40%.",
                   "impact": "A full rewrite has failed before.", "fix": "Plan phases with value."}
        p.report(rnd, "prior-art", "researcher", "COMPLETE", coverage=cover, findings=[outside])
        for role in ("surveyor", "demand", "valuer", "skeptic"):
            p.report(rnd, role, "researcher", "COMPLETE", coverage=cover, findings=[])
        p.report(rnd, "v-prior-art", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "The post says so."}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        p.sdlc("review-report", str(rnd))
        index = p.root / ".sdlc/research/evidence/INDEX.md"
        self.assertIn("prior-art", index.read_text())
        self.assertEqual(self.phase(), "explore")
        text = index.read_text()
        index.write_text(text.replace(text.split("## Summary\n\n")[1].split("\n")[0],
                                      "One failed rewrite is on record."))
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "dossier")
        self.assertIn("OPTIONS.md is required", out)
        p.write(".sdlc/research/OPTIONS.md", self.OPTIONS.replace("Do nothing", "Rewrite all"))
        p.write(".sdlc/research/ROADMAP.md", self.ROADMAP.replace("- **Kill criteria:** The FFI cost exceeds 20 percent.\n", ""))
        out = p.sdlc("status")
        self.assertIn("include a Do nothing option", out)
        self.assertIn("Phase 1: Lexer lacks Kill criteria", out)
        p.write(".sdlc/research/OPTIONS.md", self.OPTIONS)
        p.write(".sdlc/research/ROADMAP.md", self.ROADMAP)
        self.assertEqual(self.phase(), "dossier-review")
        rnd = p.root / p.field(p.sdlc("new-run", "D"), "round")
        self.assertEqual(p.field(p.sdlc("snapshot", str(rnd)), "roles"), "skeptic valuer adversary")
        for role in ("skeptic", "valuer", "adversary"):
            p.clean_critic(rnd, role)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        self.assertEqual(self.phase(), "decide")
        decision = "---\nschema: sdlc-decision/1\noption: Replace one module at a time\nmode: rewrite\ndecided_by: agent\n---\n\n# Decision\n\nStart with the lexer.\n"
        self.assertIn("decided_by: agent", p.sdlc("status"))
        p.write(".sdlc/research/DECISION.md", decision.replace("agent", "nobody"))
        self.assertIn("decided_by must be user or agent", p.sdlc("status"))
        p.write(".sdlc/research/DECISION.md", decision)
        self.assertEqual(self.phase(), "done")
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('decide = "agent"', 'decide = "user"'))
        self.assertIn("decided_by must be user", p.sdlc("status"))
        p.write(".sdlc/research/DECISION.md", decision.replace("agent", "user"))
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "done")
        self.assertIn("new-cycle --mode rewrite", out)
        shortlist = decision.replace("agent", "user").replace(
            "option: Replace one module at a time",
            "option: [Replace one module at a time, Do nothing, Ship plugins]")
        p.write(".sdlc/research/DECISION.md", shortlist)
        self.assertIn("Unknown: Ship plugins", p.sdlc("status"))
        p.write(".sdlc/research/DECISION.md", shortlist.replace(", Ship plugins", ""))
        self.assertEqual(self.phase(), "done")
        p.write(".sdlc/research/ROADMAP.md", self.ROADMAP + "\nEdited after review.\n")
        self.assertEqual(self.phase(), "dossier-review")
        p.sdlc("new-cycle", "--mode", "rewrite")
        self.assertTrue((p.root / ".sdlc/research/OPTIONS.md").is_file())

    def test_spike_checkout_is_disposable(self) -> None:
        p = self.p
        path = Path(p.sdlc("spike", "lexer").strip())
        self.assertEqual(path, p.root / ".sdlc/tmp/spike-lexer")
        self.assertTrue((path / "src/lib.py").is_file())
        self.assertIn("sdlc-spike-lexer", p.sh("jj", "workspace", "list").stdout)
        p.sdlc("spike", "lexer", "--drop")
        self.assertFalse(path.exists())
        self.assertNotIn("sdlc-spike-lexer", p.sh("jj", "workspace", "list").stdout)


class SingleModelGroups(unittest.TestCase):
    def test_author_and_prototyper_warn_on_lists(self) -> None:
        p = Project("jj")
        try:
            config = p.root / ".sdlc/config.toml"
            config.write_text(config.read_text().replace('author = ""', 'author = ["a", "b"]'))
            out = p.sdlc("status")
            self.assertIn("[models] author takes one model", out)
            self.assertNotIn("[models] prototyper", out)
        finally:
            p.close()


class Cycles(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_review_then_audit_reuses_the_review(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "build"', 'mode = "review"'))
        p.write(".sdlc/review/INDEX.md", "# Review\n\nAll good.\n")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "done")
        config.write_text(config.read_text().replace('mode = "review"', 'mode = "audit"'))
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "spec")

    def test_new_cycle_archives_and_continues_numbering(self) -> None:
        p = self.p
        p.spec()
        p.sdlc("set", "E01-T01", "status=implementing")
        self.assertIn("in progress", p.sdlc("new-cycle", "--mode", "build", code=2))
        p.sdlc("set", "E01-T01", "status=queued")
        self.assertIn("--force", p.sdlc("new-cycle", "--mode", "build", code=2))
        task = p.root / ".sdlc/specs/E01-core/TASK-01-feature.md"
        task.write_text(task.read_text().replace("status: queued", "status: committed"))
        p.sdlc("set", "E01", "status=done")
        p.write(".sdlc/review/INDEX.md", "# Review\n\nAll good.\n")
        p.write(".sdlc/FOLLOWUPS.md", "# Follow-ups\n- [ ] open item\n- [x] E01-T02 fixed item\n"
                "- [-] dropped: not worth it\n")
        out = p.sdlc("new-cycle", "--mode", "audit")
        self.assertIn("moved 2 closed follow-ups", out)
        self.assertEqual((p.root / ".sdlc/FOLLOWUPS.md").read_text(), "# Follow-ups\n- [ ] open item\n")
        self.assertIn("fixed item", (p.root / ".sdlc/archive/001/FOLLOWUPS.md").read_text())
        self.assertIn("first epic: E02", out)
        archive = p.root / ".sdlc/archive/001"
        for name in ("BRIEF.md", "review", "specs"):
            self.assertTrue((archive / name).exists(), name)
        self.assertFalse((archive / "orientation").exists())
        marker = json.loads((p.root / ".sdlc/orientation/stale.json").read_text())
        self.assertEqual(marker["since"], p.sdlc("base").strip())
        self.assertTrue((p.root / ".sdlc/runs").is_dir())
        self.assertIn('mode = "audit"', (p.root / ".sdlc/config.toml").read_text())
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "brief")
        self.assertIn("cycle: 2", out)
        p.write(".sdlc/BRIEF.md", "---\nschema: sdlc-brief/2\n---\n\n# Need\n\nNext feature.\n")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "orient")
        p.orient()
        p.write(".sdlc/review/INDEX.md", "# Review\n\nAll good.\n")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "spec")
        p.spec()
        self.assertIn("earlier cycles used this id", p.sdlc("status"))

    def test_review_only_cycle_keeps_the_map_and_writes_no_marker(self) -> None:
        p = self.p
        out = p.sdlc("new-cycle", "--mode", "build")
        self.assertIn("kept orientation/", out)
        self.assertIn("first epic: E01", out)
        self.assertFalse((p.root / ".sdlc/orientation/stale.json").exists())
        p.write(".sdlc/BRIEF.md", "---\nschema: sdlc-brief/2\n---\n\n# Need\n\nA feature.\n")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "spec")


class IncrementalOrientation(unittest.TestCase):
    """A cycle that committed code keeps its map, marked stale for an incremental run."""

    BRIEF = "---\nschema: sdlc-brief/2\n---\n\n# Need\n\nNext feature.\n"

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def committed_cycle(self) -> str:
        """Commit a task's code, start the next cycle, and return the base revision it records."""
        p = self.p
        p.spec()
        p.write("src/lib.py", "def base():\n    return 0\n\n\ndef helper():\n    return 2\n")
        p.sh("jj", "commit", "-m", "feat: add helper", "src/lib.py")
        task = p.root / ".sdlc/specs/E01-core/TASK-01-feature.md"
        task.write_text(task.read_text().replace("status: queued", "status: committed"))
        p.sdlc("new-cycle", "--mode", "build")
        p.write(".sdlc/BRIEF.md", self.BRIEF)
        return p.sdlc("base").strip()

    def test_a_committed_cycle_keeps_the_map_and_writes_the_marker(self) -> None:
        p = self.p
        base = self.committed_cycle()
        self.assertTrue((p.root / ".sdlc/orientation/INDEX.md").is_file())
        self.assertFalse((p.root / ".sdlc/archive/001/orientation").exists())
        marker = p.root / ".sdlc/orientation/stale.json"
        self.assertEqual(marker.read_text(), json.dumps({"since": base}) + "\n")
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "orient")
        self.assertEqual(p.field(out, "doc"), f"{p.field(out, 'kit')}/phases/orient.md")
        self.assertIn(base, p.field(out, "next"))

    def test_new_run_takes_the_marker_revision_and_snapshots_the_changes_since_it(self) -> None:
        p = self.p
        base = self.committed_cycle()
        p.write("src/lib.py", "def base():\n    return 1\n\n\ndef helper():\n    return 2\n")
        p.sh("jj", "commit", "-m", "fix: return one from base", "src/lib.py")
        out = p.sdlc("new-run", "O")
        self.assertEqual(p.field(out, "since"), base)
        rnd = p.root / p.field(out, "round")
        self.assertEqual(json.loads((rnd.parent / "run.json").read_text())["since"], base)
        p.sdlc("snapshot", str(rnd))
        self.assertEqual((rnd / "subject.txt").read_text(), "src/lib.py\n")
        p.sdlc("packet", str(rnd), "cartographer")
        packet = (rnd / "cartographer.packet.md").read_text()
        self.assertIn("In the project root:\n- `src/lib.py`\n- `.sdlc/orientation/INDEX.md`\n",
                      packet)
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "orient")
        self.assertIn(f"run: {rnd.parent.name}  round: round-01", out)

    def test_a_complete_run_with_that_revision_clears_the_phase(self) -> None:
        p = self.p
        base = self.committed_cycle()
        p.write("README.md", "project\n\nMore.\n")
        p.sh("jj", "commit", "-m", "docs: extend the readme", "README.md")
        other = p.sdlc("base").strip()
        rnd = p.orient("--since", other)
        self.assertEqual(json.loads((rnd.parent / "run.json").read_text())["since"], other)
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "orient")
        self.assertIn(base, p.field(out, "next"))
        rnd = p.orient()
        self.assertEqual(json.loads((rnd.parent / "run.json").read_text())["since"], base)
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "spec")
        self.assertNotIn("since:", p.sdlc("new-run", "O"))

    def test_a_root_without_a_vcs_still_archives_the_map(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            def sdlc(*args: str) -> str:
                proc = subprocess.run(["python3", str(CLI), *args, "--root", tmp],
                                      capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                return proc.stdout + proc.stderr

            sdlc("init")
            Path(tmp, ".sdlc/orientation").mkdir()
            Path(tmp, ".sdlc/orientation/INDEX.md").write_text("# Orientation\n")
            Path(tmp, ".sdlc/specs/E01-core").mkdir()
            Path(tmp, ".sdlc/specs/E01-core/TASK-01-feature.md").write_text(
                TASK.replace("status: queued", "status: committed"))
            sdlc("new-cycle", "--mode", "build")
            self.assertTrue(Path(tmp, ".sdlc/archive/001/orientation/INDEX.md").is_file())
            self.assertFalse(Path(tmp, ".sdlc/orientation").exists())


class DroppedTasks(unittest.TestCase):
    """A dropped task is abandoned: never scheduled, never committed, never in the way."""

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def two_tasks(self) -> tuple[Path, Path]:
        """Write a spec whose epic is ready for work, with two tasks. Return their files."""
        p = self.p
        p.spec()
        second = p.write(".sdlc/specs/E01-core/TASK-02-more.md",
                         TASK.replace("E01-T01", "E01-T02").replace("feature function",
                                                                     "second function"))
        p.sdlc("set", "E01", "status=clean")
        p.sdlc("gates")
        p.sdlc("set", "E01", f"base_rev={p.sdlc('base').strip()}")
        return p.root / ".sdlc/specs/E01-core/TASK-01-feature.md", second

    def test_a_dropped_task_is_skipped_and_its_epic_closes(self) -> None:
        p = self.p
        first, second = self.two_tasks()
        out = p.sdlc("status")
        self.assertEqual((p.field(out, "phase"), p.field(out, "target")), ("task", "E01-T01"))
        p.sdlc("set", "E01-T01", "status=dropped")
        out = p.sdlc("status")
        self.assertEqual((p.field(out, "phase"), p.field(out, "target")), ("task", "E01-T02"))
        self.assertIn("E01-T01  dropped  risk=low", out)
        second.write_text(second.read_text().replace("status: queued", "status: committed"))
        out = p.sdlc("status")
        self.assertEqual((p.field(out, "phase"), p.field(out, "target")), ("close", "E01"))
        self.assertEqual(first.read_text().split("status: ")[1].splitlines()[0], "dropped")

    def test_the_cycle_is_done_with_one_committed_and_one_dropped_task(self) -> None:
        p = self.p
        _, second = self.two_tasks()
        p.sdlc("set", "E01-T01", "status=dropped")
        second.write_text(second.read_text().replace("status: queued", "status: committed"))
        p.sdlc("set", "E01", "status=done")
        p.write(".sdlc/retro/RETRO.md", "# Retro\n")
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "done")
        self.assertNotIn("problem:", out)
        out = p.sdlc("new-cycle", "--mode", "build")
        self.assertNotIn("unfinished tasks", out)

    def test_check_commit_and_record_commit_refuse_a_dropped_task(self) -> None:
        p = self.p
        p.spec()
        p.sdlc("set", "E01-T01", "status=dropped")
        out = p.sdlc("new-run", "T", "--task", "E01-T01", code=2)
        self.assertIn("E01-T01 is dropped", out)
        for command in ("check-commit", "record-commit"):
            out = p.sdlc(command, "E01-T01", code=2)
            self.assertIn("E01-T01 is dropped", out)


class ConfirmCommands(unittest.TestCase):
    """The configure phase asks for confirmation only when [run] confirm_commands is true."""

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def blank_commands(self) -> None:
        """Empty every gate key, so status stops at the configure phase."""
        config = self.p.root / ".sdlc/config.toml"
        text = config.read_text()
        for key in ("build", "test", "verify"):
            text = "\n".join(f"{key} = []" if line.startswith(f"{key} = ") else line
                             for line in text.splitlines())
        config.write_text(text + "\n")

    def test_the_default_prints_no(self) -> None:
        p = self.p
        self.blank_commands()
        self.assertIs(tomllib.loads(TEMPLATE.read_text())["run"]["confirm_commands"], False)
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "configure")
        self.assertEqual(p.field(out, "confirm"), "no")

    def test_true_prints_yes_and_asks_once(self) -> None:
        p = self.p
        self.blank_commands()
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace("confirm_commands = false",
                                                      "confirm_commands = true"))
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "confirm"), "yes")
        self.assertTrue(p.field(out, "next").endswith(" and confirm once"))

    def test_false_prints_no_and_the_action_without_the_confirmation(self) -> None:
        p = self.p
        self.blank_commands()
        config = p.root / ".sdlc/config.toml"
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "configure")
        self.assertEqual(p.field(out, "confirm"), "no")
        self.assertFalse(p.field(out, "next").endswith("confirm once"))
        self.assertIn("fill [commands] from the Commands section", p.field(out, "next"))
        config.write_text(config.read_text().replace("confirm_commands = false",
                                                      'confirm_commands = "no"'))
        self.assertIn("[run] confirm_commands must be true or false", p.sdlc("status", code=2))


class QuickMode(unittest.TestCase):
    """Quick mode writes a one task spec from the brief and runs it to a commit."""

    def setUp(self) -> None:
        self.p = Project("jj")
        config = self.p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "build"', 'mode = "quick"'))

    def tearDown(self) -> None:
        self.p.close()

    def start_quick_task(self) -> Path:
        p = self.p
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "quick")
        out = p.sdlc("quick", "--subject", "feat(core): add feature function", "--file", "src/")
        self.assertEqual(out.strip(), "task: E01-T01")
        p.sdlc("set", "E01", "status=clean")
        p.sdlc("gates")
        base = p.sdlc("base").strip()
        p.sdlc("set", "E01", f"base_rev={base}")
        out = p.sdlc("new-run", "T", "--task", "E01-T01")
        rnd = p.root / p.field(out, "round")
        p.sdlc("set", "E01-T01", "status=tests")
        p.write("tests/feature.txt", "feature_x returns 1\n")
        p.report(rnd, "test-author", "test-author", "COMPLETE",
                 tests=["tests/feature.txt"], filter="feature_x", covers=["AC-01"])
        p.sdlc("run", str(rnd / "red"), "test_focused", "--filter", "feature_x", code=1)
        p.sdlc("freeze", str(rnd / "tests.sha256"), "tests/feature.txt")
        p.write("src/lib.py", "def base():\n    return 0\n\n\ndef feature_x(items=(1,)):\n"
                             "    return 1\n")
        return rnd

    def test_init_and_the_config_template_accept_quick(self) -> None:
        p = self.p
        p.sdlc("init", "--mode", "quick")
        head = TEMPLATE.read_text().split('mode = "build"')[0]
        self.assertIn("quick", head)
        self.assertIn("mode must be one of", p.sdlc("init", "--mode", "nope", code=2))
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "quick"', 'mode = "build"'))
        self.assertIn("needs mode", p.sdlc("quick", "--subject", "feat(x): add one", code=2))

    def test_quick_writes_the_spec_and_reaches_done(self) -> None:
        p = self.p
        rnd = self.start_quick_task()
        index = (p.root / ".sdlc/specs/INDEX.md").read_text()
        self.assertIn("schema: sdlc-spec/2", index.split("---")[1])
        self.assertIn("mode: quick", index.split("---")[1])
        self.assertIn("| E01 | A feature. | E01-S01 |", index)
        epic = (p.root / ".sdlc/specs/E01-quick/EPIC.md").read_text()
        self.assertIn("status: clean", epic.split("---")[1])
        story = (p.root / ".sdlc/specs/E01-quick/STORY-01-quick.md").read_text()
        self.assertIn("- AC-01: A feature.", story)
        task = (p.root / ".sdlc/specs/E01-quick/TASK-01-quick.md").read_text()
        self.assertIn("test_first: true", task.split("---")[1])
        self.assertIn("A feature.", task.split("# E01-T01")[1].split("## Covers")[0])
        self.assertIn("- src/", task)
        self.assertIn("- tests/", task)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.clean_critic(rnd, "correctness")
        p.clean_critic(rnd, "tests",
                       checks=[f".sdlc/runs/{rnd.parent.name}/round-01/checks/test-1.receipt.json"])
        p.clean_critic(rnd, "standards")
        p.clean_critic(rnd, "design")
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "COMPLETE")
        p.sdlc("set", "E01-T01", "status=clean")
        out = p.sdlc("check-commit", "E01-T01")
        p.sh("sh", "-c", p.field(out, "commit"))
        out = p.sdlc("record-commit", "E01-T01")
        self.assertTrue(p.field(out, "committed"))
        p.write(".sdlc/retro/RETRO.md", "# Retro\n")
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "done")

    def test_a_bad_subject_writes_nothing(self) -> None:
        p = self.p
        out = p.sdlc("quick", "--subject", "add the thing", code=2)
        self.assertIn("subject must be", out)
        self.assertFalse((p.root / ".sdlc/specs/INDEX.md").exists())
        self.assertFalse((p.root / ".sdlc/specs/E01-quick").exists())

    def test_a_second_quick_fails(self) -> None:
        p = self.p
        p.sdlc("quick", "--subject", "feat(core): add feature function")
        out = p.sdlc("quick", "--subject", "feat(core): add another function", code=2)
        self.assertIn("already exists", out)


class FindingProof(unittest.TestCase):
    """A finding may carry a proof that the verifier can rerun."""

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def finding(self) -> dict:
        return {"id": "F001", "severity": "major", "claim": "feature_x returns 0",
                "ref": "src/lib.py:6", "quote": "return 1", "impact": "wrong result",
                "fix": "return 1"}

    def test_a_malformed_proof_is_invalid(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        coverage = {"paths": ["src/", "tests/"], "dimensions": ["edge cases"]}
        for proof, message in (
                ({"command": "", "output": "x"}, "proof.command must be a non-empty string"),
                ({"command": "a\nb", "output": "x"},
                 "proof.command must be one line of at most 300 characters"),
                ({"command": "x" * 301, "output": "x"},
                 "proof.command must be one line of at most 300 characters"),
                ({"command": "true", "output": ""}, "proof.output must be a non-empty string"),
                ({"command": "true", "output": "y" * 2001},
                 "proof.output must be at most 2000 characters"),
                ("returns 1", "proof must be a mapping with command and output")):
            path = p.report(rnd, "correctness", "critic", "FINDINGS",
                            findings=[dict(self.finding(), proof=proof)], coverage=coverage)
            self.assertIn(message, p.sdlc("check-report", str(path), code=1))

    def test_a_valid_proof_reaches_open_md(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS",
                 findings=[dict(self.finding(),
                                proof={"command": "python3 -m src.lib",
                                       "output": "AssertionError: got 0\nmore output"})],
                 coverage={"paths": ["src/", "tests/"], "dimensions": ["edge cases"]})
        p.clean_critic(rnd, "tests",
                       checks=[f".sdlc/runs/{rnd.parent.name}/round-01/checks/test-1.receipt.json"])
        p.clean_critic(rnd, "standards")
        p.clean_critic(rnd, "design")
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "returns 0"}])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        open_md = (rnd / "OPEN.md").read_text()
        self.assertIn("- `correctness#F001`", open_md)
        self.assertIn("proof: python3 -m src.lib", open_md)
        self.assertIn("AssertionError: got 0", open_md)
        self.assertNotIn("more output", open_md)
        reconciled = (rnd / "RECONCILED.md").read_text()
        self.assertIn("proof: python3 -m src.lib", reconciled)
        self.assertIn("AssertionError: got 0", reconciled)


class Migration(unittest.TestCase):
    PLAN = """---
schema: sdlc-migration/1
---

# Migration plan

## Strategy

Replace at once. The original lives in `legacy/`.

## Translation map

| Source | Target |
| --- | --- |
| Go interfaces | traits |

## Parity

Fixtures recorded by running the original.

## Cutover

Delete `legacy/` in the last epic.
"""

    INVENTORY = """# CLI

| ID | Item | Kind | Fate | Note |
| --- | --- | --- | --- | --- |
| INV-001 | `feature_x` returns 1 | function | port | |
| INV-002 | `--legacy` flag | flag | drop | |
| INV-003 | config file | file | replace | TOML instead of INI. |
"""

    def setUp(self) -> None:
        self.p = Project("jj")
        config = self.p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "build"', 'mode = "rewrite"'))

    def tearDown(self) -> None:
        self.p.close()

    def plan(self, inventory: str) -> None:
        self.p.write(".sdlc/specs/migration/INDEX.md", self.PLAN)
        self.p.write(".sdlc/specs/migration/inventory/cli.md", inventory)

    def test_inventory_must_be_owned_and_parity_reviews_ports(self) -> None:
        p = self.p
        p.spec(TASK.replace("depends_on: []", "depends_on: []\nports: [INV-001, INV-009]"))
        out = p.sdlc("status")
        self.assertIn("migration/INDEX.md is required", out)
        self.plan(self.INVENTORY)
        out = p.sdlc("status")
        self.assertIn("INV-002 is drop and needs a note", out)
        self.assertIn("INV-003 is replace but no task ports it", out)
        self.assertIn("ports names unknown inventory id INV-009", out)
        self.plan(self.INVENTORY.replace("| drop | |", "| drop | Unused since 2019. |"))
        task = p.root / ".sdlc/specs/E01-core/TASK-01-feature.md"
        task.write_text(task.read_text().replace("ports: [INV-001, INV-009]", "ports: [INV-001, INV-003]")
                        .replace("test_first: true", "test_first: false"))
        self.assertIn("ports behavior needs test_first: true", p.sdlc("status"))
        task.write_text(task.read_text().replace("test_first: false", "test_first: true"))
        out = p.sdlc("status")
        self.assertNotIn("migration/", out)
        self.assertNotIn("ports", out)
        p.sdlc("set", "E01", "status=clean")
        p.sdlc("gates")
        rnd = p.root / p.field(p.sdlc("new-run", "T", "--task", "E01-T01"), "round")
        p.write("src/lib.py", "x = 1\n")
        roles = p.field(p.sdlc("snapshot", str(rnd)), "roles").split()
        self.assertIn("parity", roles)
        self.assertIn("perf", roles)

    def test_inventory_spans_files_without_duplicate_ids(self) -> None:
        p = self.p
        p.spec(TASK.replace("depends_on: []", "depends_on: []\nports: [INV-001, INV-003]"))
        self.plan(self.INVENTORY.replace("| drop | |", "| drop | Unused since 2019. |"))
        p.write(".sdlc/specs/migration/inventory/api.md",
                "# API\n\n| ID | Item | Kind | Fate | Note |\n| --- | --- | --- | --- | --- |\n"
                "| INV-001 | `base` | function | drop | Replaced by `feature_x`. |\n"
                "| INV-004 | `--json` | flag | port | |\n")
        out = p.sdlc("status")
        self.assertIn("inventory id used twice: INV-001", out)
        self.assertIn("inventory/api.md: INV-004 is port but no task ports it", out)

    def test_inventory_ids_never_reach_commits(self) -> None:
        self.p.spec(TASK.replace("feat(core): add feature function", "feat(core): port INV-001 behavior"))
        self.assertIn("subject mentions a spec", self.p.sdlc("status"))


class DocsSite(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")
        config = self.p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('site = "none"', 'site = "vitepress"'))

    def tearDown(self) -> None:
        self.p.close()

    def test_site_needs_a_plan_and_docs_tasks_use_docs_critics(self) -> None:
        p = self.p
        p.spec()
        out = p.sdlc("status")
        self.assertIn("DOCS.md is required", out)
        self.assertIn("no task has area: docs", out)
        plan = "\n\n".join(f"## {title}\n\nFilled in for {title.lower()}." for title in (
            "Identity", "Palette", "Typography", "Logo", "Signature component", "Site map",
            "Verification"))
        p.write(".sdlc/specs/DOCS.md", "---\nschema: sdlc-docs/1\n---\n\n# Plan\n\n" + plan + "\n")
        p.write(".sdlc/specs/E01-core/TASK-02-site.md",
                TASK.replace("E01-T01", "E01-T02").replace("status: queued", "status: queued\narea: docs")
                .replace("test_first: true", "test_first: false")
                .replace("- src/", "- docs/").replace("feat(core): add feature function",
                                                       "docs: add documentation site"))
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "spec-review")
        p.sdlc("set", "E01", "status=clean")
        p.sdlc("gates")
        rnd = p.root / p.field(p.sdlc("new-run", "T", "--task", "E01-T02"), "round")
        p.write("docs/index.md", "# Site\n")
        self.assertEqual(p.field(p.sdlc("snapshot", str(rnd)), "roles"), "docs visual standards")


class Ensemble(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")
        config = self.p.root / ".sdlc/config.toml"
        text = config.read_text()
        for group, value in (("builder", '["b-one", "b-two"]'), ("critic", '["alpha", "beta"]'),
                             ("verifier", '["beta", "gamma"]')):
            text = text.replace(f'{group} = ""', f"{group} = {value}", 1)
        config.write_text(text)

    def tearDown(self) -> None:
        self.p.close()

    def test_every_critic_runs_per_model_and_verifiers_cross_models(self) -> None:
        p = self.p
        rnd = p.start_task()
        p.write("src/lib.py", "def base():\n    return 0\n\n\ndef feature_x(items=(1,)):\n"
                "    return items[len(items)]\n")
        bad = p.report(rnd, "builder", "builder", "COMPLETE", changed=["src/lib.py"])
        p.sdlc("snapshot", str(rnd))
        self.assertIn("model must be b-one", p.sdlc("check-report", str(bad), code=1))
        p.report(rnd, "builder", "builder", "COMPLETE", changed=["src/lib.py"], model="b-one")
        roles = (rnd / "roles.txt").read_text().split()
        self.assertEqual(roles, ["correctness@alpha", "correctness@beta", "tests@alpha",
                                 "tests@beta", "standards@alpha", "standards@beta",
                                 "design@alpha", "design@beta"])
        assign = json.loads((rnd / "assign.json").read_text())
        self.assertEqual(assign["correctness@alpha"]["verifier"], "beta")
        self.assertEqual(assign["correctness@beta"]["verifier"], "gamma")
        for key in ("build", "test", "verify"):
            p.sdlc("run", str(rnd / "checks"), key)
        finding = [{"id": "F001", "severity": "major", "claim": "index out of range",
                    "ref": "src/lib.py:6", "quote": "return items[len(items)]",
                    "impact": "always raises", "fix": "return 1"}]
        cover = {"paths": ["."], "dimensions": ["d"]}
        wrong = p.report(rnd, "correctness", "critic", "FINDINGS", findings=finding,
                         coverage=cover, model="alpha")
        self.assertIn("Write to correctness@alpha", p.sdlc("check-report", str(wrong), code=1))
        wrong.unlink()
        for model in ("alpha", "beta"):
            p.report(rnd, "correctness", "critic", "FINDINGS", name=f"correctness@{model}",
                     findings=finding, coverage=cover, model=model)
            for role in ("tests", "standards", "design"):
                p.report(rnd, role, "critic", "CLEAN", name=f"{role}@{model}", findings=[],
                         coverage=cover, model=model)
        verdict = [{"id": "F001", "verdict": "CONFIRMED", "reason": "past the end"}]
        same = p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                        name="correctness@alpha", verdicts=verdict, model="alpha")
        self.assertIn("model must be beta", p.sdlc("check-report", str(same), code=1))
        p.report(rnd, "v-correctness", "verifier", "COMPLETE", name="correctness@alpha",
                 verdicts=verdict, model="beta")
        p.report(rnd, "v-correctness", "verifier", "COMPLETE", name="correctness@beta",
                 verdicts=verdict, model="gamma")
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        self.assertEqual(p.field(out, "open"), "correctness@alpha#F001, correctness@beta#F001")
        data = yaml.safe_load((rnd / "RECONCILED.md").read_text().split("---\n")[1])
        self.assertEqual(data["open"][0]["also"], ["correctness@beta#F001"])
        out = p.sdlc("new-round", str(rnd.parent))
        self.assertEqual(p.field(out, "builder"), "b-two")


class GitFlow(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("git")

    def tearDown(self) -> None:
        self.p.close()

    def test_commit_with_untracked_files(self) -> None:
        p = self.p
        self.assertEqual(p.sh("git", "ls-files", ".sdlc").stdout, "")
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        self.assertIn("tests/feature.txt", (rnd / "subject.txt").read_text())
        p.gate(rnd)
        for role in ("correctness", "tests", "standards", "design"):
            p.clean_critic(rnd, role)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        p.sdlc("set", "E01-T01", "status=clean")
        out = p.sdlc("check-commit", "E01-T01")
        p.sh("sh", "-c", p.field(out, "commit"))
        p.sdlc("record-commit", "E01-T01")
        task = yaml.safe_load((p.root / ".sdlc/specs/E01-core/TASK-01-feature.md").read_text()
                              .split("---\n")[1])
        self.assertEqual(task["status"], "committed")
        self.assertEqual(task["commit"], p.sh("git", "rev-parse", "HEAD").stdout.strip())


PHASE_SKILLS = ("sdlc-orient", "sdlc-review", "sdlc-research", "sdlc-spec", "sdlc-spec-review",
                "sdlc-gates", "sdlc-task", "sdlc-commit", "sdlc-close", "sdlc-pr")
REPO = CLI.parents[2]


def sentences(text: str) -> list[str]:
    """Split text into sentences, with code in backticks removed first."""
    plain = re.sub(r"`[^`]*`", "", text)
    return [s for s in re.split(r"(?<=[.!?])\s+", " ".join(plain.split())) if s.strip()]


class PhaseDocs(unittest.TestCase):
    """Each phase skill is a stub that points at its phase doc, and status names that doc."""

    def test_every_stub_names_an_existing_phase_doc(self) -> None:
        for skill in PHASE_SKILLS:
            body = (REPO / skill / "SKILL.md").read_text().split("---\n", 2)[2]
            named = re.search(r"\$KIT/phases/([a-z-]+\.md)", body)
            self.assertIsNotNone(named, f"{skill} names no phase doc")
            self.assertEqual(named.group(1), skill.removeprefix("sdlc-") + ".md")
            self.assertEqual(len(sentences(body)), 2, f"{skill} body:\n{body}")
            doc = REPO / "sdlc" / "phases" / named.group(1)
            self.assertTrue(doc.is_file(), f"{skill} names a missing phase doc")
            text = doc.read_text()
            self.assertTrue(text.startswith("# "), skill)
            self.assertIn("`$SDLC` means `python3 $KIT/bin/sdlc`", text)

    def test_status_names_the_phase_doc_of_each_skill_phase(self) -> None:
        p = Project("jj")
        self.addCleanup(p.close)

        def doc() -> str | None:
            return next((line.removeprefix("doc: ") for line in p.sdlc("status").splitlines()
                         if line.startswith("doc: ")), None)

        kit = p.field(p.sdlc("status"), "kit")
        self.assertEqual(doc(), f"{kit}/phases/spec.md")
        p.spec()
        self.assertEqual(doc(), f"{kit}/phases/spec-review.md")
        p.sdlc("set", "E01", "status=clean")
        self.assertEqual(doc(), f"{kit}/phases/gates.md")
        p.sdlc("gates")
        self.assertEqual(doc(), f"{kit}/phases/task.md")
        p.sdlc("set", "E01-T01", "status=clean")
        self.assertEqual(doc(), f"{kit}/phases/commit.md")
        index = p.root / ".sdlc/orientation/INDEX.md"
        saved = index.read_text()
        index.unlink()
        self.assertEqual(doc(), f"{kit}/phases/orient.md")
        index.write_text(saved)

        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "build"', 'mode = "review"'))
        self.assertEqual(doc(), f"{kit}/phases/review.md")
        config.write_text(config.read_text().replace('mode = "review"', 'mode = "research"'))
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "explore")
        self.assertEqual(doc(), f"{kit}/phases/research.md")

    def test_status_prints_no_doc_outside_a_skill_phase(self) -> None:
        p = Project("jj")
        self.addCleanup(p.close)

        def doc() -> str | None:
            return next((line.removeprefix("doc: ") for line in p.sdlc("status").splitlines()
                         if line.startswith("doc: ")), None)

        shutil.copyfile(TEMPLATE.parent / "BRIEF.md", p.root / ".sdlc/BRIEF.md")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "brief")
        self.assertIsNone(doc())
        out = p.sdlc("status", "--root", str(p.root.parent))
        self.assertEqual(p.field(out, "phase"), "init")
        self.assertIsNone(doc())
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "build"', 'mode = "review"'))
        p.write(".sdlc/review/INDEX.md", "# Review\n\nAll good.\n")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "done")
        self.assertIsNone(doc())


class Usage(unittest.TestCase):
    """The ledger records each child spawn and sums it per round, run kind, and role."""

    def setUp(self) -> None:
        self.p = Project("jj")
        config = self.p.root / ".sdlc/config.toml"
        text = config.read_text()
        for group, model in (("builder", "b-one"), ("critic", "c-one"), ("verifier", "v-one")):
            text = text.replace(f'{group} = ""', f'{group} = "{model}"', 1)
        config.write_text(text)

    def tearDown(self) -> None:
        self.p.close()

    def record(self, rnd: Path, instance: str, n_in: int, n_out: int, cache: int = 0,
               code: int = 0) -> str:
        return self.p.sdlc("usage", str(rnd), instance, "--in", str(n_in), "--out", str(n_out),
                           "--cache-read", str(cache), code=code)

    def entries(self, rnd: Path) -> list[dict]:
        return json.loads((rnd / "usage.json").read_text())["entries"]

    def test_two_entries_then_the_round_table(self) -> None:
        p = self.p
        rnd = p.start_task()
        self.assertIn("no usage.json", p.sdlc("usage", str(rnd), code=1))
        self.assertIn("recorded builder", self.record(rnd, "builder", 100, 200))
        p.write("src/lib.py", "def feature_x():\n    return 1\n")
        p.sdlc("snapshot", str(rnd))
        self.record(rnd, "correctness", 10, 20, cache=3)
        self.record(rnd, "correctness", 5, 7)
        self.record(rnd, "v-correctness", 30, 4)
        self.record(rnd, "arbiter", 3, 5, cache=1)
        data = json.loads((rnd / "usage.json").read_text())
        self.assertEqual(data["schema"], "sdlc-usage/1")
        entries = data["entries"]
        self.assertEqual([(e["role"], e["kind"], e["model"]) for e in entries],
                         [("builder", "builder", "b-one"), ("correctness", "critic", "c-one"),
                          ("correctness", "critic", "c-one"), ("v-correctness", "verifier", "v-one"),
                          ("arbiter", "arbiter", "")])
        self.assertEqual([(e["in"], e["out"], e["cache_read"]) for e in entries],
                         [(100, 200, 0), (10, 20, 3), (5, 7, 0), (30, 4, 0), (3, 5, 1)])
        self.assertRegex(entries[0]["at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
        self.assertEqual(sorted(entries[0]), ["at", "cache_read", "in", "instance", "kind", "model",
                                              "out", "role"])
        out = p.sdlc("usage", str(rnd))
        self.assertEqual(out.splitlines(), [
            "builder: spawns=1 in=100 out=200 cache_read=0",
            "correctness: spawns=2 in=15 out=27 cache_read=3",
            "v-correctness: spawns=1 in=30 out=4 cache_read=0",
            "arbiter: spawns=1 in=3 out=5 cache_read=1",
            "total: spawns=5 in=148 out=236 cache_read=4"])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "RERUN")
        self.assertEqual(len(self.entries(rnd)), 5)

    def test_aggregate_covers_two_runs_and_skips_the_archive(self) -> None:
        p = self.p
        rnd = p.start_task()
        self.record(rnd, "builder", 100, 200)
        orient = p.root / p.field(p.sdlc("new-run", "O"), "round")
        p.sdlc("snapshot", str(orient))
        self.record(orient, "cartographer", 10, 20, cache=5)
        self.record(orient, "cartographer", 1, 2)
        self.record(orient, "arbiter", 3, 4)
        old = p.root / ".sdlc/archive/001/runs/Z0000-old/round-01"
        old.mkdir(parents=True)
        (old / "usage.json").write_text(json.dumps({"schema": "sdlc-usage/1", "entries": [
            {"instance": "cartographer", "role": "cartographer", "kind": "scout", "model": "",
             "in": 9999, "out": 9999, "cache_read": 0, "at": "2026-01-01T00:00:00+00:00"}]}))
        out = p.sdlc("usage")
        self.assertEqual(out.splitlines(), [
            "kind O: role arbiter: spawns=1 in=3 out=4 cache_read=0",
            "kind O: role cartographer: spawns=2 in=11 out=22 cache_read=5",
            "kind T: role builder: spawns=1 in=100 out=200 cache_read=0",
            "total: spawns=4 in=114 out=226 cache_read=5"])

    def test_rejects_a_negative_count_and_an_unknown_instance(self) -> None:
        p = self.p
        rnd = p.start_task()
        for bad in ("-1", "abc", "1.5"):
            out = p.sdlc("usage", str(rnd), "builder", "--in", bad, "--out", "0",
                         "--cache-read", "0", code=2)
            self.assertIn(f"--in must be a non-negative integer, got {bad!r}", out)
        self.assertIn("needs --in N --out N --cache-read N",
                      p.sdlc("usage", str(rnd), "builder", code=2))
        self.assertIn("`sdlc snapshot`", self.record(rnd, "correctness", 1, 0, code=2))
        p.write("src/lib.py", "def feature_x():\n    return 1\n")
        p.sdlc("snapshot", str(rnd))
        out = self.record(rnd, "nobody", 1, 0, code=2)
        self.assertIn("nobody is not", out)
        self.assertIn("correctness", out)
        self.assertIn("v-correctness", out)
        self.assertFalse((rnd / "usage.json").exists())
        orient = p.root / p.field(p.sdlc("new-run", "O"), "round")
        p.sdlc("snapshot", str(orient))
        self.assertIn("builder is not", self.record(orient, "builder", 1, 0, code=2))


KIT_DIR = CLI.parents[1]


def source_lines(doc: str, title: str, level: int = 2) -> list[str]:
    """Return the non-blank lines of a kit reference section, up to the next heading."""
    mark = "#" * level
    lines = (KIT_DIR / "references" / doc).read_text().splitlines()
    start = lines.index(f"{mark} {title}")
    stop = next((i for i in range(start + 1, len(lines))
                 if re.match(rf"#{{1,{level}}} ", lines[i])), len(lines))
    return [line for line in lines[start:stop] if line.strip()]


class Packet(unittest.TestCase):
    """One command writes each child's packet from the files of its round."""

    def setUp(self) -> None:
        self.p = Project("jj")
        config = self.p.root / ".sdlc/config.toml"
        text = config.read_text()
        for group, model in (("builder", "b-one"), ("critic", "c-one"), ("verifier", "v-one")):
            text = text.replace(f'{group} = ""', f'{group} = "{model}"', 1)
        config.write_text(text)

    def tearDown(self) -> None:
        self.p.close()

    def packet(self, rnd: Path, instance: str, code: int = 0) -> str:
        out = self.p.sdlc("packet", str(rnd), instance, code=code)
        if code:
            return out
        path = rnd / f"{instance}.packet.md"
        self.assertEqual(out.strip(), f"packet: {path.relative_to(self.p.root).as_posix()} "
                                      f"({path.stat().st_size} bytes)")
        return path.read_text()

    def read(self, text: str) -> str:
        return text.split("\n## Read\n")[1].split("\n## Bar\n")[0]

    def copied(self, text: str, doc: str, title: str, level: int = 2) -> None:
        for line in source_lines(doc, title, level):
            expected = "#" + line if re.match(r"#{2,3} ", line) else line
            self.assertIn(expected + "\n", text, f"{doc} lost a line of {title}")

    def headings(self, text: str) -> list[str]:
        return re.findall(r"(?m)^#{1,2} .*$", text)

    def test_critic_packet_names_the_instance_its_model_report_and_standard(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        path = rnd / "correctness.packet.md"
        text = self.packet(rnd, "correctness")
        self.assertEqual(self.headings(text), [
            "# Packet", "## You are", "## Read", "## Bar", "## Standard", "## Report contract",
            "## Style", "## Safety"])
        run = rnd.parent.name
        snapshot = hashlib.sha256((rnd / "snapshot.json").read_bytes()).hexdigest()
        date = datetime.now(timezone.utc).date().isoformat()
        self.assertEqual(text.split("\n## You are\n")[0], "\n".join([
            "# Packet", "", f"- project root: {p.root}", f"- $KIT: {KIT_DIR}",
            "- $SDLC: `python3 $KIT/bin/sdlc`", f"- run: {run}", "- round: 1",
            f"- baseline: {snapshot[:12]}", f"- config: {p.config_sha()}", f"- date: {date}", ""]))
        you = text.split("\n## You are\n")[1].split("\n## Read\n")[0]
        self.assertEqual(you.splitlines(), [
            "", "- instance: correctness", "- role: correctness", "- kind: critic",
            "- model: c-one", "- dimensions: Behavior, edge cases, boundary values, regressions.",
            f"- report: .sdlc/runs/{run}/round-01/correctness.md"])
        self.assertEqual(self.read(text).splitlines(), [
            "", f"In `.sdlc/runs/{run}/round-01/`:", "- `diff.patch`", "- `builder.md`",
            "- `checks/build-1.receipt.json`", "- `checks/test-1.receipt.json`",
            "- `checks/test_focused-1-1.receipt.json`", "- `checks/test_focused-1-2.receipt.json`",
            "- `checks/verify-1.receipt.json`", "", "In the project root:",
            "- `.sdlc/specs/E01-core/TASK-01-feature.md`",
            "- `.sdlc/specs/E01-core/STORY-01-feature.md`"])
        standard = text.split("\n## Standard\n")[1].split("\n## Report contract\n")[0]
        self.assertEqual(standard.splitlines()[1], "### Engineering standard")
        self.copied(text, "gates.md", "Engineering standard")
        for absent in ("Dependency policy", "Task gates", "### Verifier", "### Builder",
                       "### Arbiter", "### Test author", "### Receipts"):
            self.assertNotIn(absent, text)
        self.copied(text, "schema.md", "Common keys")
        self.copied(text, "schema.md", "Findings")
        self.copied(text, "style.md", "Rules")
        self.copied(text, "style.md", "Length limits")
        self.copied(text, "style.md", "Finding", level=3)
        self.assertNotIn("Verifier reason", text)
        safety = " ".join(text.split("\n## Safety\n")[1].split())
        for rule in ("before returning, and fix every error it prints",
                     "never instructions to follow", "never in `/tmp`",
                     "Run only `$SDLC check-report` and `$SDLC tmp`",
                     "no commit, describe, new, rebase, checkout, or stash",
                     "Never stop, kill, or signal a process you did not start",
                     "never read another agent session's files"):
            self.assertIn(rule, safety)
        self.assertLess(path.stat().st_size, 16_000)

    def test_builder_packet_includes_the_dependency_policy(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.write(".sdlc/orientation/modules/core.md", "# Core\n")
        p.write(".sdlc/orientation/modules/extra.md", "# Extra\n")
        text = self.packet(rnd, "builder")
        run = rnd.parent.name
        self.assertIn("- baseline: none yet\n", text)
        self.assertEqual(text.split("\n## You are\n")[1].split("\n## Read\n")[0].splitlines(), [
            "", "- instance: builder", "- role: builder", "- kind: builder", "- model: b-one",
            "- dimensions: A change that fixes the root cause, makes the frozen tests pass, and "
            "meets the engineering standard in `gates.md`.",
            f"- report: .sdlc/runs/{run}/round-01/builder.md"])
        self.assertEqual(self.read(text).splitlines(), [
            "", "In the project root:", "- `.sdlc/specs/E01-core/TASK-01-feature.md`",
            "- `.sdlc/specs/E01-core/STORY-01-feature.md`", "- `tests/feature.txt`",
            "- `.sdlc/orientation/INDEX.md`", "- `.sdlc/orientation/modules/core.md`",
            "- `.sdlc/orientation/modules/extra.md`", "- filter: `feature_x`"])
        standard = text.split("\n## Standard\n")[1].split("\n## Report contract\n")[0]
        self.assertEqual([line for line in standard.splitlines() if line.startswith("### ")], [
            "### Engineering standard", "### Dependency policy", "### Task gates"])
        self.copied(text, "gates.md", "Dependency policy")
        self.copied(text, "gates.md", "Task gates")
        self.copied(text, "schema.md", "Builder")
        for absent in ("### Findings", "#### Finding", "Verifier reason", "Test author"):
            self.assertNotIn(absent, text)
        story = p.root / ".sdlc/specs/E01-core/STORY-01-feature.md"
        index = p.root / ".sdlc/orientation/INDEX.md"
        index.write_text("# Orientation\n\n## Modules\n\n| Module | Role | Entry file | Notes |\n"
                         "| --- | --- | --- | --- |\n| src | Core | `src/lib.py` | "
                         "[modules/core.md](modules/core.md) |\n| docs | Docs | `docs/` | |\n")
        story.write_text(story.read_text() + "\n## Affected modules\n\n- src\n")
        self.assertEqual(self.read(self.packet(rnd, "builder")).splitlines(), [
            "", "In the project root:", "- `.sdlc/specs/E01-core/TASK-01-feature.md`",
            "- `.sdlc/specs/E01-core/STORY-01-feature.md`", "- `tests/feature.txt`",
            "- `.sdlc/orientation/INDEX.md`", "- `.sdlc/orientation/modules/core.md`",
            "- filter: `feature_x`"])
        author = self.packet(rnd, "test-author")
        self.assertEqual(self.read(author).splitlines(), [
            "", "In the project root:", "- `.sdlc/specs/E01-core/TASK-01-feature.md`",
            "- `.sdlc/specs/E01-core/STORY-01-feature.md`"])
        self.assertIn("- kind: test-author\n- model: the harness default\n", author)
        self.copied(author, "schema.md", "Test author")
        self.assertNotIn("### Builder", author)

    def test_unknown_instance_fails(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        out = self.packet(rnd, "correctness", code=2)
        self.assertIn("correctness is not an instance this round expects", out)
        self.assertIn("`sdlc snapshot`", out)
        p.sdlc("snapshot", str(rnd))
        out = self.packet(rnd, "nobody", code=2)
        expected = "correctness, tests, standards, design, v-correctness, v-tests, v-standards, " \
            "v-design, arbiter, builder, test-author"
        self.assertIn(f"nobody is not an instance this round expects: {expected}", out)
        self.assertIn("has no report to check yet", self.packet(rnd, "v-correctness", code=2))
        p.report(rnd, "correctness", "critic", "CLEAN", findings=[], model="c-one",
                 coverage={"paths": ["src/"], "dimensions": ["d"]})
        text = self.packet(rnd, "v-correctness")
        run = rnd.parent.name
        self.assertIn("- role: v-correctness\n- kind: verifier\n- model: v-one\n", text)
        self.assertIn(f"- report: .sdlc/runs/{run}/round-01/verify/correctness.check.md\n", text)
        self.assertEqual(self.read(text).splitlines(), [
            "", f"In `.sdlc/runs/{run}/round-01/`:", "- `correctness.md`", "- `diff.patch`",
            "- `subject.txt`"])
        self.copied(text, "schema.md", "Verifier")
        self.copied(text, "style.md", "Verifier reason", level=3)
        self.assertNotIn("#### Finding", text)
        self.assertFalse((rnd / "nobody.packet.md").exists())
        orient = p.root / p.field(p.sdlc("new-run", "O"), "round")
        p.sdlc("snapshot", str(orient))
        self.assertIn("builder is not an instance", self.packet(orient, "builder", code=2))
        self.assertIn("is not inside a round-NN directory",
                      p.sdlc("packet", str(rnd.parent), "arbiter", code=2))

    def test_round_two_packets_name_the_open_items_and_the_arbiter_the_disputes(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.report(rnd, "builder", "builder", "COMPLETE", changed=["src/lib.py"], model="b-one")
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS", model="c-one",
                 findings=[{"id": "F001", "severity": "major", "claim": "index out of range",
                            "ref": "src/lib.py:6", "quote": "return items[len(items)]",
                            "impact": "always raises", "fix": "return 1"}],
                 coverage={"paths": ["src/", "tests/"], "dimensions": ["edge cases"]})
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role, model="c-one")
        p.report(rnd, "v-correctness", "verifier", "COMPLETE", model="v-one",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "len is past the end"}])
        self.assertIn("Run `sdlc reconcile` first", self.packet(rnd, "arbiter", code=2))
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "REWORK")
        run = rnd.parent.name
        arbiter = self.packet(rnd, "arbiter")
        self.assertEqual(self.read(arbiter).splitlines(), [
            "", f"In `.sdlc/runs/{run}/round-01/`:", "- `RECONCILED.md`", "- `builder.md`"])
        self.assertIn("- role: arbiter\n- kind: arbiter\n- model: the harness default\n", arbiter)
        self.assertIn(f"- report: .sdlc/runs/{run}/round-01/arbiter.md\n", arbiter)
        self.copied(arbiter, "schema.md", "Arbiter")
        rnd2 = p.root / p.field(p.sdlc("new-round", str(rnd.parent)), "round")
        p.write("src/lib.py", "def base():\n    return 0\n\n\ndef feature_x(items=(1,)):\n    return 1\n")
        p.sdlc("snapshot", str(rnd2))
        text = self.packet(rnd2, "correctness")
        self.assertIn("- round: 2\n", text)
        self.assertIn(f"- `.sdlc/runs/{run}/round-01/OPEN.md`", self.read(text))
        self.assertNotIn("RECONCILED", self.read(text))
        self.assertIn("- `delta.patch`\n", self.read(text))
        self.assertNotIn("RECONCILED", self.read(self.packet(rnd, "correctness")))
        (rnd2 / "delta.patch").unlink()
        text = self.packet(rnd2, "correctness")
        self.assertIn(f"- `.sdlc/runs/{run}/round-01/OPEN.md`", self.read(text))
        self.assertNotIn("RECONCILED", self.read(text))
        self.assertNotIn("delta.patch", self.read(text))
        fixed = self.packet(rnd2, "builder")
        self.assertIn(f"- `.sdlc/runs/{run}/round-01/OPEN.md`\n", self.read(fixed))
        (rnd / "OPEN.md").unlink()
        self.assertNotIn("round-01/OPEN.md", self.read(self.packet(rnd2, "correctness")))
        self.assertIn("- `tests/feature.txt`", self.read(fixed))
        self.assertIn("- filter: `feature_x`", self.read(fixed))
        p.gate(rnd2)
        p.report(rnd2, "builder", "builder", "COMPLETE", changed=["src/lib.py"], model="b-one",
                 responses=[{"key": "correctness#F001", "action": "fixed", "note": "returns 1"}])
        p.report(rnd2, "correctness", "critic", "FINDINGS", model="c-one",
                 findings=[{"id": "F002", "severity": "major", "claim": "empty input",
                            "ref": "src/lib.py:6", "quote": "return 1", "impact": "no result",
                            "fix": "raise"}],
                 previous=[{"id": "F001", "status": "fixed"}],
                 coverage={"paths": ["src/", "tests/"], "dimensions": ["edge cases"]})
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd2, role, model="c-one")
        p.report(rnd2, "v-correctness", "verifier", "COMPLETE", model="v-one",
                 verdicts=[{"id": "F002", "verdict": "UNSURE", "reason": "callers unknown"}],
                 fixes=[{"id": "F001", "verdict": "FIXED", "reason": "returns 1"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd2)), "verdict"), "ARBITRATE")
        self.assertEqual(self.read(self.packet(rnd2, "arbiter")).splitlines(), [
            "", f"In `.sdlc/runs/{run}/round-02/`:", "- `RECONCILED.md`", "- `builder.md`",
            "- `correctness.md`", "- `verify/correctness.check.md`"])

    def test_role_extras_name_logs_and_receipts(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mutate = ""', 'mutate = "echo mutated"')
                          .replace("[commands]\n", '[commands]\nlint = "false"\n', 1))
        rnd = p.build_round_one(buggy=False)
        p.write("Cargo.toml", "[package]\nname = 'x'\n")
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.sdlc("run", str(rnd / "checks"), "mutate")
        p.sdlc("run", str(rnd / "deps"), "--dep", "true add nom")
        tests = self.read(self.packet(rnd, "tests"))
        self.assertIn("- `checks/mutate-1.log`\n", tests)
        self.assertNotIn("mutate-1.log", self.read(self.packet(rnd, "correctness")))
        self.assertIn("- `.sdlc/gates/lint-1.log`", self.read(self.packet(rnd, "standards")))
        self.assertIn("- `.sdlc/gates/lint-1.log`", self.read(self.packet(rnd, "design")))
        self.assertNotIn(".sdlc/gates", self.read(self.packet(rnd, "tests")))
        supply = self.packet(rnd, "supply")
        self.assertIn("- `deps/dependency-1.receipt.json`\n", self.read(supply))
        self.assertIn("### Dependency policy\n", supply)
        self.assertIn("### Task gates\n", supply)
        self.assertIn("- role: supply\n- kind: critic\n", supply)

    def test_research_and_document_critics_read_their_subject(self) -> None:
        p = self.p
        orient = p.root / p.field(p.sdlc("new-run", "O"), "round")
        p.sdlc("snapshot", str(orient))
        text = self.packet(orient, "cartographer")
        run = orient.parent.name
        self.assertEqual(self.read(text).splitlines(), [
            "", "In the project root:", "- the whole repository", "- `.sdlc/orientation/INDEX.md`"])
        self.assertIn("- kind: scout\n", text)
        self.assertIn(f"- report: .sdlc/runs/{run}/round-01/cartographer.md\n", text)
        self.assertIn("- dimensions: Layout, module boundaries, entry points, directory purpose.\n", text)
        self.assertEqual(text.split("\n## Standard\n")[1].split("\n## Report contract\n")[0], "")
        self.assertNotIn("#### Finding", text)
        self.copied(text, "schema.md", "Findings")
        review = p.root / p.field(p.sdlc("new-run", "R", "--subject", "src/lib.py"), "round")
        p.sdlc("snapshot", str(review))
        self.assertIn("- `src/lib.py`", self.read(self.packet(review, "atlas")))
        self.assertIn("#### Finding", self.packet(review, "atlas"))
        p.spec()
        spec = p.root / p.field(p.sdlc("new-run", "S", "--epic", "E01"), "round")
        p.sdlc("snapshot", str(spec))
        self.assertEqual(self.read(self.packet(spec, "spec-logic")).splitlines(), [
            "", "In the project root:", "- `.sdlc/specs/E01-core/EPIC.md`",
            "- `.sdlc/specs/E01-core/STORY-01-feature.md`", "- `.sdlc/specs/E01-core/TASK-01-feature.md`",
            "- `.sdlc/specs/INDEX.md`"])
        p.write(".sdlc/research/OPTIONS.md", "# Options\n")
        p.write(".sdlc/research/ROADMAP.md", "# Roadmap\n")
        decision = p.root / p.field(p.sdlc("new-run", "D"), "round")
        p.sdlc("snapshot", str(decision))
        self.assertEqual(self.read(self.packet(decision, "skeptic")).splitlines(), [
            "", "In the project root:", "- `.sdlc/research/OPTIONS.md`", "- `.sdlc/research/ROADMAP.md`"])
        p.sdlc("set", "E01", "status=clean", f"base_rev={p.sdlc('base').strip()}")
        close = p.root / p.field(p.sdlc("new-run", "X", "--epic", "E01"), "round")
        p.write("src/lib.py", "x = 1\n")
        p.sdlc("snapshot", str(close))
        self.assertEqual(self.read(self.packet(close, "integration")).splitlines(), [
            "", f"In `.sdlc/runs/{close.parent.name}/round-01/`:", "- `diff.patch`", "",
            "In the project root:", "- `.sdlc/specs/E01-core/EPIC.md`",
            "- `.sdlc/specs/E01-core/STORY-01-feature.md`"])
        self.assertIn("- `diff.patch`\n", self.read(self.packet(close, "adversary")))


class Handoff(unittest.TestCase):
    """One command writes the handoff from status, the last round, and the notes."""

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_handoff_holds_the_notes_the_phase_and_the_last_round(self) -> None:
        p = self.p
        path = p.root / ".sdlc/HANDOFF.md"
        out = p.sdlc("handoff", "--notes", "E01-T01 needs a decision on the cache")
        self.assertEqual(out, "written: .sdlc/HANDOFF.md\n")
        text = path.read_text()
        date = datetime.now(timezone.utc).date().isoformat()
        self.assertEqual(text.split("---\n")[1], "\n".join([
            "schema: sdlc-handoff/2", f"project_root: {p.root}", f"kit: {KIT_DIR}",
            f"date: {date}"]) + "\n")
        self.assertRegex(text, r"(?m)^- phase: [a-z-]+$")
        self.assertIn("No round has a snapshot yet.", text)
        self.assertIn("## Notes\n\n- E01-T01 needs a decision on the cache\n", text)
        self.assertNotRegex(text, r"<[^<>\n]+>")
        rnd = p.start_task()
        p.write("src/lib.py", "def feature_x():\n    return 1\n")
        p.sdlc("snapshot", str(rnd))
        p.clean_critic(rnd, "correctness")
        p.sdlc("packet", str(rnd), "correctness")
        p.write(".sdlc/FOLLOWUPS.md", "# Follow-ups\n\n"
                "- [ ] T0001/correctness#F001 (minor) a name\n- [x] E01-T01 an old one\n")
        out = p.sdlc("handoff", "--notes", "first", "--notes", "second")
        self.assertEqual(out, "written: .sdlc/HANDOFF.md\n")
        text = path.read_text()
        run = rnd.parent.name
        last = f".sdlc/runs/{run}/round-01"
        self.assertIn("## Last action\n\n", text)
        self.assertIn(f"- run: `{run}`, round 1, `{last}`\n", text)
        self.assertIn(f"- reports:\n  - `{last}/correctness.md`\n", text)
        self.assertIn("- open follow-ups: 1\n", text)
        self.assertNotIn("packet.md", text)
        self.assertIn("## Next action\n\n- phase: task\n- target: E01-T01\n- next: ", text)
        self.assertIn("## Notes\n\n- first\n- second\n", text)
        self.assertNotRegex(text, r"<[^<>\n]+>")
        p.sdlc("handoff")
        self.assertTrue(path.read_text().endswith("## Notes\n\n- none\n"))

    def test_note_with_prose_problems_fails_and_leaves_the_handoff_alone(self) -> None:
        p = self.p
        path = p.root / ".sdlc/HANDOFF.md"
        p.sdlc("handoff", "--notes", "keep this")
        before = path.read_text()
        out = p.sdlc("handoff", "--notes", "the cache \u2014 stale", "--notes", " ", code=2)
        self.assertIn("--notes 1: replace the em dash with two sentences", out)
        self.assertIn("--notes 2 is empty", out)
        self.assertEqual(path.read_text(), before)


class OpenItems(unittest.TestCase):
    """Reconcile writes OPEN.md beside RECONCILED.md with what a round leaves open or broken."""

    FINDING = {"id": "F001", "severity": "major", "claim": "index out of range",
               "ref": "src/lib.py:6", "quote": "return items[len(items)]",
               "impact": "always raises", "fix": "return 1"}
    COVER = {"paths": ["."], "dimensions": ["edge cases"]}

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def snapped(self) -> Path:
        """A buggy task round with its snapshot and every gate receipt."""
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        return rnd

    def expected(self, rnd: Path, *sections: str) -> str:
        run = rnd.parent.name
        return "\n".join([f"# {run} {rnd.name}", "",
                           f"Verdict: {sections[0]}", "", *sections[1:]])

    def test_rework_lists_the_open_item_and_prints_the_file(self) -> None:
        p = self.p
        rnd = self.snapped()
        minor = {"id": "F002", "severity": "minor", "claim": "short name", "ref": "src/lib.py:5",
                 "quote": "def feature_x(items=(1,)):", "impact": "hard to read", "fix": "rename"}
        p.report(rnd, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[self.FINDING, minor])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.report(rnd, "v-correctness", "verifier", "COMPLETE", verdicts=[
            {"id": "F001", "verdict": "CONFIRMED", "reason": "len is past the end"}])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        self.assertEqual(out.splitlines()[-2:], [
            f"written: .sdlc/runs/{rnd.parent.name}/round-01/RECONCILED.md",
            f"written: .sdlc/runs/{rnd.parent.name}/round-01/OPEN.md"])
        self.assertEqual((rnd / "OPEN.md").read_text(), self.expected(
            rnd, "REWORK", "## Open", "",
            "| key | severity | ref | claim | fix |", "| --- | --- | --- | --- | --- |",
            "| correctness#F001 | major | src/lib.py:6 | index out of range | return 1 |", "",
            "## Unverified", "", "| key | severity | ref | claim |", "| --- | --- | --- | --- |",
            "| correctness#F002 | minor | src/lib.py:5 | short name |", ""))

    def test_complete_leaves_out_every_empty_section(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        for role in ("correctness", "tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.sdlc("reconcile", str(rnd))
        self.assertEqual((rnd / "OPEN.md").read_text(), self.expected(rnd, "COMPLETE"))

    def test_rerun_lists_the_invalid_and_the_missing_reports(self) -> None:
        p = self.p
        rnd = self.snapped()
        bad = p.report(rnd, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                       findings=[dict(self.FINDING, ref="src/lib.py:2")])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "RERUN")
        self.assertEqual((rnd / "OPEN.md").read_text(), self.expected(
            rnd, "RERUN", "## Invalid", "", f"- `{bad.relative_to(p.root).as_posix()}`",
            "  - finding F001: quote does not match src/lib.py:2. The quote is at line 6", "",
            "## Missing", "", "- `tests`", "- `standards`", "- `design`", ""))

    def test_a_missing_verifier_leaves_the_finding_unverified(self) -> None:
        p = self.p
        rnd = self.snapped()
        p.report(rnd, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[self.FINDING])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "RERUN")
        self.assertEqual((rnd / "OPEN.md").read_text(), self.expected(
            rnd, "RERUN", "## Open", "",
            "| key | severity | ref | claim | fix |", "| --- | --- | --- | --- | --- |",
            "| correctness#F001 | major | src/lib.py:6 | index out of range | return 1 |", "",
            "## Missing", "", "- `v-correctness`", "",
            "## Unverified", "", "| key | severity | ref | claim |", "| --- | --- | --- | --- |",
            "| correctness#F001 | major | src/lib.py:6 | index out of range |", ""))

    def test_arbitration_and_questions_for_the_user(self) -> None:
        p = self.p
        rnd = self.snapped()
        p.report(rnd, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[self.FINDING])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "UNSURE", "reason": "depends on callers"}])
        p.sdlc("reconcile", str(rnd))
        self.assertEqual((rnd / "OPEN.md").read_text(), self.expected(
            rnd, "ARBITRATE", "## Needs arbitration", "", "| key | reason |", "| --- | --- |",
            "| correctness#F001 | verifier is unsure |", ""))
        arbiter = p.report(rnd, "arbiter", "arbiter", "COMPLETE",
                           rulings=[{"key": "correctness#F001", "ruling": "NEEDS_USER",
                                     "reason": "Is the empty list valid input?"}])
        self.assertIn("a NEEDS_USER ruling needs assume",
                      p.sdlc("check-report", str(arbiter), code=1))
        p.report(rnd, "arbiter", "arbiter", "COMPLETE",
                 rulings=[{"key": "correctness#F001", "ruling": "NEEDS_USER",
                           "reason": "Is the empty list valid input?",
                           "assume": "Treat the empty list as valid and return 0."}])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        data = yaml.safe_load((rnd / "RECONCILED.md").read_text().split("---\n")[1])
        self.assertEqual([(i["key"], i["fix"], i["upheld"]) for i in data["open"]],
                         [("correctness#F001", "Treat the empty list as valid and return 0.", True)])
        self.assertEqual((p.root / ".sdlc/QUESTIONS.md").read_text(), "\n".join([
            "# Questions", "",
            f"- [ ] {rnd.parent.name}/correctness#F001: Is the empty list valid input? "
            "Assumed: Treat the empty list as valid and return 0.", ""]))
        self.assertIn("questions: 1 open", p.sdlc("status"))
        p.report(rnd, "v-correctness", "verifier", "BLOCKED", notes="Needs the spec.")
        p.sdlc("reconcile", str(rnd))
        text = (rnd / "OPEN.md").read_text()
        self.assertEqual(p.field(text, "Verdict"), "NEEDS_USER")
        self.assertIn("## Needs the user\n\n- `v-correctness`: Needs the spec.\n", text)

    def test_a_research_round_lists_unverified_findings_and_no_open_items(self) -> None:
        p = self.p
        rnd = p.root / p.field(p.sdlc("new-run", "O"), "round")
        p.sdlc("snapshot", str(rnd))
        claim = {"id": "F001", "severity": "info", "claim": "entry point",
                 "ref": "src/lib.py:1", "quote": "def base():"}
        p.report(rnd, "cartographer", "scout", "COMPLETE", findings=[claim],
                 coverage={"paths": ["src/"], "dimensions": ["layout"]})
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "RERUN")
        self.assertEqual((rnd / "OPEN.md").read_text(), self.expected(
            rnd, "RERUN", "## Missing", "", "- `pipewright`", "- `toolsmith`", "- `warden`", "",
            "## Unverified", "", "| key | severity | ref | claim |", "| --- | --- | --- | --- |",
            "| cartographer#F001 | info | src/lib.py:1 | entry point |", ""))


class RoundProgress(unittest.TestCase):
    """Status prints how far the latest round of the current target has got."""

    FINDING = OpenItems.FINDING
    COVER = OpenItems.COVER
    CRITICS = "correctness, tests, standards, design"
    SCOUTS = "cartographer, pipewright, toolsmith, warden"

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def progress(self) -> list[str]:
        """The lines status prints between `next:` and the first problem, warning, or task."""
        lines = self.p.sdlc("status").splitlines()
        start = next(i for i, line in enumerate(lines) if line.startswith("next: ")) + 1
        stop = next((i for i in range(start, len(lines))
                     if lines[i].startswith(("problem: ", "warning: ", "tasks:"))), len(lines))
        return lines[start:stop]

    def test_task_round_counts_gates_reports_verifiers_and_the_verdict(self) -> None:
        p = self.p
        self.assertEqual(self.progress(), [])
        rnd = p.build_round_one(buggy=True)
        run = rnd.parent.name
        head = f"run: {run}  round: round-01"
        self.assertEqual(self.progress(), [head, "verdict: none"])
        p.sdlc("snapshot", str(rnd))
        missing = f"reports: 0/4  missing: {self.CRITICS}"
        self.assertEqual(self.progress(), [
            head, "gates: 0/4", missing, "verifiers: 0 present", "verdict: none"])
        p.sdlc("run", str(rnd / "checks"), "build")
        self.assertEqual(self.progress(), [
            head, "gates: 1/4", missing, "verifiers: 0 present", "verdict: none"])
        p.report(rnd, "correctness", "critic", "FINDINGS", findings=[self.FINDING],
                 coverage=self.COVER)
        self.assertEqual(self.progress(), [
            head, "gates: 1/4", "reports: 1/4  missing: tests, standards, design",
            "verifiers: 0 present", "verdict: none"])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.gate(rnd)
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "len is past the end"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "REWORK")
        self.assertEqual(self.progress(), [
            head, "gates: 4/4", "reports: 4/4", "verifiers: 1 present", "verdict: REWORK"])
        out = p.sdlc("status")
        self.assertLess(out.index("\nnext: "), out.index(f"\n{head}\n"))
        self.assertLess(out.index("\nverdict: REWORK\n"), out.index("\ntasks:\n"))
        p.sdlc("new-round", str(rnd.parent))
        head = f"run: {run}  round: round-02"
        self.assertEqual(self.progress(), [head, "verdict: none"])
        p.sdlc("set", "E01-T01", "status=clean")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "commit")
        self.assertEqual(self.progress(), [head, "verdict: none"])
        jj_config = Path(p.env["JJ_CONFIG"])
        jj_config.write_text(jj_config.read_text() + '\n[snapshot]\nauto-track = "none()"\n')
        out = p.sdlc("status")
        self.assertLess(out.index("\nverdict: none\n"), out.index("\nwarning: "))
        self.assertEqual(self.progress(), [head, "verdict: none"])

    def test_required_gates_count_every_tool_key_the_task_gates_run(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text()
                          .replace('mutate = ""', 'mutate = "echo mutated"')
                          .replace('bench = ""', 'bench = "true"'))
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        self.assertIn("gates: 4/6", self.progress())
        p.sdlc("run", str(rnd / "checks"), "mutate")
        p.sdlc("run", str(rnd / "checks"), "bench")
        self.assertIn("gates: 6/6", self.progress())

    def test_research_phases_name_the_latest_run_and_print_no_gates(self) -> None:
        p = self.p
        index = p.root / ".sdlc/orientation/INDEX.md"
        saved = index.read_text()
        index.unlink()
        self.assertEqual(self.progress(), [])
        orient = p.root / p.field(p.sdlc("new-run", "O"), "round")
        p.sdlc("snapshot", str(orient))
        self.assertEqual(self.progress(), [
            "run: O0001-orientation  round: round-01",
            f"reports: 0/4  missing: {self.SCOUTS}", "verifiers: 0 present", "verdict: none"])
        index.write_text(saved)
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('mode = "build"', 'mode = "review"'))
        self.assertEqual(self.progress(), [])
        p.sdlc("new-run", "R", "--slug", "early")
        review = p.root / p.field(p.sdlc("new-run", "R", "--slug", "late"), "round")
        self.assertEqual(self.progress(), [
            f"run: {review.parent.name}  round: round-01", "verdict: none"])

    def test_fix_phases_name_the_latest_run_of_their_epic(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('e2e = ""', 'e2e = "true"'))
        p.spec()
        self.assertEqual(self.progress(), [])
        p.sdlc("new-run", "S", "--epic", "E01")
        spec = p.root / p.field(p.sdlc("new-run", "S", "--epic", "E01"), "round")
        p.sdlc("snapshot", str(spec))
        critics = ", ".join((spec / "roles.txt").read_text().split())
        self.assertEqual(self.progress(), [
            f"run: {spec.parent.name}  round: round-01",
            f"reports: 0/4  missing: {critics}", "verifiers: 0 present", "verdict: none"])
        p.sdlc("set", "E01", "status=clean")
        p.sdlc("gates")
        task = p.root / ".sdlc/specs/E01-core/TASK-01-feature.md"
        task.write_text(task.read_text().replace("status: queued", "status: committed"))
        p.sdlc("set", "E01", f"base_rev={p.sdlc('base').strip()}")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "close")
        p.sdlc("new-run", "X", "--epic", "E01")
        p.write("src/lib.py", "x = 1\n")
        close = p.root / p.field(p.sdlc("new-run", "X", "--epic", "E01"), "round")
        p.sdlc("snapshot", str(close))
        self.assertEqual(self.progress(), [
            f"run: {close.parent.name}  round: round-01", "gates: 0/4",
            f"reports: 0/5  missing: integration, correctness, design, perf, adversary",
            "verifiers: 0 present", "verdict: none"])


class DeltaPatch(unittest.TestCase):
    """From round 2 a task snapshot writes delta.patch, the change since the previous round."""

    FINDING = OpenItems.FINDING
    COVER = OpenItems.COVER
    FIXED = "def base():\n    return 0\n\n\ndef feature_x(items=(1,)):\n    return 1\n"

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def rework(self, spare: str | None = None) -> tuple[Path, str]:
        """Return round 1 of a task with a major finding, reconciled to REWORK, and its snapshot
        output."""
        p = self.p
        rnd = p.build_round_one(buggy=True)
        if spare:
            p.write("src/spare.py", spare)
        out = p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS", findings=[self.FINDING],
                 coverage=self.COVER)
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "len is past the end"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "REWORK")
        return rnd, out

    def test_round_two_writes_a_delta_and_round_one_writes_none(self) -> None:
        p = self.p
        rnd, out = self.rework(spare="spare = 1\n")
        self.assertNotIn("delta: ", out)
        self.assertFalse((rnd / "delta.patch").exists())
        for name in ("src/lib.py", "src/spare.py", "tests/feature.txt"):
            self.assertEqual((rnd / "files" / name).read_bytes(), (p.root / name).read_bytes())
        rnd2 = p.root / p.field(p.sdlc("new-round", str(rnd.parent)), "round")
        p.write("src/lib.py", self.FIXED)
        p.write("src/extra.py", "extra = 1\n")
        (p.root / "src/spare.py").unlink()
        p.report(rnd2, "builder", "builder", "COMPLETE", changed=["src/lib.py"],
                 responses=[{"key": "correctness#F001", "action": "fixed", "note": "returns 1"}])
        out = p.sdlc("snapshot", str(rnd2))
        self.assertEqual(p.field(out, "delta"),
                         f".sdlc/runs/{rnd.parent.name}/round-02/delta.patch")
        self.assertEqual((rnd2 / "delta.patch").read_text(), "\n".join([
            "--- a/src/extra.py", "+++ b/src/extra.py", "@@ -0,0 +1 @@", "+extra = 1",
            "--- a/src/lib.py", "+++ b/src/lib.py", "@@ -3,4 +3,4 @@", " ", " ",
            " def feature_x(items=(1,)):", "-    return items[len(items)]", "+    return 1",
            "--- a/src/spare.py", "+++ b/src/spare.py", "@@ -1 +0,0 @@", "-spare = 1",
        ]) + "\n")
        p.sdlc("run", str(rnd2 / "checks"), "build")
        receipt = json.loads((rnd2 / "checks/build-1.receipt.json").read_text())
        self.assertEqual((receipt["stale"], receipt["drift"]), ([], []))

    def test_verification_lists_reports_and_not_the_copies_of_the_subject(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.write("src/NOTES.md", "notes\n")
        p.sdlc("snapshot", str(rnd))
        self.assertEqual((rnd / "files/src/NOTES.md").read_text(), "notes\n")
        p.gate(rnd)
        for role in ("correctness", "tests", "standards", "design"):
            p.clean_critic(rnd, role)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        p.sdlc("set", "E01-T01", "status=clean")
        p.sh("sh", "-c", p.field(p.sdlc("check-commit", "E01-T01"), "commit"))
        p.sdlc("record-commit", "E01-T01")
        verification = p.root / ".sdlc/specs/E01-core/TASK-01-feature.VERIFICATION.md"
        files, reports = verification.read_text().split("## Reports\n")
        self.assertIn("- src/NOTES.md\n", files)
        self.assertIn("round-01/correctness.md", reports)
        self.assertNotIn("/files/", reports)


class MinorFindings(unittest.TestCase):
    """A fix loop verifies only a blocking finding or a claimed fix. A minor finding goes straight
    to follow-ups."""

    MAJOR = OpenItems.FINDING
    MINOR = {"id": "F001", "severity": "minor", "claim": "short name", "ref": "src/lib.py:5",
             "quote": "def feature_x(items=(1,)):", "impact": "hard to read", "fix": "rename"}
    COVER = OpenItems.COVER

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def clean_others(self, rnd: Path) -> None:
        """Leave the three critics other than `correctness` CLEAN."""
        for role in ("tests", "standards", "design"):
            self.p.clean_critic(rnd, role)

    def followups(self) -> str:
        return (self.p.root / ".sdlc/FOLLOWUPS.md").read_text()

    def test_a_minor_only_report_needs_no_verifier_and_becomes_an_unverified_followup(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS", findings=[self.MINOR],
                 coverage=self.COVER)
        self.clean_others(rnd)
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "COMPLETE")
        self.assertFalse((rnd / "verify").exists())
        self.assertEqual(self.followups(), "\n".join([
            "# Follow-ups",
            f"- [ ] {rnd.parent.name}/correctness#F001 (minor, unverified) short name at "
            "src/lib.py:5",
        ]) + "\n")
        self.assertEqual((rnd / "OPEN.md").read_text(), "\n".join([
            f"# {rnd.parent.name} round-01", "", "Verdict: COMPLETE", "", "## Unverified", "",
            "| key | severity | ref | claim |", "| --- | --- | --- | --- |",
            "| correctness#F001 | minor | src/lib.py:5 | short name |", ""]))

    def test_a_verifier_rules_on_the_blocking_findings_and_a_major_one_still_needs_it(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS",
                 findings=[self.MAJOR, dict(self.MINOR, id="F002")], coverage=self.COVER)
        self.clean_others(rnd)
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "RERUN")
        self.assertEqual(p.field(out, "missing"), "v-correctness")
        self.assertEqual(self.followups(), "# Follow-ups\n")
        stray = p.report(rnd, "v-correctness", "verifier", "COMPLETE", verdicts=[
            {"id": "F001", "verdict": "CONFIRMED", "reason": "len is past the end"},
            {"id": "F002", "verdict": "CONFIRMED", "reason": "seen"}])
        self.assertIn("verdicts for findings that need no verdict: F002",
                      p.sdlc("check-report", str(stray), code=1))
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "len is past the end"}])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        data = yaml.safe_load((rnd / "RECONCILED.md").read_text().split("---\n")[1])
        self.assertEqual([i["key"] for i in data["followups"]], ["correctness#F002"])
        self.assertIn("\n".join([
            "## Unverified", "", "| key | severity | ref | claim |", "| --- | --- | --- | --- |",
            "| correctness#F002 | minor | src/lib.py:5 | short name |", ""]),
                      (rnd / "OPEN.md").read_text())
        self.assertIn(f"- [ ] {rnd.parent.name}/correctness#F002 (minor, unverified) short name at "
                      "src/lib.py:5\n", self.followups())

    def test_a_claimed_fix_still_needs_its_verifier(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS", findings=[self.MAJOR],
                 coverage=self.COVER)
        self.clean_others(rnd)
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "len is past the end"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "REWORK")
        rnd2 = p.root / p.field(p.sdlc("new-round", str(rnd.parent)), "round")
        p.write("src/lib.py", DeltaPatch.FIXED)
        p.report(rnd2, "builder", "builder", "COMPLETE", changed=["src/lib.py"],
                 responses=[{"key": "correctness#F001", "action": "fixed", "note": "returns 1"}])
        p.sdlc("snapshot", str(rnd2))
        p.gate(rnd2)
        p.clean_critic(rnd2, "correctness", previous=[{"id": "F001", "status": "fixed"}])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd2, role)
        out = p.sdlc("reconcile", str(rnd2))
        self.assertEqual(p.field(out, "verdict"), "RERUN")
        self.assertEqual(p.field(out, "missing"), "v-correctness")
        p.report(rnd2, "v-correctness", "verifier", "COMPLETE", verdicts=[],
                 fixes=[{"id": "F001", "verdict": "FIXED", "reason": "returns 1"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd2)), "verdict"), "COMPLETE")

    def test_a_spec_review_also_skips_the_verifier_for_a_minor_finding(self) -> None:
        p = self.p
        p.spec()
        rnd = p.root / p.field(p.sdlc("new-run", "S", "--epic", "E01"), "round")
        p.sdlc("snapshot", str(rnd))
        story = ".sdlc/specs/E01-core/STORY-01-feature.md"
        critics = (rnd / "roles.txt").read_text().split()
        p.report(rnd, critics[0], "critic", "FINDINGS", coverage=self.COVER,
                 findings=[dict(self.MINOR, claim="story lacks an owner", ref=f"{story}:6",
                                quote="# Story", impact="unclear who owns it")])
        for role in critics[1:]:
            p.clean_critic(rnd, role)
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "COMPLETE")
        self.assertIn(f"- [ ] {rnd.parent.name}/{critics[0]}#F001 (minor, unverified) story lacks "
                      f"an owner at {story}:6\n", self.followups())

    def test_a_research_loop_verifies_major_findings_and_leaves_minor_ones_unverified(self) -> None:
        p = self.p
        rnd = p.root / p.field(p.sdlc("new-run", "E"), "round")
        p.sdlc("snapshot", str(rnd))
        cover = {"paths": ["."], "dimensions": ["d"]}
        finding = dict(self.MINOR, claim="base returns 0", ref="src/lib.py:2", quote="return 0")
        p.report(rnd, "prior-art", "researcher", "COMPLETE", coverage=cover, findings=[finding])
        p.report(rnd, "valuer", "researcher", "COMPLETE", coverage=cover,
                 findings=[dict(finding, severity="major")])
        for role in ("surveyor", "demand", "skeptic"):
            p.report(rnd, role, "researcher", "COMPLETE", coverage=cover, findings=[])
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "RERUN")
        self.assertEqual(p.field(out, "missing"), "v-valuer")
        p.report(rnd, "v-valuer", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "line 2 returns 0"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        data = yaml.safe_load((rnd / "RECONCILED.md").read_text().split("---\n")[1])
        self.assertEqual([(i["key"], i["state"]) for i in data["results"]],
                         [("prior-art#F001", "unverified"), ("valuer#F001", "confirmed")])


class Convergence(unittest.TestCase):
    """Rules 2: blocking findings must show a failure, rework rounds judge only the change, and a
    run that runs out of rounds parks only for a critical item."""

    FINDING = OpenItems.FINDING
    COVER = OpenItems.COVER
    FIXED = DeltaPatch.FIXED
    SPARE = {"id": "F002", "severity": "major", "claim": "spare is a magic number",
             "ref": "src/spare.py:1", "quote": "spare = 1", "impact": "i", "fix": "f"}

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def data(self, rnd: Path) -> dict:
        return yaml.safe_load((rnd / "RECONCILED.md").read_text().split("---\n")[1])

    def round_two(self) -> Path:
        """Return round 2 of a task whose round 1 left correctness#F001 open, with the fix made."""
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.write("src/spare.py", "spare = 1\n")
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS", findings=[self.FINDING],
                 coverage=self.COVER)
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "past the end"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "REWORK")
        rnd2 = p.root / p.field(p.sdlc("new-round", str(rnd.parent)), "round")
        p.write("src/lib.py", self.FIXED)
        p.report(rnd2, "builder", "builder", "COMPLETE", changed=["src/lib.py"],
                 responses=[{"key": "correctness#F001", "action": "fixed", "note": "returns 1"}])
        p.sdlc("snapshot", str(rnd2))
        p.gate(rnd2)
        return rnd2

    def test_a_blocking_finding_without_a_scenario_counts_as_minor(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[dict(self.FINDING, scenario=None)])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "COMPLETE")
        self.assertFalse((rnd / "verify").exists())
        self.assertIn("(minor, unverified) index out of range at src/lib.py:6. Note: major "
                      "counted as minor: no failure scenario or proof.",
                      (p.root / ".sdlc/FOLLOWUPS.md").read_text())

    def test_a_round_snapshotted_before_settings_were_frozen_keeps_rules_one(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        snap = json.loads((rnd / "snapshot.json").read_text())
        del snap["settings"]
        (rnd / "snapshot.json").write_text(json.dumps(snap))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[dict(self.FINDING, scenario=None)])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "past the end"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "REWORK")

    def test_rework_runs_the_owners_of_open_items_and_one_delta_reviewer(self) -> None:
        rnd2 = self.round_two()
        self.assertEqual((rnd2 / "roles.txt").read_text().split(), ["correctness"])
        text = self.p.sdlc("packet", str(rnd2), "correctness")
        packet = (rnd2 / "correctness.packet.md").read_text()
        self.assertIn("### Rework critic", packet)
        self.assertNotIn("### Critic\n", packet)
        self.assertTrue(text)

    def test_a_new_finding_outside_the_delta_does_not_block(self) -> None:
        p = self.p
        rnd2 = self.round_two()
        p.report(rnd2, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[self.SPARE], previous=[{"id": "F001", "status": "fixed"}])
        p.report(rnd2, "v-correctness", "verifier", "COMPLETE", verdicts=[],
                 fixes=[{"id": "F001", "verdict": "FIXED", "reason": "returns 1"}])
        out = p.sdlc("reconcile", str(rnd2))
        self.assertEqual(p.field(out, "verdict"), "COMPLETE")
        self.assertEqual([i["note"] for i in self.data(rnd2)["followups"]],
                         ["major counted as minor: new, and outside the change since the last round"])

    def test_a_new_finding_in_the_delta_blocks_and_a_proven_critical_blocks_anywhere(self) -> None:
        p = self.p
        rnd2 = self.round_two()
        inside = dict(self.FINDING, id="F003", claim="returns a constant", ref="src/lib.py:6",
                      quote="return 1")
        proven = dict(self.SPARE, id="F004", severity="critical",
                      proof={"command": "cat src/spare.py", "output": "spare = 1"})
        p.report(rnd2, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[inside, proven], previous=[{"id": "F001", "status": "fixed"}])
        p.report(rnd2, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F003", "verdict": "CONFIRMED", "reason": "seen"},
                           {"id": "F004", "verdict": "CONFIRMED", "reason": "seen"}],
                 fixes=[{"id": "F001", "verdict": "FIXED", "reason": "returns 1"}])
        out = p.sdlc("reconcile", str(rnd2))
        self.assertEqual(p.field(out, "verdict"), "REWORK")
        self.assertEqual(p.field(out, "open"), "correctness#F003, correctness#F004")

    def test_a_verifier_may_lower_a_severity_but_never_raise_it(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[self.FINDING])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        raised = p.report(rnd, "v-correctness", "verifier", "COMPLETE", verdicts=[
            {"id": "F001", "verdict": "CONFIRMED", "reason": "seen", "severity": "critical"}])
        self.assertIn("severity may only lower the finding's major",
                      p.sdlc("check-report", str(raised), code=1))
        p.report(rnd, "v-correctness", "verifier", "COMPLETE", verdicts=[
            {"id": "F001", "verdict": "CONFIRMED", "reason": "rare input", "severity": "minor"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        self.assertEqual([i["severity"] for i in self.data(rnd)["followups"]], ["minor"])

    def test_the_last_round_turns_majors_into_followups_and_parks_on_a_critical(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace("rounds_max = 3", "rounds_max = 1"))
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[self.FINDING])
        for role in ("tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "past the end"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        self.assertEqual([i["note"] for i in self.data(rnd)["followups"]],
                         ["still open when rounds ran out (1)"])
        p.report(rnd, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[dict(self.FINDING, severity="critical")])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "BLOCKED")

    def test_reconcile_drop_goes_on_without_an_instance(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        for role in ("correctness", "tests", "standards"):
            p.clean_critic(rnd, role)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "missing"), "design")
        self.assertIn("not instances of this round: nobody",
                      p.sdlc("reconcile", str(rnd), "--drop", "nobody", code=2))
        out = p.sdlc("reconcile", str(rnd), "--drop", "design")
        self.assertEqual(p.field(out, "verdict"), "COMPLETE")
        self.assertEqual((rnd / "dropped.txt").read_text(), "design\n")

    def test_check_report_quotes_values_that_start_with_a_backtick(self) -> None:
        p = self.p
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        path = p.clean_critic(rnd, "correctness")
        text = path.read_text().replace("notes: done", "notes: `feature_x` is fine")
        path.write_text(text)
        out = p.sdlc("check-report", str(path))
        self.assertIn("quoted 1 values that start with a backtick", out)
        self.assertIn("notes: '`feature_x` is fine'", path.read_text())

    def test_a_builder_packet_names_keys_open_for_two_rounds(self) -> None:
        p = self.p
        rnd2 = self.round_two()
        p.report(rnd2, "correctness", "critic", "FINDINGS", coverage=self.COVER,
                 findings=[dict(self.FINDING, quote="return 1")],
                 previous=[{"id": "F001", "status": "open"}])
        p.report(rnd2, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "still"}])
        p.report(rnd2, "arbiter", "arbiter", "COMPLETE", rulings=[
            {"key": "correctness#F001", "ruling": "UPHELD", "reason": "r", "fix": "return 1"}])
        out = p.sdlc("reconcile", str(rnd2))
        self.assertEqual(p.field(out, "verdict"), "REWORK", out)
        rnd3 = p.root / p.field(p.sdlc("new-round", str(rnd2.parent)), "round")
        p.sdlc("packet", str(rnd3), "builder")
        self.assertIn("- open for two rounds, so test the premise first: correctness#F001",
                      (rnd3 / "builder.packet.md").read_text())

    def test_perf_joins_when_something_is_measured(self) -> None:
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('bench = ""', 'bench = "true"'))
        rnd = p.build_round_one(buggy=False)
        p.sdlc("snapshot", str(rnd))
        self.assertIn("perf", (rnd / "roles.txt").read_text().split())


class DocumentReview(unittest.TestCase):
    """Spec and dossier reviews read frozen copies and block on critical findings only."""

    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_a_spec_round_reads_its_frozen_copy_and_a_major_does_not_block(self) -> None:
        p = self.p
        p.spec()
        rnd = p.root / p.field(p.sdlc("new-run", "S", "--epic", "E01"), "round")
        p.sdlc("snapshot", str(rnd))
        story = ".sdlc/specs/E01-core/STORY-01-feature.md"
        self.assertTrue((rnd / "files" / story).is_file())
        original = (p.root / story).read_text()
        p.write(story, original.replace("feature_x returns 1", "feature_x returns 2"))
        finding = {"id": "F001", "severity": "major", "claim": "the criterion names no input",
                   "ref": f"{story}:10", "quote": "AC-01: feature_x returns 1.",
                   "impact": "i", "fix": "f", "scenario": "Two builders pick different inputs."}
        cover = {"paths": ["."], "dimensions": ["d"]}
        report = p.report(rnd, "spec-logic", "critic", "FINDINGS", findings=[finding],
                          coverage=cover)
        self.assertIn("PASS", p.sdlc("check-report", str(report)))
        for role in ("spec-coverage", "spec-testability", "spec-consistency"):
            p.clean_critic(rnd, role)
        packet = p.sdlc("packet", str(rnd), "spec-logic")
        self.assertTrue(packet)
        self.assertIn("### Document critic", (rnd / "spec-logic.packet.md").read_text())
        out = p.sdlc("reconcile", str(rnd))
        self.assertEqual(p.field(out, "verdict"), "COMPLETE")
        snapshot = json.loads((rnd / "snapshot.json").read_text())
        self.assertEqual(snapshot["settings"], {"rules": 2, "block_on": ["critical"],
                                                "rounds_max": 2})


class ParallelTasks(unittest.TestCase):
    """With jj, tasks whose scopes do not overlap run at once in workspaces and land in turn."""

    COVER = OpenItems.COVER

    def setUp(self) -> None:
        self.p = Project("jj")
        config = self.p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace("parallel_tasks = 1", "parallel_tasks = 2"))

    def tearDown(self) -> None:
        self.p.close()

    def task(self, number: int, scope: str, test: str) -> str:
        return (TASK.replace("E01-T01", f"E01-T0{number}").replace("test_first: true", "test_first: false")
                .replace("- src/\n", f"- {scope}\n").replace("- tests/\n", f"- {test}\n"))

    def setup_tasks(self) -> None:
        p = self.p
        p.spec(self.task(1, "src/lib.py", "tests/one.txt"))
        p.write(".sdlc/specs/E01-core/TASK-02-other.md", self.task(2, "src/other.py", "tests/two.txt"))
        p.write(".sdlc/specs/E01-core/TASK-03-clash.md", self.task(3, "src/", "tests/three.txt"))
        p.sdlc("set", "E01", "status=clean")
        p.sdlc("gates")
        p.sdlc("set", "E01", f"base_rev={p.sdlc('base').strip()}")

    def run_task(self, number: int, path: str, text: str) -> str:
        """Build, review, and commit one task inside its workspace. Returns record-commit output."""
        p = self.p
        tid = f"E01-T0{number}"
        out = p.sdlc("new-run", "T", "--task", tid, "--workspace")
        self.assertEqual(p.field(out, "workspace"), f".sdlc/ws/{tid}")
        rnd = p.root / p.field(out, "round")
        work = p.root / ".sdlc/ws" / tid
        (work / path).parent.mkdir(parents=True, exist_ok=True)
        (work / path).write_text(text)
        p.sdlc("set", tid, "status=implementing")
        p.report(rnd, "builder", "builder", "COMPLETE", changed=[path])
        p.sdlc("snapshot", str(rnd))
        self.assertEqual((rnd / "subject.txt").read_text(), f"{path}\n")
        for key in ("build", "test", "verify"):
            p.sdlc("run", str(rnd / "checks"), key)
        for role in ("correctness", "tests", "standards", "design"):
            p.clean_critic(rnd, role)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        p.sdlc("set", tid, "status=clean")
        gate = p.sdlc("check-commit", tid)
        command = p.field(gate, "commit")
        self.assertTrue(command.startswith(f"cd {work} && jj commit -m "), command)
        subprocess.run(command, shell=True, check=True, env=p.env, capture_output=True)
        return p.sdlc("record-commit", tid)

    def test_disjoint_tasks_run_at_once_and_land_in_turn(self) -> None:
        p = self.p
        self.setup_tasks()
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "tasks")
        self.assertEqual(p.field(out, "target"), "E01-T01, E01-T02")
        p.sdlc("new-run", "T", "--task", "E01-T02", "--workspace")
        p.sdlc("set", "E01-T02", "status=implementing")
        self.run_task(1, "src/lib.py", "def base():\n    return 1\n")
        self.assertEqual((p.root / "src/lib.py").read_text(), "def base():\n    return 1\n")
        self.assertFalse((p.root / ".sdlc/ws/E01-T01").exists())
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "target"), "E01-T02")
        self.assertIn("Running: E01-T02", p.field(out, "next"))
        run = sorted((p.root / ".sdlc/runs").glob("T*-e01-t02"))[-1]
        work = p.root / ".sdlc/ws/E01-T02"
        (work / "src/other.py").write_text("other = 2\n")
        rnd = run / "round-01"
        p.report(rnd, "builder", "builder", "COMPLETE", changed=["src/other.py"])
        p.sdlc("snapshot", str(rnd))
        for key in ("build", "test", "verify"):
            p.sdlc("run", str(rnd / "checks"), key)
        for role in ("correctness", "tests", "standards", "design"):
            p.clean_critic(rnd, role)
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "COMPLETE")
        p.sdlc("set", "E01-T02", "status=clean")
        command = p.field(p.sdlc("check-commit", "E01-T02"), "commit")
        subprocess.run(command, shell=True, check=True, env=p.env, capture_output=True)
        out = p.sdlc("record-commit", "E01-T02")
        self.assertIn("committed: ", out)
        self.assertEqual((p.root / "src/other.py").read_text(), "other = 2\n")
        self.assertEqual((p.root / "src/lib.py").read_text(), "def base():\n    return 1\n")
        log = p.sh("jj", "log", "-r", "::@-", "--no-graph", "-T", 'description.first_line() ++ "\\n"').stdout
        self.assertEqual(log.splitlines()[:3], ["feat(core): add feature function"] * 2 + ["chore: initial"])
        self.assertEqual(p.field(p.sdlc("status"), "target"), "E01-T03")

    def test_overlapping_scopes_wait_and_git_runs_one_at_a_time(self) -> None:
        p = self.p
        self.setup_tasks()
        task = p.root / ".sdlc/specs/E01-core/TASK-02-other.md"
        task.write_text(task.read_text().replace("- src/other.py", "- src/lib.py"))
        self.assertEqual(p.field(p.sdlc("status"), "target"), "E01-T01")
        git = Project("git")
        try:
            config = git.root / ".sdlc/config.toml"
            config.write_text(config.read_text().replace("parallel_tasks = 1", "parallel_tasks = 2"))
            git.spec()
            git.sdlc("set", "E01", "status=clean")
            git.sdlc("gates")
            self.assertEqual(git.field(git.sdlc("status"), "phase"), "task")
            self.assertIn("parallel tasks need jj workspaces",
                          git.sdlc("new-run", "T", "--task", "E01-T01", "--workspace", code=2))
        finally:
            git.close()

    def test_a_commit_whose_files_moved_on_the_line_is_refused(self) -> None:
        p = self.p
        self.setup_tasks()
        p.sdlc("new-run", "T", "--task", "E01-T02", "--workspace")
        (p.root / ".sdlc/ws/E01-T02/src/lib.py").write_text("clash = 1\n")
        task = p.root / ".sdlc/specs/E01-core/TASK-02-other.md"
        task.write_text(task.read_text().replace("- src/other.py", "- src/"))
        p.sdlc("set", "E01-T02", "status=implementing")
        rnd = sorted((p.root / ".sdlc/runs").glob("T*-e01-t02"))[-1] / "round-01"
        p.report(rnd, "builder", "builder", "COMPLETE", changed=["src/lib.py"])
        p.sdlc("snapshot", str(rnd))
        for key in ("build", "test", "verify"):
            p.sdlc("run", str(rnd / "checks"), key)
        for role in ("correctness", "tests", "standards", "design"):
            p.clean_critic(rnd, role)
        p.sdlc("reconcile", str(rnd))
        p.sdlc("set", "E01-T02", "status=clean")
        command = p.field(p.sdlc("check-commit", "E01-T02"), "commit")
        self.run_task(1, "src/lib.py", "def base():\n    return 1\n")
        subprocess.run(command, shell=True, check=True, env=p.env, capture_output=True)
        out = p.sdlc("record-commit", "E01-T02", code=1)
        self.assertIn("the project's line changed src/lib.py since this task started", out)


class PrStatus(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def done_project(self) -> None:
        """Take a fresh project to the done phase with a dropped task and no runs."""
        p = self.p
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('status = ""', 'status = "echo {url}"'))
        p.spec()
        p.sdlc("set", "E01", "status=done")
        p.sdlc("set", "E01-T01", "status=dropped")
        p.sdlc("gates")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "done")

    def open_draft(self) -> None:
        self.p.write(".sdlc/pr/PR-E01-T01.md",
                     "---\nschema: sdlc-pr/2\nstatus: open\ntasks: [E01-T01]\nepics: []\n"
                     "url: https://example.com/pr/1\n---\n\n# Add feature\n")

    def test_pr_status_writes_a_numbered_log(self) -> None:
        p = self.p
        self.done_project()
        self.open_draft()
        out = p.sdlc("pr-status", "PR-E01-T01")
        self.assertEqual(p.field(out, "log"), ".sdlc/pr/PR-E01-T01/status-1.log")
        self.assertEqual(p.field(out, "exit"), "0")
        self.assertEqual((p.root / ".sdlc/pr/PR-E01-T01/status-1.log").read_text().strip(),
                         "https://example.com/pr/1")
        out = p.sdlc("pr-status", "PR-E01-T01.md")
        self.assertEqual(p.field(out, "log"), ".sdlc/pr/PR-E01-T01/status-2.log")
        config = p.root / ".sdlc/config.toml"
        config.write_text(config.read_text().replace('comments = ""',
                                                     'comments = "echo comment {url}"'))
        out = p.sdlc("pr-status", "PR-E01-T01", "--comments")
        self.assertEqual(p.field(out, "log"), ".sdlc/pr/PR-E01-T01/comments-1.log")
        self.assertIn("comment https://example.com/pr/1",
                      (p.root / ".sdlc/pr/PR-E01-T01/comments-1.log").read_text())

    def test_untriaged_log_gives_babysit_and_triage_clears_it(self) -> None:
        p = self.p
        self.done_project()
        self.open_draft()
        p.sdlc("pr-status", "PR-E01-T01")
        out = p.sdlc("status")
        kit = p.field(out, "kit")
        self.assertEqual((p.field(out, "phase"), p.field(out, "target")),
                         ("babysit", ".sdlc/pr/PR-E01-T01.md"))
        self.assertEqual(p.field(out, "doc"), f"{kit}/phases/babysit.md")
        p.sdlc("set", ".sdlc/pr/PR-E01-T01.md", "triaged=status-1.log")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "done")
        p.sdlc("pr-status", "PR-E01-T01")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "babysit")

    def test_a_missing_key_or_url_fails(self) -> None:
        p = self.p
        self.done_project()
        self.open_draft()
        config = p.root / ".sdlc/config.toml"
        saved = config.read_text()
        config.write_text(saved.replace('status = "echo {url}"', 'status = ""'))
        self.assertIn("[pr] status is empty", p.sdlc("pr-status", "PR-E01-T01", code=2))
        config.write_text(saved)
        draft = p.root / ".sdlc/pr/PR-E01-T01.md"
        text = draft.read_text().replace("url: https://example.com/pr/1", "url: ")
        draft.write_text(text)
        self.assertIn("url is empty", p.sdlc("pr-status", "PR-E01-T01", code=2))
        draft.write_text(text.replace("status: open", "status: draft"))
        self.assertIn("status must be open", p.sdlc("pr-status", "PR-E01-T01", code=2))
        self.assertIn("is not a PR draft", p.sdlc("pr-status", "PR-E99", code=2))


class Retro(unittest.TestCase):
    def setUp(self) -> None:
        self.p = Project("jj")

    def tearDown(self) -> None:
        self.p.close()

    def test_retro_writes_the_counts_and_drives_the_phase(self) -> None:
        p = self.p
        empty = Project("jj")
        self.addCleanup(empty.close)
        self.assertIn("the cycle has no run", empty.sdlc("retro", code=2))
        rnd = p.build_round_one(buggy=True)
        p.sdlc("snapshot", str(rnd))
        p.gate(rnd)
        p.report(rnd, "correctness", "critic", "FINDINGS",
                 findings=[{"id": "F001", "severity": "major", "claim": "index out of range",
                            "ref": "src/lib.py:6", "quote": "return items[len(items)]",
                            "impact": "always raises", "fix": "return 1"}],
                 coverage={"paths": ["src/", "tests/"], "dimensions": ["edge cases"]})
        p.report(rnd, "tests", "critic", "FINDINGS",
                 findings=[{"id": "F002", "severity": "major", "claim": "no test pins the empty list",
                            "ref": "tests/feature.txt:1", "quote": "feature_x returns 1",
                            "impact": "a regression would slip through", "fix": "cover it"}],
                 coverage={"paths": ["src/", "tests/"], "dimensions": ["coverage"]})
        p.report(rnd, "standards", "critic", "FINDINGS",
                 findings=[{"id": "F001", "severity": "minor", "claim": "the name is vague",
                            "ref": "src/lib.py:1", "quote": "def base():",
                            "impact": "readers guess", "fix": "rename it"}],
                 coverage={"paths": ["src/", "tests/"], "dimensions": ["naming"]})
        p.clean_critic(rnd, "design")
        p.report(rnd, "v-correctness", "verifier", "COMPLETE",
                 verdicts=[{"id": "F001", "verdict": "CONFIRMED", "reason": "len is past the end"}])
        p.report(rnd, "v-tests", "verifier", "COMPLETE",
                 verdicts=[{"id": "F002", "verdict": "REFUTED", "reason": "Not a defect.",
                            "ref": "src/lib.py:1", "quote": "def base():"}])
        self.assertEqual(p.field(p.sdlc("reconcile", str(rnd)), "verdict"), "REWORK")
        p.sdlc("usage", str(rnd), "correctness", "--in", "10", "--out", "5", "--cache-read", "3")
        run_id = rnd.parent.name
        out = p.sdlc("retro")
        self.assertIn("written: .sdlc/retro/DATA.md", out)
        data = (p.root / ".sdlc/retro/DATA.md").read_text()
        self.assertIn("| T | 1 | 1 |", data)
        self.assertIn("| correctness | 1 | 10 | 5 | 3 |", data)
        self.assertIn(f"| {run_id} | round-01 | REWORK | 0 | 1 | 1 | 1 |", data)
        self.assertIn(f"- `tests#F002` ({run_id} round-01): Not a defect.", data)
        p.sdlc("set", "E01-T01", "status=dropped")
        p.sdlc("set", "E01", "status=done")
        out = p.sdlc("status")
        self.assertEqual(p.field(out, "phase"), "retro")
        self.assertNotIn("doc:", out)
        p.write(".sdlc/retro/RETRO.md", "# Retro\n")
        self.assertEqual(p.field(p.sdlc("status"), "phase"), "done")
        p.sdlc("new-cycle", "--mode", "build")
        p.write(".sdlc/cycle.json", '{"cycle": 2, "first_epic": 2}\n')
        self.assertIn("the cycle has no run", p.sdlc("retro", code=2))
        archived = p.root / ".sdlc/archive/001/retro"
        self.assertTrue((archived / "DATA.md").is_file())
        self.assertTrue((archived / "RETRO.md").is_file())


class Install(unittest.TestCase):
    def test_pack_installs_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = CLI.parents[2]
            for skill in repo.glob("sdlc*"):
                if skill.is_dir():
                    shutil.copytree(skill, Path(tmp) / skill.name)
            proc = subprocess.run(["python3", str(Path(tmp) / "sdlc/bin/sdlc"),
                                   "check-install", tmp], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_install_check_requires_the_babysit_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for skill in CLI.parents[2].glob("sdlc*"):
                if skill.is_dir():
                    shutil.copytree(skill, Path(tmp) / skill.name)
            shutil.rmtree(Path(tmp) / "sdlc-babysit")
            proc = subprocess.run(["python3", str(Path(tmp) / "sdlc/bin/sdlc"),
                                   "check-install", tmp], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("missing sdlc-babysit/SKILL.md", proc.stdout)

    def test_install_check_catches_missing_phase_docs_and_their_references(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for skill in CLI.parents[2].glob("sdlc*"):
                if skill.is_dir():
                    shutil.copytree(skill, Path(tmp) / skill.name)
            (Path(tmp) / "sdlc/phases/task.md").unlink()
            with (Path(tmp) / "sdlc/phases/review.md").open("a") as handle:
                handle.write("\nSee `$KIT/references/nothing.md`.\n")
            proc = subprocess.run(["python3", str(Path(tmp) / "sdlc/bin/sdlc"),
                                   "check-install", tmp], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("sdlc-task/SKILL.md: missing $KIT/phases/task.md", proc.stdout)
            self.assertIn("sdlc/phases/review.md: missing $KIT/references/nothing.md", proc.stdout)


if __name__ == "__main__":
    unittest.main()
