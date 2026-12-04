"""Build compact views of the starter repository for the model prompts."""

from __future__ import annotations

import ast
from pathlib import Path

from .profiles import RepoProfile


def _sig(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    try:
        args = ast.unparse(node.args)
    except Exception:  # noqa: BLE001
        args = "..."
    ret = f" -> {ast.unparse(node.returns)}" if node.returns else ""
    return f"def {node.name}({args}){ret}"


def _doc1(node) -> str:  # noqa: ANN001
    doc = ast.get_docstring(node) or ""
    return doc.strip().split("\n\n")[0].replace("\n", " ")[:160]


def api_outline(clone: Path, profile: RepoProfile) -> str:
    """Classes, public methods and functions with signatures and first doc line."""
    out: list[str] = []
    for rel in profile.api_files:
        path = clone / rel
        if not path.exists():
            continue
        tree = ast.parse(path.read_text())
        n_lines = len(path.read_text().splitlines())
        out.append(f"\n## {rel} ({n_lines} lines)")
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                bases = ", ".join(ast.unparse(b) for b in node.bases)
                out.append(f"class {node.name}({bases}):  # {_doc1(node)}")
                for sub in node.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)) and (
                            not sub.name.startswith("_") or sub.name == "__init__"):
                        out.append(f"    {_sig(sub)}")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and \
                    not node.name.startswith("_"):
                out.append(f"{_sig(node)}  # {_doc1(node)}")
    return "\n".join(out)


def file_bundle(clone: Path, rels: list[str], limit_chars: int = 220_000) -> str:
    """Full text of the given files, each wrapped in a <file path=...> block."""
    parts, total = [], 0
    for rel in dict.fromkeys(rels):
        path = clone / rel
        if not path.is_file():
            continue
        text = path.read_text()
        if total + len(text) > limit_chars:
            text = text[: max(0, limit_chars - total)] + "\n# ... (truncated)\n"
        parts.append(f'<file path="{rel}">\n{text}\n</file>')
        total += len(text)
        if total >= limit_chars:
            break
    return "\n\n".join(parts)


def related_tests(clone: Path, profile: RepoProfile, touches: list[str], k: int = 1) -> list[str]:
    """Existing test files most related to the touched modules (for style reference)."""
    tests = sorted((clone / profile.test_dir).glob("test_*.py"))
    picks = []
    for rel in touches:
        stem = Path(rel).stem
        for t in tests:
            if stem in t.stem and t not in picks:
                picks.append(t)
    if not picks:
        picks = [t for t in tests if t.stem in ("test_options", "test_basic")]
    return [str(p.relative_to(clone)) for p in picks[:k]]
