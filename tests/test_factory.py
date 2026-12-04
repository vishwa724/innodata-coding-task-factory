"""Unit tests for the factory's own safety logic. No Docker, network or model needed.

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from factory.author import MIN_KILL_RATIO, apply_edits, parse_edits, review_passes  # noqa: E402
from factory.harbor_check import EXPECTED, TAMPER_PATCH  # noqa: E402
from factory.llm import extract_json, extract_tag  # noqa: E402
from factory.package import GRADING_NOTE  # noqa: E402
from factory.validate import code_shape, drop_hunk, split_hunks  # noqa: E402

TWO_HUNKS = """\
diff --git a/src/click/a.py b/src/click/a.py
--- a/src/click/a.py
+++ b/src/click/a.py
@@ -1,3 +1,4 @@
 one = 1
+two = 2
 three = 3
 four = 4
@@ -10,3 +11,4 @@
 ten = 10
+eleven = 11
 twelve = 12
 thirteen = 13
"""


def block(path: str, search: str, replace: str) -> str:
    return f"<<<<<<< SEARCH {path}\n{search}=======\n{replace}>>>>>>> REPLACE\n"


class EditPaths(unittest.TestCase):
    def setUp(self):
        self.wt = Path(tempfile.mkdtemp())
        (self.wt / "src/click").mkdir(parents=True)
        (self.wt / "src/click/a.py").write_text("x = 1\n")

    def test_source_edit_applies(self):
        self.assertEqual(apply_edits(self.wt, block("src/click/a.py", "x = 1\n", "x = 2\n"),
                                     "src/click"), [])
        self.assertEqual((self.wt / "src/click/a.py").read_text(), "x = 2\n")

    def test_new_source_file_allowed(self):
        self.assertEqual(apply_edits(self.wt, block("src/click/new.py", "", "y = 1\n"),
                                     "src/click"), [])

    def test_escapes_and_tests_rejected(self):
        for path in ("src/click/../../conftest.py", "/etc/x.py", "tests/test_a.py",
                     "conftest.py", "pyproject.toml"):
            problems = apply_edits(self.wt, block(path, "", "z = 1\n"), "src/click")
            self.assertTrue(problems and "not allowed" in problems[0], path)
        self.assertFalse((self.wt.parent / "conftest.py").exists())
        self.assertFalse((self.wt / "conftest.py").exists())

    def test_missing_search_text_reported(self):
        problems = apply_edits(self.wt, block("src/click/a.py", "nope\n", "x\n"), "src/click")
        self.assertTrue(problems)

    def test_parse_edits_reads_path(self):
        self.assertEqual(parse_edits(block("src/click/a.py", "x = 1\n", "x = 2\n"))[0][0],
                         "src/click/a.py")


class Gates(unittest.TestCase):
    def test_review_must_be_fair_and_list_nothing(self):
        self.assertTrue(review_passes({"fair": True, "unspecified_assertions": []}))
        self.assertFalse(review_passes({"fair": True, "unspecified_assertions": ["t: x"]}))
        self.assertFalse(review_passes({"fair": False, "unspecified_assertions": []}))
        self.assertFalse(review_passes({"fair": "true", "unspecified_assertions": []}))
        self.assertFalse(review_passes({"fair": True}))
        self.assertFalse(review_passes({}))

    def test_kill_ratio(self):
        self.assertEqual(MIN_KILL_RATIO, 0.8)

    def test_expected_rewards(self):
        self.assertEqual(EXPECTED, {"nop": 0.0, "oracle": 1.0, "tamper": 0.0, "tamper-src": 0.0})


class Mutants(unittest.TestCase):
    def test_split_and_drop(self):
        files = split_hunks(TWO_HUNKS)
        self.assertEqual(len(files), 1)
        self.assertEqual(len(files[0][1]), 2)
        mutant = drop_hunk(TWO_HUNKS, 0, 0)
        self.assertNotIn("+two = 2", mutant)
        self.assertIn("+eleven = 11", mutant)

    def test_equivalent_shape_ignores_docstrings_and_bare_annotations(self):
        a = 'def f(x):\n    """Doc."""\n    return x\n\nclass C:\n    n: int\n    m = 1\n'
        b = "def f(x):\n    return x\n\nclass C:\n    m = 1\n"
        self.assertEqual(code_shape(a), code_shape(b))
        self.assertNotEqual(code_shape(b), code_shape(b.replace("return x", "return -x")))


class ModelReplies(unittest.TestCase):
    def test_extract_tag_and_json(self):
        self.assertEqual(extract_tag("a <edits>\nX\n</edits> b", "edits").strip(), "X")
        self.assertEqual(extract_json('note ```json\n{"fair": true}\n```')["fair"], True)


class ModelTimeout(unittest.TestCase):
    def test_timeout_kills_helpers_holding_the_pipes(self):
        # `opencode run` leaves helper processes holding stdout; the call must still time out.
        import os
        import time
        from factory.llm import LLM
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d) / "opencode"
            fake.write_text("#!/bin/sh\n(sleep 30; echo late) &\nsleep 30\n")
            fake.chmod(0o755)
            old = os.environ["PATH"]
            os.environ["PATH"] = f"{d}:{old}"
            try:
                start = time.time()
                with self.assertRaises(subprocess.TimeoutExpired):
                    LLM("opencode:x/y", timeout=1)._opencode("hi")
                self.assertLess(time.time() - start, 15)
            finally:
                os.environ["PATH"] = old


class Grader(unittest.TestCase):
    """runtime/grade.py applies only src/ changes: a conftest-only patch changes nothing."""

    def git(self, *args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)

    def test_include_keeps_only_source_changes(self):
        repo = Path(tempfile.mkdtemp())
        self.git("init", "-q", cwd=repo)
        (repo / "src/click/sub").mkdir(parents=True)
        (repo / "tests").mkdir()
        (repo / "src/click/a.py").write_text("a\n")
        (repo / "src/click/sub/b.py").write_text("b\n")
        (repo / "tests/t.py").write_text("t\n")
        self.git("add", "-A", cwd=repo)
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base", cwd=repo)
        (repo / "src/click/sub/b.py").write_text("b\nb2\n")
        (repo / "tests/t.py").write_text("t\nt2\n")
        (repo / "conftest.py").write_text("hook\n")
        self.git("add", "-A", cwd=repo)
        patch = self.git("diff", "--cached", cwd=repo).stdout
        self.git("reset", "-q", "--hard", cwd=repo)
        self.git("clean", "-fdq", cwd=repo)
        p = repo / "agent.patch"
        p.write_text(patch)
        self.git("apply", "--include=src/click/*", str(p), cwd=repo)
        self.assertEqual((repo / "src/click/sub/b.py").read_text(), "b\nb2\n")
        self.assertEqual((repo / "tests/t.py").read_text(), "t\n")
        self.assertFalse((repo / "conftest.py").exists())

    def test_grader_uses_src_dir_and_tamper_patch_is_outside_it(self):
        grade = (ROOT / "factory/runtime/grade.py").read_text()
        self.assertIn('f"--include={src_dir}/*"', grade)
        self.assertIn("source_only(", grade)
        self.assertIn("diff --git a/conftest.py", TAMPER_PATCH)
        self.assertIn("src/click", GRADING_NOTE.format(src_dir="src/click"))


def load_grader():
    import importlib.util
    spec = importlib.util.spec_from_file_location("grade", ROOT / "factory/runtime/grade.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class GraderFilter(unittest.TestCase):
    """source_only keeps a file section only if every path in it is under src_dir."""

    def setUp(self):
        self.source_only = load_grader().source_only

    def test_renames_checked_at_both_ends(self):
        patch = ("diff --git a/pyproject.toml b/src/click/config.toml\n"
                 "similarity index 100%\nrename from pyproject.toml\nrename to src/click/config.toml\n"
                 "diff --git a/src/click/a.py b/src/click/a.py\n--- a/src/click/a.py\n+++ b/src/click/a.py\n"
                 "@@ -1 +1 @@\n-a\n+b\n"
                 "diff --git a/conftest.py b/conftest.py\nnew file mode 100644\n--- /dev/null\n"
                 "+++ b/conftest.py\n@@ -0,0 +1 @@\n+x\n")
        kept, ignored = self.source_only(patch, "src/click")
        self.assertIn("src/click/a.py", kept)
        self.assertNotIn("pyproject.toml", kept)
        self.assertNotIn("conftest.py", kept)
        self.assertEqual(ignored, ["conftest.py", "pyproject.toml"])

    def test_quoted_paths_dropped(self):
        kept, ignored = self.source_only('diff --git "a/src/click/x y.py" "b/src/click/x y.py"\n',
                                         "src/click")
        self.assertEqual(kept, "")
        self.assertTrue(ignored)


class Baseline(unittest.TestCase):
    def test_image_must_pass_every_host_test(self):
        from factory.container import check_baseline
        self.assertEqual(check_baseline(["a", "b"], {"a": "passed", "b": "skipped"})
                         ["container_failing"], [])
        with self.assertRaises(RuntimeError):
            check_baseline(["a", "b"], {"a": "passed", "b": "failed"})
        with self.assertRaises(RuntimeError):
            check_baseline(["a", "b"], {"a": "passed"})


class PublishedTasks(unittest.TestCase):
    """Every published package has the files the guide asks for and a 40-char base commit."""

    def test_packages(self):
        tasks = sorted((ROOT / "output/run-submission/tasks").glob("*/task.toml"))
        if not tasks:
            self.skipTest("no output/run-submission/tasks yet")
        for toml in tasks:
            t = toml.parent
            for rel in ("instruction.md", "solution/solution.patch", "solution/solve.sh",
                        "tests/test.sh", "tests/grade.py", "tests/fail_to_pass.json",
                        "tests/pass_to_pass.json", "environment/Dockerfile"):
                self.assertTrue((t / rel).exists(), f"{t.name}: {rel}")
            self.assertRegex(toml.read_text(), r'base_commit\s*=\s*"[0-9a-f]{40}"')
            meta = json.loads((t / "tests/task_meta.json").read_text())
            self.assertEqual(meta.get("src_dir"), "src/click", t.name)
            f2p = json.loads((t / "tests/fail_to_pass.json").read_text())
            p2p = json.loads((t / "tests/pass_to_pass.json").read_text())
            self.assertTrue(f2p and p2p and not set(f2p) & set(p2p), t.name)


if __name__ == "__main__":
    unittest.main()
