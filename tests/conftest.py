"""Shared test configuration.

Code review M-03: ``pyproject.toml`` deselects the ``network``, ``matlab`` and
``pharlap`` tests through ``addopts``, but a ``-m`` on the command line, such as
the documented ``pytest -q -m "not slow"``, replaces that expression.  The gate
is therefore repeated here as a skip, so that any marker expression is safe on a
machine without MATLAB, PHaRLAP or a network allowance.
"""

from __future__ import annotations

import os
import shutil

import pytest


def _matlab_present() -> bool:
    return shutil.which("matlab") is not None or bool(os.environ.get("TSS_MATLAB"))


def pytest_collection_modifyitems(config, items):
    skips = {
        "network": (os.environ.get("TSS_NETWORK") != "1", "network test: set TSS_NETWORK=1 to run it"),
        "matlab": (not _matlab_present(), "needs MATLAB on the path (or TSS_MATLAB set)"),
        "pharlap": (not _matlab_present(), "needs MATLAB with PHaRLAP (or TSS_MATLAB set)"),
    }
    for item in items:
        for marker, (skip, reason) in skips.items():
            if skip and marker in item.keywords:
                item.add_marker(pytest.mark.skip(reason=reason))
