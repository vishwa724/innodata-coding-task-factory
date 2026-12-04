"""Turn one feature idea into a validated task (instruction, solution patch, hidden tests).

Loop:  draft -> apply edits -> validate (local) -> spec/test consistency review
       -> on any failure, send the concrete problems back and redraft (bounded).
"""

from __future__ import annotations

import json
import posixpath
import re
from dataclasses import asdict
from pathlib import Path

from .context import file_bundle, related_tests
from .llm import LLM, LLMError, extract_json, extract_tag
from .repo import Workspace
from .spec import FeatureIdea, TaskSpec
from .validate import Report, validate

DRAFT_PROMPT = """\
You are writing one task for an AI-coding benchmark on the open-source project `{repo}`
(release {ref}, commit {commit}). The task asks an agent to implement this feature:

<idea>
{idea}
</idea>

Produce three things.

1. <instruction> - the task statement the agent will read (Markdown). It is the ONLY thing
   the agent sees, so it must specify every behaviour the hidden tests check: exact
   names and signatures of new APIs, defaults, exact error/exception types and any exact
   message text that tests assert, ordering rules and edge cases. Write it like a clear
   issue from a maintainer: motivation in one or two sentences, then numbered required
   behaviours, then constraints (what must not change). Do not mention the hidden tests,
   file names of tests, or how the reference solution is written.

2. <edits> - the reference implementation as search/replace blocks against the source
   files shown below. Use exactly this format for each change:

   <<<<<<< SEARCH src/path/to/file.py
   exact existing lines (copied verbatim, enough to be unique)
   =======
   replacement lines
   >>>>>>> REPLACE

   Only change files under {src_dir}/ (and you may add a CHANGES entry). Never edit the
   existing tests. Keep the project's style, type hints and docstrings.
   Existing tests compare some outputs exactly, so the default behaviour must stay
   byte-for-byte the same: in particular do not add keys to any `to_info_dict()` result,
   and do not change existing help text, reprs or error messages unless the feature is
   opted into.

3. <tests> - a complete pytest module that will be saved as {test_dir}/test_task_feature.py.
   - At least 8 test functions (parametrized cases count) covering the normal path,
     edge cases and error handling of EVERY numbered behaviour in the instruction.
   - Each test must FAIL on the original code and PASS with your implementation. A test
     that would pass on the original code (for example one that only checks an exception
     type that the old code also raises for an unknown keyword argument) is not allowed:
     assert the specific message, value or output instead.
   - Use only pytest, the standard library and the project itself (click.testing.CliRunner
     is fine). No network, no real terminal, no sleeps, no randomness.
   - Import the project as `import {pkg}`; do not import private helpers unless the
     instruction names them.
   - Write plain module-level `def test_...` functions (or `class Test...`), not wrapped
     in a code fence, and make sure the module imports cleanly.

Source files you may change:

{files}

Existing test file, for style reference only:

{style}

Reply with the three blocks <instruction>...</instruction>, <edits>...</edits> and
<tests>...</tests>, and nothing else.
"""

REPAIR_PROMPT = """\
Your previous draft for this task failed automatic validation. Fix it.

<idea>
{idea}
</idea>

<previous_instruction>
{instruction}
</previous_instruction>

<previous_solution_diff>
{diff}
</previous_solution_diff>

<previous_tests>
{tests}
</previous_tests>

<problems>
{problems}
</problems>

The source files at the base commit are:

{files}

Return the full corrected <instruction>, <edits> and <tests>, and nothing else.
The <edits> are applied to the ORIGINAL base-commit files shown above (not to your previous
draft), so include every change the solution needs. Use exactly this format for each change,
with the file path on the SEARCH line:

<<<<<<< SEARCH src/path/to/file.py
exact existing lines
=======
replacement lines
>>>>>>> REPLACE
"""

