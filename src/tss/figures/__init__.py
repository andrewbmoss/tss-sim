"""Layer: support
WP: WP8
Claims: C1, C2, C3, C4, C5
Status: partial
Requirements: -

Figure regeneration.

``tss figure <name>`` regenerates one figure from a stored result.  Nothing in
this package computes a result; a figure function loads what a study or a
campaign wrote and draws it.  That is the reproducibility promise of Section
4.2: every figure in the dissertation comes from a stored configuration and a
stored result, and rerunning the command reproduces it.

matplotlib is an optional dependency and is imported inside the drawing
functions, never at module scope.  ``import tss`` imports this package in order
to keep the command line working, and it must stay importable on a machine with
no plotting stack.

:func:`regenerate` returns a process exit status rather than raising, because
``tss.cli`` returns it straight to the shell:

    0   the figure was drawn and written
    2   the figure is declared but not yet written; the message says which
        study has to land first
    3   the figure exists but its input result is not on disk; the message
        names the file and the command that writes it
    4   no figure of that name is registered
    5   matplotlib is not installed

Those are distinguished rather than collapsed into a single failure because
they call for four different actions, and a script that reruns the figure set
after a campaign should be able to tell "not written yet" from "you have not
run the study".
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from tss.figures import (  # noqa: F401
    figures,
    glance_limits,
    glance_perf,
    glance_train,
    link_figures,
    style,
    wp7_fn_limit,
)
from tss.figures.figures import (  # noqa: F401
    FIGURES,
    Figure,
    available_figures,
    default_figure_dir,
    register_figure,
)
from tss.figures.illustrate import figs as _illustrative_figures  # noqa: F401,E402

__all__ = [
    "regenerate",
    "pin_set",
    "available_figures",
    "FIGURES",
    "Figure",
    "register_figure",
    "default_figure_dir",
    "style",
]


LATER_PINS = (
    "data/reference/isr_echo_census/",
    "data/reference/wp2_raytrace_v2_rule/",
    "data/reference/wp2_p1_iri3d_lateral/",
    "data/reference/topside_bottomside_link",
)


def pin_set(figure: Figure) -> str:
    """Which pins a figure reads: ``rebaselined``, ``earlier``, ``mixed`` or ``none``.

    ``rebaselined`` means every pinned input is a ``data/reference/wp5_rebaseline_*``, ``wp6_p6b_*``, ``wp6_p6c_*`` or ``wp6_startdefaults_*`` or ``wp7_p3_*`` (run on the new defaults) folder or one of
    :data:`LATER_PINS`, made after the re-baseline under its own name.
    ``earlier`` means the pins were made before the WP5 re-baseline (the studies RESUME.md lists
    as not rerun), so figures of the two sets sit side by side only with this label (code review L-13).
    """
    pinned = [i for i in figure.inputs if "data/reference/" in i]
    if not pinned:
        return "none"
    current = ("data/reference/wp5_rebaseline_", "data/reference/wp6_p6b_", "data/reference/wp6_p6c_", "data/reference/wp6_startdefaults_", "data/reference/wp7_p3_", *LATER_PINS)
    new = [i for i in pinned if any(prefix in i for prefix in current)]
    if len(new) == len(pinned):
        return "rebaselined"
    return "mixed" if new else "earlier"


def regenerate(
    name: str,
    out: str | Path | None = None,
    *,
    stream=None,
    **kwargs: Any,
) -> int:
    """Regenerate one named figure.  Called by ``tss figure``.

    ``name`` of ``"list"`` prints the registry and returns 0, which is how a
    reader finds out what exists without reading this module.
    """
    out_stream = stream if stream is not None else sys.stdout

    if name == "list":
        for figure_name, record in available_figures().items():
            marker = "  " if record["status"] == "implemented" else "* "
            tag = pin_set(FIGURES[figure_name]) if figure_name in FIGURES else "none"
            tag = "" if tag == "none" else f" [{tag} pins]"
            print(f"{marker}{figure_name:26s} {record['description']}{tag}", file=out_stream)
        print(
            "\n* declared but not yet written; the entry names the study that has "
            "to run first.",
            file=out_stream,
        )
        return 0

    figure = FIGURES.get(name)
    if figure is None:
        known = ", ".join(sorted(FIGURES)) or "nothing"
        print(f"no figure named {name!r}; registered: {known}", file=out_stream)
        return 4

    if figure.status != "implemented" or figure.draw is None:
        print(
            f"figure {name!r} is declared but not yet written.\n"
            f"  what it would show: {figure.description}\n"
            f"  it reads:           {', '.join(figure.inputs) or '(unstated)'}\n"
            f"  produced by:        {figure.produced_by or '(unstated)'}",
            file=out_stream,
        )
        return 2

    kind = pin_set(figure)
    if kind in ("earlier", "mixed"):
        print(
            f"note: {name!r} reads {kind} pins, made before the WP5 re-baseline; "
            "RESUME.md lists the studies that were not rerun.",
            file=out_stream,
        )

    target = Path(out) if out is not None else default_figure_dir()
    try:
        written = figure.draw(target, **kwargs)
    except ModuleNotFoundError as exc:
        print(
            f"cannot draw {name!r}: {exc}.  matplotlib is an optional dependency; "
            "install it with `pip install 'tss-sim[figures]'`.",
            file=out_stream,
        )
        return 5
    except FileNotFoundError as exc:
        print(
            f"cannot draw {name!r}: a file it needs is not available ({exc}).\n"
            f"  it is written by: {figure.produced_by or '(unstated)'}",
            file=out_stream,
        )
        return 3

    for path in written:
        print(str(path), file=out_stream)
    return 0
