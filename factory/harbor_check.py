"""Run the official validation matrix (nop and oracle) on a packaged task with Harbor."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

EXPECTED = {"nop": 0.0, "oracle": 1.0}


def harbor_bin() -> str:
    local = Path(sys.executable).parent / "harbor"
    return str(local) if local.exists() else (shutil.which("harbor") or "harbor")


def lint(task_dir: Path) -> tuple[bool, str]:
    proc = subprocess.run([harbor_bin(), "lint", str(task_dir)], capture_output=True, text=True)
    return proc.returncode == 0, (proc.stdout + proc.stderr)


def run_agent(task_dir: Path, agent: str, out_dir: Path, timeout: int = 1800) -> dict:
    """harbor run -p <task_dir> -a <agent> -k 1 -o <out_dir> --no-delete -y"""
    out_dir.mkdir(parents=True, exist_ok=True)
    before = {p for p in out_dir.iterdir()}
    cmd = [harbor_bin(), "run", "-p", str(task_dir), "-a", agent, "-k", "1",
           "-o", str(out_dir), "--no-delete", "-y", "-q"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    new = sorted({p for p in out_dir.iterdir()} - before, key=lambda p: p.stat().st_mtime)
    job_dir = new[-1] if new else None
    reward = None
    grading = None
    if job_dir:
        rewards = list(job_dir.rglob("verifier/reward.txt"))
        if rewards:
            try:
                reward = float(rewards[0].read_text().strip())
            except ValueError:
                reward = None
            g = rewards[0].parent / "grading.json"
            grading = json.loads(g.read_text()) if g.exists() else None
    return {
        "agent": agent,
        "command": " ".join(cmd),
        "exit_code": proc.returncode,
        "job_dir": str(job_dir) if job_dir else None,
        "reward": reward,
        "expected": EXPECTED.get(agent),
        "ok": reward is not None and reward == EXPECTED.get(agent),
        "grading": grading,
        "stdout_tail": proc.stdout[-1500:],
        "stderr_tail": proc.stderr[-1500:],
    }


def matrix(task_dir: Path, out_dir: Path) -> dict:
    results = {a: run_agent(task_dir, a, out_dir / a) for a in ("nop", "oracle")}
    return {"task": task_dir.name, "ok": all(r["ok"] for r in results.values()),
            "runs": results}
