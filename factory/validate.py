"""Local (host-side) validation of a candidate task before it is packaged.

Checks, in order:
  1. the solution patch applies cleanly to the base commit;
  2. with the patch, every feature test passes and the whole existing suite passes;
  3. without the patch, every feature test fails (so the nop run will score 0.0);
  4. mutation check: removing any single hunk of the solution makes at least one
     feature test fail (tests actually pin the behaviour, not just the import).
"""

from __future__ import annotations

import ast
import re
import shutil
from dataclasses import dataclass, field

from .package import FEATURE_TEST_NAME
from .repo import Workspace

OK = {"passed", "skipped", "xfailed"}


@dataclass
class Report:
    ok: bool = False
    stage: str = ""
    problems: list[str] = field(default_factory=list)
    fail_to_pass: list[str] = field(default_factory=list)
    pass_to_pass: list[str] = field(default_factory=list)
    feature_with_patch: dict = field(default_factory=dict)
    feature_without_patch: dict = field(default_factory=dict)
    mutants_total: int = 0
    mutants_killed: int = 0
    mutants_equivalent: int = 0
    mutants_unapplied: int = 0
    mutant_survivors: list[str] = field(default_factory=list)
    log_excerpt: str = ""

    def feedback(self) -> str:
        """Short text handed back to the generator for a repair attempt."""
        parts = [f"Validation failed at stage: {self.stage}"]
        parts += [f"- {p}" for p in self.problems[:15]]
        if self.log_excerpt:
            parts.append("Test output (truncated):\n" + self.log_excerpt[-4000:])
        return "\n".join(parts)


def split_hunks(patch: str) -> list[tuple[str, list[str]]]:
    """Return [(file_header, [hunk, ...]), ...] for a unified diff."""
    files: list[tuple[str, list[str]]] = []
    for chunk in re.split(r"(?m)^(?=diff --git )", patch):
        if not chunk.strip():
            continue
        head, *hunks = re.split(r"(?m)^(?=@@ )", chunk)
        files.append((head, hunks))
    return files


def drop_hunk(patch: str, fi: int, hi: int) -> str:
    out = []
    for i, (head, hunks) in enumerate(split_hunks(patch)):
        keep = [h for j, h in enumerate(hunks) if not (i == fi and j == hi)]
        if keep:
            out.append(head + "".join(keep))
    return "".join(out)