REVIEW_PROMPT = """\
You review a coding task before it is published. The agent will only see the instruction.
Check whether the hidden tests are fair: every assertion must follow from the instruction
(exact names, messages, values and types must be stated there), and the instruction must not
promise behaviour that no test checks in an important way. The agent also has the repository:
an assertion about behaviour the repository already has, which the instruction says stays
unchanged, is fair. Judge each assertion against the instruction text, quoting it if unsure.
List only the assertions that are not fair. If that list is not empty, "fair" must be false.

<instruction>
{instruction}
</instruction>

<tests>
{tests}
</tests>

Reply with JSON only:
{{"fair": true or false,
  "unspecified_assertions": ["test name: what it asserts that the instruction does not state"],
  "notes": "one or two sentences"}}
"""

# Mutation gate: share of non-equivalent mutants the feature tests must kill.
MIN_KILL_RATIO = 0.8


def _listed(review: dict) -> list[str]:
    """The reviewer's unfair assertions and notes, as repair feedback (any JSON shape)."""
    listed = review.get("unspecified_assertions")
    items = [str(a) for a in listed] if isinstance(listed, list) else []
    return items + ([f"Reviewer notes: {review['notes']}"] if review.get("notes") else [])


def review_passes(review: dict) -> bool:
    """Fairness gate, fail closed: the reviewer must say fair *and* list nothing unfair."""
    listed = review.get("unspecified_assertions")
    return review.get("fair") is True and isinstance(listed, list) and not listed


BLOCK_RE = re.compile(
    r"^<{5,}[ \t]*SEARCH[ \t]*(?P<path>\S*)[ \t]*\n(?P<search>.*?)\n?^={5,}[ \t]*\n"
    r"(?P<replace>.*?)\n?^>{5,}[ \t]*REPLACE[ \t]*$",
    re.S | re.M)
PATH_HINT_RE = re.compile(
    r"""<edit\s+(?:path|file)=["']([^"']+)["']\s*>"""
    r"""|^(?:File|Path):\s*`?([^\s`]+)`?\s*$"""
    r"""|^`?((?:src|lib|include)/[\w./-]+\.\w+)`?:?\s*$""",
    re.M)
XML_EDIT_RE = re.compile(
    r"""<edit\s+(?:path|file)=["'](?P<path>[^"']+)["']\s*>\s*<search>\n?(?P<search>.*?)\n?</search>"""
    r"""\s*<replace>\n?(?P<replace>.*?)\n?</replace>\s*</edit>""", re.S)


def parse_edits(edits: str) -> list[tuple[str, str, str]]:
    """[(path, search, replace)] from the edit blocks in a response.

    Models vary the format, so this accepts: the path on the SEARCH line; the path from a
    preceding <edit path="...">, 'File: path' or bare 'src/...' line; and XML-style
    <edit path><search>..</search><replace>..</replace></edit> blocks.
    """
    out = []
    for m in BLOCK_RE.finditer(edits):
        path = m["path"]
        if not path:
            hints = list(PATH_HINT_RE.finditer(edits, 0, m.start()))
            if hints:
                h = hints[-1]
                path = h.group(1) or h.group(2) or h.group(3)
        out.append((path.strip("`'\""), m["search"], m["replace"]))
    if not out:
        out = [(m["path"], m["search"], m["replace"]) for m in XML_EDIT_RE.finditer(edits)]
    return out


