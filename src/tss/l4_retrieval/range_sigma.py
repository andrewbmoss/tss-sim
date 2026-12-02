"""Layer: L4
WP: WP6
Claims: C2
Status: implemented
Requirements: INS-05, SCI-18

The classes and the table of the calibrated range sigma (WP6 Phase 1b, plan 4.4).

The tracker records a sigma per sample (``Ionogram.flags["range_sigma_m"]``), a
formula in the range cell and the signal to noise ratio.  The study
``wp6_sigma_calibration`` compares each sample with the truth virtual range at its
frequency and finds, per class, the factor by which the formula must be scaled
for the residuals to have that sigma, the median residual (a bias, which belongs
to the bias table and not to the variance) and the lag-1 correlation of the
residuals along the trace.  This module holds the classes, the table the study
writes (``config/uncertainty/range_sigma.yaml``) and the lookup that
:func:`tss.l4_retrieval.error_budget.range_covariance_m2` uses.

A class is a quality group and an SNR band.  The quality group is the highest of
the tracker's bits that is set, in the order cusp, over-span, spread, blended,
track-only, low confidence; a sample with none is ``clean``.  A scale is looked
up for the class, then for its quality group, then globally.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import yaml

__all__ = [
    "QUALITY_BITS",
    "GROUP_PRIORITY",
    "SNR_EDGES_DB",
    "SNR_BANDS",
    "RangeCalibration",
    "quality_group",
    "snr_band",
    "class_key",
    "load_calibration",
    "write_calibration",
    "default_calibration_path",
]

#: The tracker's quality bits (``tss.l3_signal.tracker``, ``Q_*``).
QUALITY_BITS: dict[str, int] = {
    "track_only": 1, "blended": 2, "spread": 4, "cusp": 8, "over_span": 16,
    "low_confidence": 32, "rejected": 64, "stopped": 128,
}
#: The group of a sample is the first of these whose bit is set.
GROUP_PRIORITY: tuple[str, ...] = ("cusp", "over_span", "spread", "blended", "track_only", "low_confidence")
#: Edges of the SNR bands, dB.
SNR_EDGES_DB: tuple[float, ...] = (15.0, 25.0, 35.0)
SNR_BANDS: tuple[str, ...] = ("snr<15", "15-25", "25-35", "snr>=35")


def quality_group(quality: float) -> str:
    """The quality group of one sample's bits; ``unknown`` for a missing or negative value."""
    q = float(quality)
    if not np.isfinite(q) or q < 0:
        return "unknown"
    bits = int(q)
    for name in GROUP_PRIORITY:
        if bits & QUALITY_BITS[name]:
            return name
    return "clean"


def snr_band(snr_db: float) -> str:
    s = float(snr_db)
    if not np.isfinite(s):
        return "unknown"
    return SNR_BANDS[int(np.searchsorted(SNR_EDGES_DB, s, side="right"))]


def class_key(quality: float, snr_db: float) -> str:
    """``group|band``, the key of a class in the table."""
    return f"{quality_group(quality)}|{snr_band(snr_db)}"


@dataclass(frozen=True)
class RangeCalibration:
    """The table of the calibration study.

    ``scale_by_class`` (key ``group|band``), ``scale_by_group`` and
    ``scale_global`` multiply the tracker's sigma; ``bias_by_group`` is the
    median residual (tracker range less truth) of each group, metres, for the
    bias table; ``rho`` is the lag-1 correlation of the standardised residuals
    between neighbouring traced samples, ``0`` when the study found none worth
    modelling.
    """

    scale_by_class: dict[str, float] = field(default_factory=dict)
    scale_by_group: dict[str, float] = field(default_factory=dict)
    scale_global: float = 1.0
    bias_by_group: dict[str, float] = field(default_factory=dict)
    rho: float = 0.0
    provenance: dict[str, Any] = field(default_factory=dict)

    def scales(self, quality: np.ndarray, snr_db: np.ndarray) -> np.ndarray:
        """The scale of each sample: its class, else its quality group, else the global one."""
        q = np.asarray(quality, dtype=float)
        s = np.broadcast_to(np.asarray(snr_db, dtype=float), q.shape)
        out = np.empty(q.shape, dtype=float)
        for i in np.ndindex(q.shape):
            group = quality_group(q[i])
            key = f"{group}|{snr_band(s[i])}"
            out[i] = self.scale_by_class.get(key, self.scale_by_group.get(group, self.scale_global))
        return out


def default_calibration_path() -> Path:
    from tss.config import config_dir

    return config_dir() / "uncertainty" / "range_sigma.yaml"


def load_calibration(path: str | Path | None = None) -> RangeCalibration:
    """The table at ``path`` (default ``config/uncertainty/range_sigma.yaml``)."""
    p = Path(path) if path is not None else default_calibration_path()
    with p.open(encoding="utf-8") as fh:
        d = yaml.safe_load(fh) or {}
    return RangeCalibration(
        scale_by_class={str(k): float(v) for k, v in (d.get("scale_by_class") or {}).items()},
        scale_by_group={str(k): float(v) for k, v in (d.get("scale_by_group") or {}).items()},
        scale_global=float(d.get("scale_global", 1.0)),
        bias_by_group={str(k): float(v) for k, v in (d.get("bias_by_group") or {}).items()},
        rho=float(d.get("rho", 0.0)),
        provenance=dict(d.get("provenance") or {}),
    )


def write_calibration(cal: RangeCalibration, path: str | Path, *, header: str = "") -> None:
    body = {
        "provenance": cal.provenance,
        "scale_global": cal.scale_global,
        "scale_by_group": cal.scale_by_group,
        "scale_by_class": cal.scale_by_class,
        "bias_by_group": cal.bias_by_group,
        "rho": cal.rho,
    }
    text = header or (
        "# Range-sigma calibration (WP6 Phase 1b).  Generated by `tss study wp6_sigma_calibration`;\n"
        "# never edit by hand.  Scales multiply the tracker's per-sample sigma.\n"
    )
    Path(path).write_text(text + yaml.safe_dump(body, sort_keys=False, default_flow_style=False), encoding="utf-8")
