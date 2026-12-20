"""Code review M-12: importing the package must not pull in the heavy or optional libraries.

CONTRIBUTING.md keeps ``matplotlib``, ``pandas``, ``requests``, ``h5py`` and the
like out of module scope, so that ``import tss`` and ``tss --help`` stay fast and a
machine without them can still run the contract suite.  ``scipy`` is a declared
dependency and is allowed at module scope.  The check runs in a subprocess so that
a module already imported by another test cannot hide a violation.
"""

from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"

#: Packages that must be imported inside the function that uses them.
BLOCKED = ("matplotlib", "pandas", "requests", "h5py", "netCDF4", "ppigrf", "spacepy", "astropy")

_PROGRAM = textwrap.dedent(
    """
    import importlib, pkgutil, sys

    sys.path.insert(0, {src!r})
    BLOCKED = set({blocked!r})

    class Blocker:
        def find_spec(self, name, path=None, target=None):
            if name.split(".")[0] in BLOCKED:
                raise ImportError("blocked at module scope: " + name)

    sys.meta_path.insert(0, Blocker())
    import tss

    failures = []
    for info in pkgutil.walk_packages(tss.__path__, "tss."):
        try:
            importlib.import_module(info.name)
        except Exception as exc:  # noqa: BLE001 - reported below
            failures.append(info.name + ": " + str(exc))
    print("\\n".join(failures))
    sys.exit(1 if failures else 0)
    """
)


def test_no_module_imports_an_optional_library_at_module_scope():
    done = subprocess.run(
        [sys.executable, "-I", "-c", _PROGRAM.format(blocked=BLOCKED, src=str(SRC))],
        capture_output=True, text=True, timeout=300,
    )
    assert done.returncode == 0, "modules that import a heavy library at module scope:\n" + done.stdout + done.stderr