def apply_edits(wt: Path, edits: str, src_dir: str) -> list[str]:
    """Apply search/replace blocks in a worktree. Returns a list of problems (empty if ok)."""
    problems = []
    blocks = parse_edits(edits)
    if not blocks:
        return ["no search/replace blocks found in <edits>"]
    for rel, search, replace in blocks:
        if not rel:
            problems.append("a SEARCH block has no file path")
            continue
        norm = posixpath.normpath(rel)
        if ".." in Path(rel).parts or rel.startswith("/") or \
                not (norm.startswith(src_dir + "/") or norm in ("CHANGES.rst", "CHANGES.md")):
            problems.append(f"edit to {rel} is outside {src_dir}/ and not allowed")
            continue
        rel = norm
        path = wt / rel
        if not path.exists():
            if search.strip():
                problems.append(f"{rel} does not exist")
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(replace + "\n")
            continue
        text = path.read_text()
        count = text.count(search)
        if count == 0 and '\\"' in search:
            # some models JSON-escape quotes inside the blocks
            unesc_s, unesc_r = search.replace('\\"', '"'), replace.replace('\\"', '"')
            if text.count(unesc_s) == 1:
                search, replace, count = unesc_s, unesc_r, 1
        if count == 0:
            problems.append(f"SEARCH text not found in {rel}: {search[:200]!r}")
        elif count > 1:
            problems.append(f"SEARCH text is not unique in {rel} ({count} matches): "
                            f"{search[:200]!r}")
        else:
            path.write_text(text.replace(search, replace, 1))
    for rel in sorted({b[0] for b in blocks if b[0].endswith(".py")}):
        path = wt / rel
        if path.exists():
            try:
                compile(path.read_text(), rel, "exec")
            except SyntaxError as e:
                lines = path.read_text().splitlines()
                ctx = "\n".join(lines[max(0, (e.lineno or 1) - 4):(e.lineno or 1) + 2])
                problems.append(f"after applying the edits, {rel} has a syntax error at line "
                                f"{e.lineno}: {e.msg}\n{ctx}")
    return problems


def _idea_text(idea: FeatureIdea) -> str:
    return json.dumps(asdict(idea), indent=1)


