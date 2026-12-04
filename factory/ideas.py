"""Feature-idea generation and selection.

Variation is enforced structurally, not left to the model's taste:
  * every idea belongs to one variation axis, and the selected set uses distinct axes;
  * selected ideas must differ in the primary source file they change, or in the
    public API they add (no two ideas may introduce the same new name);
  * a lexical similarity check rejects near-duplicates in summary and behaviours;
  * every new API name an idea introduces is searched for in the latest upstream
    source, so features that already exist upstream are dropped.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .llm import LLM, extract_json
from .spec import FeatureIdea

AXES = {
    "parameter-types": "new or extended ParamType behaviour (conversion, validation, ranges, choices)",
    "option-semantics": "how options/arguments are declared, defaulted, combined or constrained",
    "help-output": "help text, usage lines, formatting and documentation output",
    "invocation-context": "Context, command/group dispatch, chaining, callbacks and lifecycle",
    "testing-utilities": "click.testing CliRunner and Result features for testing CLIs",
    "shell-completion": "shell completion items, sources and behaviour",
    "terminal-ui": "termui helpers: prompts, confirmation, progress, styling, echo",
    "errors-and-exit": "exception types, error messages, exit codes and their reporting",
}

IDEA_PROMPT = """\
You design realistic feature-development tasks for an AI-coding benchmark built on the
open-source project `{repo}` at release {ref}. A task asks a coding agent to implement a
new feature or change an existing behaviour. Bug fixes are out of scope.

Below is an outline of the project's public API.

<api>
{api}
</api>

Propose {n} feature ideas, one for each of these variation axes, in this order:
{axes}

Requirements for every idea:
- It is a plausible feature request a maintainer could accept: useful, small-to-medium
  (roughly 20-150 changed lines of source), and consistent with the existing design.
- It does NOT already exist in the project and is not a bug fix.
- Its behaviour is fully specifiable and testable with plain pytest and click.testing,
  without network access, real terminals, timing, randomness or external programs.
- It must not change the documented behaviour that existing tests rely on: the new
  behaviour is opt-in (new parameter, new method, new class) or clearly additive.
- Ideas must be substantively different from each other: different behaviour and
  different code paths, not the same mechanism applied to different names.
- No security exploits, network calls or credential handling.

Reply with a JSON array only. Each element:
{{
  "slug": "short-kebab-case-id",
  "title": "imperative one-line title",
  "category": "<axis key exactly as given>",
  "summary": "two or three sentences describing the feature from the user's side",
  "touches": ["src/... files expected to change"],
  "new_api_names": ["new public identifiers or keyword arguments this introduces"],
  "behaviours": ["5 to 8 concrete, testable behaviours, including edge cases and errors"]
}}
"""


def propose(llm: LLM, repo: str, ref: str, api: str, axes: list[str]) -> list[dict]:
    axes_text = "\n".join(f"- {a}: {AXES[a]}" for a in axes)
    raw = llm(IDEA_PROMPT.format(repo=repo, ref=ref, api=api, n=len(axes), axes=axes_text),
              purpose="ideas")
    ideas = extract_json(raw)
    if not isinstance(ideas, list):
        raise ValueError("idea response is not a list")
    return ideas


def exists_upstream(clone: Path, upstream: str, src_dir: str, names: list[str]) -> list[str]:
    """Return the new_api_names that already appear in the upstream source at `upstream`."""
    found = []
    for name in names:
        ident = re.sub(r"[^A-Za-z0-9_]", "", name.split("(")[0].split(".")[-1].split("=")[0])
        # Plain short words ("step", "limit") match unrelated code; only check
        # identifiers specific enough to be meaningful.
        if not ("_" in ident.strip("_") or re.search(r"[a-z][A-Z]", ident) or len(ident) >= 10):
            continue
        proc = subprocess.run(["git", "grep", "-q", "-w", ident, upstream, "--", src_dir],
                              cwd=clone, capture_output=True)
        if proc.returncode == 0:
            found.append(ident)
    return found


def _tokens(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z_]{4,}", s.lower())}


def similarity(a: dict, b: dict) -> float:
    ta = _tokens(a["summary"] + " " + " ".join(a.get("behaviours", [])))
    tb = _tokens(b["summary"] + " " + " ".join(b.get("behaviours", [])))
    return len(ta & tb) / max(1, len(ta | tb))


def select(candidates: list[dict], clone: Path, upstream: str, src_dir: str, want: int,
           max_sim: float = 0.35) -> tuple[list[FeatureIdea], list[dict]]:
    chosen: list[dict] = []
    rejected: list[dict] = []
    for c in candidates:
        why = None
        if c.get("category") not in AXES:
            why = f"unknown category {c.get('category')!r}"
        elif any(c["category"] == x["category"] for x in chosen):
            why = "category already used"
        elif hits := exists_upstream(clone, upstream, src_dir, c.get("new_api_names", [])):
            why = f"new names already exist upstream: {hits}"
        elif any(set(c.get("new_api_names", [])) & set(x.get("new_api_names", []))
                 for x in chosen):
            why = "shares a new API name with an already selected idea"
        else:
            for x in chosen:
                s = similarity(c, x)
                if s > max_sim:
                    why = f"too similar to {x['slug']} (similarity {s:.2f})"
                    break
        if why:
            rejected.append({"slug": c.get("slug"), "reason": why})
            continue
        chosen.append(c)
        if len(chosen) == want:
            break
    ideas = [FeatureIdea(slug=re.sub(r"[^a-z0-9-]", "", c["slug"].lower())[:40],
                         title=c["title"], category=c["category"], summary=c["summary"],
                         touches=c.get("touches", []), behaviours=c.get("behaviours", []))
             for c in chosen]
    return ideas, rejected
