"""Pytest plugin used by the verifier: records the outcome of every test node id.

Loaded with ``-p grade_plugin`` and ``PYTHONPATH=/tests``. Writes a JSON map
``{nodeid: outcome}`` to the path in ``GRADE_RESULTS``.
"""

from __future__ import annotations

import json
import os

_results: dict[str, str] = {}


def pytest_runtest_logreport(report):  # noqa: ANN001
    nodeid = report.nodeid
    if report.when == "setup" and report.outcome != "passed":
        # skipped in setup, or errored in setup
        _results[nodeid] = "skipped" if report.skipped else "error"
        return
    if report.when == "call":
        if hasattr(report, "wasxfail"):
            _results[nodeid] = "xfailed" if report.skipped else "xpassed"
        else:
            _results[nodeid] = report.outcome
        return
    if report.when == "teardown" and report.failed:
        _results[nodeid] = "error"


def pytest_collectreport(report):  # noqa: ANN001
    if report.failed:
        _results[f"COLLECT::{report.nodeid}"] = "error"


def pytest_sessionfinish(session, exitstatus):  # noqa: ANN001, ARG001
    path = os.environ.get("GRADE_RESULTS")
    if path:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(_results, f, indent=1, sort_keys=True)
