"""Write a validated TaskSpec as a Harbor 0.25 task package."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .profiles import RepoProfile
from .repo import RUNTIME
from .spec import TaskSpec

FEATURE_TEST_NAME = "test_task_feature.py"

DOCKERFILE = """\
FROM {base_image}

# less: click's pager tests call it, so with it the whole existing suite passes in here.
RUN apt-get update \\
 && apt-get install -y --no-install-recommends git ca-certificates less \\
 && rm -rf /var/lib/apt/lists/*

# The repository at the task's base commit. All existing tests pass here.
RUN git clone --quiet {url} /app \\
 && cd /app \\
 && git checkout --quiet {commit} \\
 && git config --global --add safe.directory /app
WORKDIR /app
{install}
"""

SOLVE_SH = """\
#!/bin/bash
# Reference implementation for this task, applied as a patch to the base commit.
set -euo pipefail
cd /app
git apply --whitespace=nowarn /solution/solution.patch
"""

TEST_SH = """\
#!/bin/bash
# Restores the original tests, adds the hidden feature tests and writes the reward.
set -uo pipefail
mkdir -p /logs/verifier
cd /app
python /tests/grade.py || echo 0 > /logs/verifier/reward.txt
"""

TASK_TOML = """\
schema_version = "1.4"
artifacts = []

[task]
name = "{name}"
version = "1.0.0"
description = {description}
authors = []
keywords = {keywords}

[metadata]
author_name = "Innodata Task Factory"
author_email = "unknown"
difficulty = "medium"
category = "software_engineering"
tags = {keywords}
expert_time_estimate_min = 30.0
junior_time_estimate_min = 120.0
task_type = "feature"
feature_category = "{category}"
repository = "{repo_url}"
repository_name = "{repo_key}"
base_ref = "{base_ref}"
base_commit = "{commit}"
license = "{license}"
language = "{language}"
test_runner = "pytest"
fail_to_pass_count = {f2p}
pass_to_pass_count = {p2p}
generator = "factory {version}"
generator_model = "{model}"

[verifier]
timeout_sec = 900.0
environment_mode = "separate"

# After the agent finishes, its changes are captured as a patch. The verifier runs
# in a fresh copy of the environment and applies that patch to the base commit.
[[verifier.collect]]
command = "mkdir -p /logs/artifacts && cd /app && git add -A && git diff --cached --binary {commit} > /logs/artifacts/agent.patch"
timeout_sec = 120.0

[verifier.env]

[agent]
timeout_sec = 1800.0

[environment]
network_mode = "public"
build_timeout_sec = 900.0
os = "linux"
mcp_servers = []

[environment.env]

[solution.env]
"""


# Appended to every instruction: the grader applies only source changes (see runtime/grade.py).
GRADING_NOTE = ("\n---\n\nGrading note: only your changes under `{src_dir}/` are applied before the "
                "hidden tests run. Changes to tests, test configuration or any other file are ignored.\n")

def _toml_str(s: str) -> str:
    return json.dumps(s)  # JSON string literals are valid TOML basic strings


def write_task(spec: TaskSpec, profile: RepoProfile, out_root: Path, version: str) -> Path:
    name = f"innodata/{profile.key}-{spec.idea.slug}"
    task_dir = out_root / f"{profile.key}-{spec.idea.slug}"
    if task_dir.exists():
        shutil.rmtree(task_dir)
    (task_dir / "environment").mkdir(parents=True)
    (task_dir / "solution").mkdir()
    (task_dir / "tests").mkdir()

    install = "\n".join(f"RUN {line}" for line in profile.install)
    (task_dir / "environment" / "Dockerfile").write_text(DOCKERFILE.format(
        base_image=profile.base_image, url=profile.url, commit=spec.base_commit,
        install=install))

    (task_dir / "instruction.md").write_text(
        spec.instruction.rstrip() + "\n" + GRADING_NOTE.format(src_dir=profile.src_dir))

    (task_dir / "solution" / "solution.patch").write_text(spec.solution_patch)
    solve = task_dir / "solution" / "solve.sh"
    solve.write_text(SOLVE_SH)
    solve.chmod(0o755)

    tests = task_dir / "tests"
    (tests / FEATURE_TEST_NAME).write_text(spec.feature_tests)
    (tests / "fail_to_pass.json").write_text(json.dumps(spec.fail_to_pass, indent=1))
    (tests / "pass_to_pass.json").write_text(json.dumps(spec.pass_to_pass, indent=1))
    (tests / "task_meta.json").write_text(json.dumps({
        "base_commit": spec.base_commit,
        "test_dir": profile.test_dir,
        "src_dir": profile.src_dir,
        "feature_test_path": f"{profile.test_dir}/{FEATURE_TEST_NAME}",
    }, indent=1))
    shutil.copy(RUNTIME / "grade.py", tests / "grade.py")
    shutil.copy(RUNTIME / "grade_plugin.py", tests / "grade_plugin.py")
    test_sh = tests / "test.sh"
    test_sh.write_text(TEST_SH)
    test_sh.chmod(0o755)

    keywords = [profile.key, profile.language, spec.idea.category, "feature"]
    (task_dir / "task.toml").write_text(TASK_TOML.format(
        name=name, description=_toml_str(spec.idea.title), keywords=json.dumps(keywords),
        category=spec.idea.category, repo_url=profile.url.removesuffix(".git"),
        repo_key=profile.key, base_ref=profile.base_ref, commit=spec.base_commit,
        license=profile.license, language=profile.language, f2p=len(spec.fail_to_pass),
        p2p=len(spec.pass_to_pass), version=version, model=spec.model or "unknown"))
    return task_dir