def code_shape(source: str) -> str:
    """AST dump with docstrings and bare annotations removed.

    Two sources with the same shape behave the same, so a mutant whose shape equals the
    full solution's is an equivalent mutant (it only dropped documentation or typing)."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return f"<syntax error>{hash(source)}"
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if not isinstance(body, list):
            continue
        new = []
        for i, stmt in enumerate(body):
            if (i == 0 and isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)
                    and isinstance(stmt.value.value, str)):
                continue  # docstring
            if isinstance(stmt, ast.AnnAssign) and stmt.value is None:
                continue  # bare annotation, e.g. "name: int" in a class body
            new.append(stmt)
        node.body = new or [ast.Pass()]
    return ast.dump(tree, annotate_fields=False)


def _feature_ids(results: dict[str, str]) -> dict[str, str]:
    return {k: v for k, v in results.items() if FEATURE_TEST_NAME in k}


def validate(ws: Workspace, base_commit: str, patch: str, feature_tests: str,
             base_ids: list[str], mutation: bool = True) -> Report:
    rep = Report()
    test_rel = f"{ws.profile.test_dir}/{FEATURE_TEST_NAME}"
    wt = ws.worktree(base_commit)
    try:
        ok, err = ws.apply_patch(wt, patch)
        if not ok:
            rep.stage, rep.problems = "apply", [f"git apply failed: {err.strip()[:800]}"]
            return rep
        if any(p.startswith(ws.profile.test_dir + "/") for p in _touched(patch)):
            rep.stage = "patch-scope"
            rep.problems = ["solution patch must not modify existing tests; put tests in the "
                            "feature test file only"]
            return rep

        (wt / test_rel).write_text(feature_tests)
        with_patch, log = ws.run_tests(wt, [ws.profile.test_dir])
        feat = _feature_ids(with_patch)
        rep.feature_with_patch = feat
        if not with_patch:
            rep.stage, rep.log_excerpt = "crash", log
            rep.problems = ["the test run produced no results (pytest could not start: "
                            "see the output for an import or syntax error)"]
            return rep
        collect_errs = [k for k in with_patch if k.startswith("COLLECT::")]
        if collect_errs:
            rep.stage, rep.log_excerpt = "collect", log
            rep.problems = [f"collection error in {k[9:]}" for k in collect_errs]
            return rep
        if len(feat) < 4:
            rep.stage, rep.log_excerpt = "too-few-tests", log
            rep.problems = [f"only {len(feat)} feature tests collected; need at least 4"]
            return rep
        bad_feat = [k for k, v in feat.items() if v != "passed"]
        broken = [t for t in base_ids if with_patch.get(t) not in OK]
        if bad_feat or broken:
            rep.stage, rep.log_excerpt = "with-patch", log
            rep.problems = ([f"feature test does not pass with the solution: {t} ({feat[t]})"
                             for t in bad_feat]
                            + [f"existing test broken by the solution: {t}" for t in broken[:10]])
            return rep
        rep.pass_to_pass = [t for t in base_ids if with_patch.get(t) == "passed"]

        # Without the patch: every feature test must fail.
        sh_reset(ws, wt, base_commit)
        (wt / test_rel).write_text(feature_tests)
        without, log2 = ws.run_tests(wt, [test_rel])
        feat0 = _feature_ids(without)
        rep.feature_without_patch = feat0
        passing_on_base = [k for k in feat if feat0.get(k) == "passed"]
        if passing_on_base:
            rep.stage, rep.log_excerpt = "without-patch", log2
            rep.problems = [f"feature test already passes before the change (not a "
                            f"fail-to-pass test): {t}" for t in passing_on_base]
            return rep
        rep.fail_to_pass = sorted(feat)

        if mutation:
            survivors = []
            files = split_hunks(patch)
            # Shape of every changed source file in the full solution, to spot
            # equivalent mutants (docstring- or annotation-only hunks).
            sh_reset(ws, wt, base_commit)
            ws.apply_patch(wt, patch)
            src_files = [h.splitlines()[0].split(" b/")[-1] for h, _ in files]
            full_shape = {p: code_shape((wt / p).read_text()) for p in src_files
                          if p.endswith(".py") and (wt / p).exists()}
            for fi, (head, hunks) in enumerate(files):
                path = head.splitlines()[0].split(" b/")[-1]
                if not (path.startswith(ws.profile.src_dir) and path.endswith(".py")):
                    continue  # only mutate source code, not docs or changelog
                for hi in range(len(hunks)):
                    mutant = drop_hunk(patch, fi, hi)
                    sh_reset(ws, wt, base_commit)
                    applied, _ = ws.apply_patch(wt, mutant) if mutant else (True, "")
                    if not applied:
                        # A later hunk depends on this one's lines: there is no program to
                        # test, so the mutant is neither killed nor surviving.
                        rep.mutants_unapplied += 1
                        continue
                    if (wt / path).exists() and \
                            code_shape((wt / path).read_text()) == full_shape.get(path):
                        rep.mutants_equivalent += 1  # behaviour-neutral hunk; not counted
                        continue
                    rep.mutants_total += 1
                    (wt / test_rel).write_text(feature_tests)
                    res, _ = ws.run_tests(wt, [test_rel])
                    if all(res.get(t) == "passed" for t in rep.fail_to_pass):
                        survivors.append(f"{path} hunk {hi + 1}")
                    else:
                        rep.mutants_killed += 1
            rep.mutant_survivors = survivors
        rep.ok, rep.stage = True, "passed"
        return rep
    finally:
        ws.drop_worktree(wt)


def sh_reset(ws: Workspace, wt, commit: str) -> None:
    from .repo import sh
    sh(["git", "reset", "--hard", "--quiet", commit], cwd=wt)
    sh(["git", "clean", "-fdq"], cwd=wt)


def _touched(patch: str) -> list[str]:
    return re.findall(r"(?m)^\+\+\+ b/(\S+)", patch)


def base_test_ids(ws: Workspace, base_commit: str) -> list[str]:
    wt = ws.worktree(base_commit)
    try:
        res, log = ws.run_tests(wt, [ws.profile.test_dir])
        if not res or log == "TIMEOUT":  # fail closed: no results is not a green suite
            raise RuntimeError(f"existing suite produced no results at the base commit\n{log[-2000:]}")
        bad = [k for k, v in res.items() if v not in OK]
        if bad:
            raise RuntimeError(f"base commit does not pass its own tests: {bad[:5]}\n{log[-2000:]}")
        return sorted(res)
    finally:
        shutil.rmtree(wt / ".pytest_cache", ignore_errors=True)
        ws.drop_worktree(wt)