class Author:
    def __init__(self, ws: Workspace, llm: LLM, reviewer: LLM, commit: str,
                 base_ids: list[str], max_attempts: int = 4,
                 min_kill_ratio: float = MIN_KILL_RATIO):
        self.ws, self.llm, self.reviewer = ws, llm, reviewer
        self.commit, self.base_ids = commit, base_ids
        self.max_attempts, self.min_kill_ratio = max_attempts, min_kill_ratio
        p = ws.profile
        self.pkg = Path(p.src_dir).name

    def _files_for(self, idea: FeatureIdea) -> list[str]:
        touches = [t for t in idea.touches if t.startswith(self.ws.profile.src_dir)]
        if f"{self.ws.profile.src_dir}/__init__.py" not in touches:
            touches.append(f"{self.ws.profile.src_dir}/__init__.py")
        return touches

    def build(self, idea: FeatureIdea, log: list[dict]) -> TaskSpec | None:
        p = self.ws.profile
        files = file_bundle(self.ws.clone, self._files_for(idea))
        style = file_bundle(self.ws.clone, related_tests(self.ws.clone, p, idea.touches),
                            limit_chars=30_000)
        prompt = DRAFT_PROMPT.format(repo=p.key, ref=p.base_ref, commit=self.commit,
                                     idea=_idea_text(idea), src_dir=p.src_dir,
                                     test_dir=p.test_dir, pkg=self.pkg, files=files,
                                     style=style)
        spec = TaskSpec(idea=idea, base_commit=self.commit, model=self.llm.spec)
        for attempt in range(1, self.max_attempts + 1):
            spec.attempts = attempt
            try:
                raw = self.llm(prompt, purpose=f"{idea.slug}-draft{attempt}")
            except LLMError as e:
                log.append({"attempt": attempt, "stage": "llm", "problems": [str(e)]})
                continue
            instruction = extract_tag(raw, "instruction") or (spec.instruction or None)
            tests = extract_tag(raw, "tests") or (spec.feature_tests or None)
            edits = extract_tag(raw, "edits")
            if edits is None and "SEARCH" in raw and "REPLACE" in raw:
                edits = raw  # some models drop the <edits> wrapper and send blocks only
            if not (instruction and edits and tests):
                problems = ["response is missing one of <instruction>, <edits>, <tests>"]
                log.append({"attempt": attempt, "stage": "format", "problems": problems})
                prompt = self._repair(idea, spec, "", problems, files)
                continue
            tests = _strip_fence(tests)
            spec.instruction, spec.feature_tests = instruction, tests

            wt = self.ws.worktree(self.commit)
            try:
                problems = apply_edits(wt, edits, p.src_dir)
                patch = self.ws.diff(wt) if not problems else ""
            finally:
                self.ws.drop_worktree(wt)
            if problems:
                log.append({"attempt": attempt, "stage": "edits", "problems": problems})
                prompt = self._repair(idea, spec, "", problems, files)
                continue
            spec.solution_patch = patch

            rep: Report = validate(self.ws, self.commit, patch, tests, self.base_ids)
            entry = {"attempt": attempt, "stage": rep.stage, "problems": rep.problems,
                     "fail_to_pass": len(rep.fail_to_pass),
                     "mutants": [rep.mutants_killed, rep.mutants_total],
                     "survivors": rep.mutant_survivors}
            if not rep.ok:
                log.append(entry)
                prompt = self._repair(idea, spec, patch, [rep.feedback()], files)
                continue
            # Both quality gates are hard: a draft that fails either is repaired while
            # attempts remain and rejected after the last one, never accepted as-is.
            if not rep.mutants_total:
                entry["stage"] = "mutation"
                log.append(entry)
                prompt = self._repair(idea, spec, patch, [
                    "Mutation testing found no hunk of the solution that can be removed on its "
                    "own and changes behaviour, so the tests cannot be checked against a broken "
                    "solution. Split the change into independent hunks of real behaviour."], files)
                continue
            kill = rep.mutants_killed / rep.mutants_total
            if kill < self.min_kill_ratio:
                entry["stage"] = "mutation"
                log.append(entry)
                prompt = self._repair(idea, spec, patch, [
                    "Mutation testing: removing these parts of the solution did not make any "
                    "feature test fail, so the tests do not pin that behaviour. Add assertions "
                    "that would catch each: " + ", ".join(rep.mutant_survivors)], files)
                continue

            review = self._review(spec)
            entry["review"] = review
            if not review_passes(review):
                entry["stage"] = "review"
                log.append(entry)
                prompt = self._repair(idea, spec, patch, [
                    "An independent reviewer found test assertions the instruction does not "
                    "specify. Either state these behaviours precisely in the instruction or "
                    "remove the assertions:"] + _listed(review), files)
                continue

            log.append(entry)
            spec.fail_to_pass = rep.fail_to_pass
            spec.pass_to_pass = rep.pass_to_pass
            spec.validation = {
                "fail_to_pass": len(rep.fail_to_pass),
                "pass_to_pass": len(rep.pass_to_pass),
                "feature_tests_on_base": rep.feature_without_patch,
                "mutants_total": rep.mutants_total,
                "mutants_killed": rep.mutants_killed,
                "mutants_equivalent": rep.mutants_equivalent,
                "mutants_unapplied": rep.mutants_unapplied,
                "mutant_survivors": rep.mutant_survivors,
                "review": review,
            }
            return spec
        return None

    def _repair(self, idea: FeatureIdea, spec: TaskSpec, diff: str, problems: list[str],
                files: str) -> str:
        return REPAIR_PROMPT.format(idea=_idea_text(idea), instruction=spec.instruction,
                                    diff=diff or "(no valid diff was produced)",
                                    tests=spec.feature_tests, problems="\n".join(problems),
                                    files=files)

    def _review(self, spec: TaskSpec) -> dict:
        """Fail closed: an unreadable or unavailable review counts as not fair."""
        last = "no review"
        for _ in range(2):
            try:
                raw = self.reviewer(REVIEW_PROMPT.format(instruction=spec.instruction,
                                                         tests=spec.feature_tests),
                                    purpose=f"{spec.idea.slug}-review")
                out = extract_json(raw)
                if isinstance(out, dict) and isinstance(out.get("fair"), bool):
                    return out
                last = "review reply was not the requested JSON"
            except (LLMError, ValueError) as e:
                last = f"review unavailable: {e}"
        return {"fair": False, "unspecified_assertions": [], "notes": last}


def _strip_fence(code: str) -> str:
    code = code.strip("\n")
    if code.startswith("```"):
        code = code.split("\n", 1)[1]
        if code.rstrip().endswith("```"):
            code = code.rstrip()[:-3]
    return code.rstrip() + "\n"
