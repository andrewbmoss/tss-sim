"""Layer: L1
WP: WP2
Claims: C1, C2
Status: implemented
Requirements: INS-01a, INS-01b

The ray-traced L1 tier: vertical soundings traced by PHaRLAP.

Approach
--------
Three-dimensional numerical ray tracing is delegated to PHaRLAP 4.7.4 through
the file bridge described in ``docs/matlab-python-bridge.md``.  PHaRLAP is a
MATLAB toolkit with no Python binding, and reimplementing Haselgrove ray tracing
in Python purely to avoid a language boundary would produce a second thing to
verify and no new science.  So this tier works in two steps.

1.  :meth:`RaytracePropagation.write_request` writes the L0 state, the platform
    height and the sounding frequencies as ``raytrace_v2_request_<tag>.json``
    and ``raytrace_v2_profile_<tag>.csv`` under ``<bridge_dir>/python/``.  The
    tag is the first eight characters of the SHA-256 of everything that goes
    into a ray, so a ray file is only ever read for the inputs that made it.
2.  ``matlab/tss/tss_raytrace_vertical.m`` traces the rays on the PC that has
    PHaRLAP and writes ``raytrace_v2_rays_<tag>.csv`` and its sidecar under
    ``<bridge_dir>/matlab/``.  :meth:`RaytracePropagation.generate` runs it with
    ``matlab -batch``.

:meth:`RaytracePropagation.echoes` then reads the ray file and presents it as an
ordinary :class:`~tss.interfaces.EchoSet`.  When the ray file for the inputs is
not on disk it writes the request, raises :class:`RaySetMissing` and names the
MATLAB command, and it never falls back to the analytic tier.  A silent fallback
would attribute analytic results to the ray-traced tier in the manifest, which
is exactly the failure the registry's duplicate-name check exists to prevent
elsewhere.

What is traced, and what is not
-------------------------------
The state is taken as horizontally uniform: its profile is repeated at every
latitude and longitude of the ray tracer's grid and its field is repeated in the
local north, east and down frame.  This is the case the analytic tier assumes,
so the two can be compared on the same inputs, and it is what an
:class:`~tss.interfaces.IonosphereState` is.  Horizontal structure (the IRI 3-D
grid, tilted layers, depletion walls) is not in the state and is not traced here.
The WP6 phase 4 spot check (``scripts/matlab/wp6_p4_lateral_raytrace.m``) traces
through the 3-D IRI grid separately.

Each row carries the group delay of the round trip, the lowest height of the
path, and, when the state carries a collision frequency, the absorption that
PHaRLAP integrates along the path.  The amplitude is the free-space spreading
over the traced group path less that absorption, by the same function as the
analytic tier (:func:`tss.l1_propagation.analytic.two_way_gain_db`).  PHaRLAP's
ray tubes are not used, so focusing at a caustic is not in the amplitude, and
neither tier has it.  The Doppler shift is not traced: ``doppler_hz`` is NaN, and
the kinematic term for a moving sounder is the analytic tier's
(:mod:`tss.l1_propagation.doppler`).  ``aoa_deg`` is ``None`` for the vertical
fan.  The lateral offset of the reflection point is kept in
:attr:`RaytracePropagation.last_rays` and not in the ``EchoSet``, which has no
field for it.

The cross-check is not PHaRLAP against itself.  Two independent implementations
disagreeing is a finding, and the analytic tier is the other.  At vertical
incidence in a horizontally uniform ionosphere they must give the same group
path, and the size of the difference is the V2 case for L1
(:mod:`tss.studies.wp2_raytrace_v2`).

Open questions
--------------
1.  What ray set is needed beyond vertical.  An off-vertical search needs a fan,
    and the fan's angular extent and spacing decide both the run time and whether
    a wall echo is found at all.  There is no useful guess to make before the
    depletion geometry of WP10 exists, so ``fan_half_angle_deg`` other than zero
    raises ``NotImplementedError``.
2.  Whether a state with a horizontal gradient should be traced.  That needs an
    ``IonosphereState`` with more than one profile and is not proposed here.

Raises
------
RaySetMissing
    From ``echoes`` when the ray file for these inputs has not been generated.
NotImplementedError
    When a fan of off-vertical rays is requested.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT
from tss.interfaces import EchoSet, IonosphereState, PlatformState
from tss.l1_propagation.analytic import two_way_gain_db
from tss.l1_propagation.base import PropagationBase
from tss.registry import register

__all__ = ["RaytracePropagation", "RaySetMissing", "RayRequest"]

#: Bumped when the request or the ray file changes meaning.  Part of the tag.
RAYSET_VERSION = 1

#: Status codes of the ray file's ``status`` column.
STATUS_RETURNED = 0
STATUS_EVANESCENT = 1
STATUS_NO_RETURN = 2
STATUS_FAILED = 3
STATUS_WHISTLER = 4

#: Flags written to ``EchoSet.flags``.  The first two are the analytic tier's.
FLAG_FOR_STATUS = {
    STATUS_RETURNED: "",
    STATUS_EVANESCENT: "evanescent",
    STATUS_NO_RETURN: "penetrating",
    STATUS_FAILED: "raytrace_failed",
    STATUS_WHISTLER: "whistler_branch",
}
X_NO_FIELD_FLAG = "x_mode_no_field"

#: The ray file's columns, in order.  ``tss_raytrace_vertical.m`` writes the same.
RAY_COLUMNS = (
    "ox_mode", "freq_mhz", "status", "ray_label", "refl_height_km", "group_range_return_km",
    "absorption_return_db", "north_refl_m", "east_refl_m", "north_return_m", "east_return_m",
    "end_height_km", "mu_sat", "tol_step",
)


class RaySetMissing(FileNotFoundError):
    """The ray file for these inputs has not been generated.

    The message names the request that was written and the MATLAB command that
    produces the ray file.  The tier does not fall back to another tier.
    """


@dataclass(frozen=True)
class RayRequest:
    """Everything PHaRLAP needs for one set of rays, and the tag that names it."""

    tag: str
    request: dict[str, Any]
    profile_csv: str

    @property
    def request_name(self) -> str:
        return f"raytrace_v2_request_{self.tag}.json"

    @property
    def profile_name(self) -> str:
        return f"raytrace_v2_profile_{self.tag}.csv"

    @property
    def rays_name(self) -> str:
        return f"raytrace_v2_rays_{self.tag}.csv"


def _matlab_quote(text: str) -> str:
    return str(text).replace("'", "''")


@register("l1", "raytrace")
class RaytracePropagation(PropagationBase):
    """Ray-traced propagation through PHaRLAP, vertical incidence.

    Parameters
    ----------
    bridge_dir
        Root of the bridge folders.  Requests are written to ``python/`` under
        it and ray files are read from ``matlab/`` under it.
    modes
        Magnetoionic modes to emit, in the order the rows appear.
    fan_half_angle_deg, fan_step_deg
        Reserved for off-vertical fans.  Only zero is implemented; carried so
        that the setting is in the manifest from the first run.
    interp
        How the tabulated profile is read between its nodes, ``"linear"`` or
        ``"log"``, the same as the analytic tier.  The ray tracer's grid is the
        profile read this way at ``grid_step_km`` steps, and the tracer then
        interpolates that grid its own way, which is part of what V2 measures.
    grid_step_km
        Height step of the ray tracer's grid.  The toolkit allows 401 heights, and
        the step is doubled until the grid fits.
    tolerance
        ``[ODE tolerance, minimum step km, maximum step km]`` for ``raytrace_3d``.
        The default, 1e-10 with steps from 0.001 to 1 km, is tighter than the
        toolkit's own suggestion (1e-8, 0.01 to 5 km): the V2 study
        (:mod:`tss.studies.wp2_raytrace_v2`) found the suggested setting 0.04 to
        0.35 km short on average over a 500 to 1400 km path, and 1e-12 moves the
        result by 0.01 to 0.04 km from 1e-10, so 1e-10 is converged.
    tolerance_fallback
        Settings tried in turn for a ray that the toolkit stops after its limit of
        20000 path points (``ray_label`` -4), which the tightest settings reach on
        a long path through a low-density layer.  The ray file's ``tol_step``
        column gives the setting that produced each row (1 is ``tolerance``).
        The default is 1e-9 with steps 0.001 to 1 km, then the toolkit's 1e-8
        with steps 0.01 to 5 km.
    write_request_on_miss
        When the ray file is missing, write the request before raising.
    timeout_s
        Limit for :meth:`generate`.
    """

    def __init__(
        self,
        *,
        bridge_dir: str | Path = "data/bridge",
        modes: Sequence[str] = ("O", "X"),
        fan_half_angle_deg: float = 0.0,
        fan_step_deg: float = 1.0,
        interp: str = "linear",
        grid_step_km: float = 5.0,
        tolerance: Sequence[float] = (1e-10, 0.001, 1.0),
        tolerance_fallback: Sequence[Sequence[float]] = ((1e-9, 0.001, 1.0), (1e-8, 0.01, 5.0)),
        write_request_on_miss: bool = True,
        timeout_s: float = 3600.0,
    ) -> None:
        super().__init__(interp=interp)
        modes_upper = tuple(str(m).upper() for m in modes)
        for m in modes_upper:
            if m not in ("O", "X"):
                raise ValueError(f"unknown mode {m!r}; this tier emits 'O' and 'X'")
        if len(tolerance) != 3:
            raise ValueError("tolerance is [ODE tolerance, minimum step km, maximum step km]")
        if grid_step_km <= 0.0:
            raise ValueError("grid_step_km must be positive")
        self.modes = modes_upper
        self.bridge_dir = Path(bridge_dir)
        self.fan_half_angle_deg = float(fan_half_angle_deg)
        self.fan_step_deg = float(fan_step_deg)
        self.grid_step_km = float(grid_step_km)
        self.tolerance = tuple(float(t) for t in tolerance)
        if any(len(t) != 3 for t in tolerance_fallback):
            raise ValueError("each fallback tolerance is [ODE tolerance, minimum step km, maximum step km]")
        self.tolerance_fallback = tuple(tuple(float(x) for x in t) for t in tolerance_fallback)
        self.write_request_on_miss = bool(write_request_on_miss)
        self.timeout_s = float(timeout_s)
        #: What the last call to :meth:`echoes` read.
        self.last_tag: str | None = None
        self.last_provenance: dict[str, Any] | None = None
        #: Per-row arrays of the last call, including the lateral offsets (m, north and
        #: east of the origin) of the reflection point and of the return point.
        self.last_rays: dict[str, np.ndarray] | None = None

    # -- manifest -----------------------------------------------------------

    def _settings(self) -> dict[str, Any]:
        return {
            "interp": self.interp,
            "modes": list(self.modes),
            "bridge_dir": str(self.bridge_dir),
            "fan_half_angle_deg": self.fan_half_angle_deg,
            "fan_step_deg": self.fan_step_deg,
            "grid_step_km": self.grid_step_km,
            "tolerance": list(self.tolerance),
            "tolerance_fallback": [list(t) for t in self.tolerance_fallback],
            "geometry": "vertical incidence, horizontally uniform ionosphere, rays traced",
            "engine": "PHaRLAP 4.7.4 raytrace_3d via the MATLAB file bridge",
            "rayset_version": RAYSET_VERSION,
            "last_tag": self.last_tag,
            "last_provenance": self.last_provenance,
        }

    # -- the request --------------------------------------------------------

    def build_request(
        self,
        state: IonosphereState,
        platform: PlatformState,
        freq_hz: np.ndarray,
    ) -> RayRequest:
        """The request for these inputs.  Deterministic: the same inputs give the same tag."""
        if self.fan_half_angle_deg != 0.0:
            raise NotImplementedError(
                "WP2: off-vertical ray fans are not implemented; fan_half_angle_deg must be 0.  "
                "See the open questions in tss.l1_propagation.raytrace."
            )
        alt = np.asarray(state.alt_m, dtype=float)
        ne = np.asarray(state.ne, dtype=float)
        if alt.ndim != 1 or ne.shape != alt.shape or alt.size < 2 or not np.all(np.diff(alt) > 0.0):
            raise ValueError("IonosphereState.alt_m and .ne must be parallel, increasing and 1-D")
        h_sat = float(platform.alt_m)
        if not alt[0] < h_sat:
            raise ValueError("the platform must be above the bottom of the profile")

        has_nu = state.nu is not None or state.te is not None
        if has_nu:
            nu = np.asarray(self.collision_frequency_at(state, alt), dtype=float)
        else:
            nu = np.zeros_like(alt)
        b = None if state.b_field_t is None else np.asarray(state.b_field_t, dtype=float)
        has_field = b is not None and b.ndim == 2 and b.shape == (3, alt.size)
        fields = b.T if has_field else np.full((alt.size, 3), np.nan)

        lines = ["alt_km,ne_m3,nu_s,bn_t,be_t,bd_t"]
        for k in range(alt.size):
            vals = [alt[k] / 1e3, ne[k], nu[k], *fields[k]]
            lines.append(",".join(repr(float(v)) for v in vals))
        profile_csv = "\n".join(lines) + "\n"

        freqs = np.atleast_1d(np.asarray(freq_hz, dtype=float))
        request: dict[str, Any] = {
            "rayset_version": RAYSET_VERSION,
            "lat_deg": float(state.lat_deg),
            "lon_deg": float(state.lon_deg),
            "platform_alt_km": h_sat / 1e3,
            "freq_mhz": [float(f) / 1e6 for f in freqs],
            "modes": list(self.modes),
            "interp": self.interp,
            "grid_step_km": self.grid_step_km,
            "tol": list(self.tolerance),
            "tol_fallback": [list(t) for t in self.tolerance_fallback],
            "has_field": bool(has_field),
            "has_nu": bool(has_nu),
            "epoch": str(state.epoch),
            "source": str(state.source),
        }
        digest = hashlib.sha256()
        digest.update(json.dumps(request, sort_keys=True).encode("utf-8"))
        digest.update(profile_csv.encode("utf-8"))
        tag = digest.hexdigest()[:8]
        request = {**request, "tag": tag, "profile_file": f"raytrace_v2_profile_{tag}.csv"}
        return RayRequest(tag=tag, request=request, profile_csv=profile_csv)

    def write_request(self, req: RayRequest) -> Path:
        """Write the request and its profile under ``<bridge_dir>/python/``.  Returns the request path."""
        folder = self.bridge_dir / "python"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / req.profile_name).write_text(req.profile_csv, encoding="utf-8", newline="\n")
        path = folder / req.request_name
        path.write_text(json.dumps(req.request, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return path

    def rays_path(self, req: RayRequest) -> Path:
        """Where the ray file for this request is expected."""
        return self.bridge_dir / "matlab" / req.rays_name

    def matlab_command(self, req: RayRequest) -> str:
        """The MATLAB statement that traces this request.  Paths are absolute."""
        request_path = (self.bridge_dir / "python" / req.request_name).resolve()
        out_dir = (self.bridge_dir / "matlab").resolve()
        return (
            "startup_tss; "
            f"tss_raytrace_vertical('{_matlab_quote(str(request_path))}', '{_matlab_quote(str(out_dir))}');"
        )

    def generate(
        self,
        state: IonosphereState,
        platform: PlatformState,
        freq_hz: np.ndarray,
        *,
        matlab: str | None = None,
        repo_root: str | Path | None = None,
    ) -> Path:
        """Write the request and trace it with ``matlab -batch``.  Returns the ray file's path.

        Needs MATLAB and PHaRLAP on the machine.  See :meth:`run_matlab`.
        """
        req = self.build_request(state, platform, freq_hz)
        self.write_request(req)
        self.run_matlab([req], matlab=matlab, repo_root=repo_root)
        return self.rays_path(req)

    def run_matlab(
        self,
        reqs: Sequence[RayRequest],
        *,
        matlab: str | None = None,
        repo_root: str | Path | None = None,
    ) -> list[Path]:
        """Trace written requests in one ``matlab -batch`` session.  Returns the ray files' paths.

        ``matlab`` defaults to the executable of
        :func:`tss.data.local_models.matlab_executable`.  The requests must have
        been written with :meth:`write_request`.
        """
        from tss.data.local_models import matlab_executable

        exe = matlab or matlab_executable()
        if exe is None:
            raise RuntimeError(
                "no MATLAB found: put 'matlab' on PATH or set TSS_MATLAB.  The requests can be written "
                "with write_request and traced on another machine."
            )
        root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[3]
        out_dir = (self.bridge_dir / "matlab").resolve()
        parts = [f"addpath('{_matlab_quote(str(root / 'matlab'))}'); startup_tss;"]
        for req in reqs:
            request_path = (self.bridge_dir / "python" / req.request_name).resolve()
            parts.append(
                f"tss_raytrace_vertical('{_matlab_quote(str(request_path))}', '{_matlab_quote(str(out_dir))}');"
            )
        cmd = " ".join(parts)
        proc = subprocess.run(
            [exe, "-batch", cmd],
            capture_output=True,
            text=True,
            timeout=self.timeout_s,
            cwd=str(root),
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"MATLAB exited {proc.returncode} running tss_raytrace_vertical.\n"
                f"--- command ---\n{cmd}\n--- stdout ---\n{(proc.stdout or '').strip()}\n"
                f"--- stderr ---\n{(proc.stderr or '').strip()}"
            )
        paths = [self.rays_path(req) for req in reqs]
        for path in paths:
            if not path.is_file():
                raise RuntimeError(f"MATLAB ran but {path} was not written")
        return paths

    # -- the protocol -------------------------------------------------------

    def echoes(
        self,
        state: IonosphereState,
        platform: PlatformState,
        freq_hz: np.ndarray,
        rng: np.random.Generator,
    ) -> EchoSet:
        """Read the PHaRLAP ray file for these inputs and present it as an ``EchoSet``.

        ``rng`` is accepted because the protocol requires it and is not drawn from.
        Raises :class:`RaySetMissing` when the ray file has not been generated.
        """
        del rng  # deterministic tier
        freqs = np.atleast_1d(np.asarray(freq_hz, dtype=float))
        req = self.build_request(state, platform, freqs)
        path = self.rays_path(req)
        if not path.is_file():
            written = None
            if self.write_request_on_miss:
                written = self.write_request(req)
            raise RaySetMissing(
                f"the PHaRLAP ray file for these inputs is not on disk: {path}\n"
                + (f"The request was written to {written}.\n" if written is not None else "")
                + "Trace it on the machine with MATLAB and PHaRLAP, then run this again:\n"
                + f"    matlab -batch \"{self.matlab_command(req)}\"\n"
                + "or call RaytracePropagation.generate.  This tier does not fall back to the analytic tier."
            )
        table = self.read_rays(path)
        sidecar = self._read_sidecar(path, req.tag)
        h_sat = float(platform.alt_m)
        has_nu = bool(req.request["has_nu"])
        has_field = bool(req.request["has_field"])

        n = freqs.size * len(self.modes)
        if table["freq_mhz"].size != n:
            raise ValueError(f"{path} has {table['freq_mhz'].size} rows, expected {n}")
        mode_code = {"O": 1.0, "X": -1.0}
        out_mode = np.empty(n, dtype=object)
        out_freq = np.empty(n, dtype=float)
        row = 0
        for mode in self.modes:
            for f in freqs:
                out_mode[row] = mode
                out_freq[row] = float(f)
                if table["ox_mode"][row] != mode_code[mode] or not np.isclose(
                    table["freq_mhz"][row], f / 1e6, rtol=1e-9, atol=0.0
                ):
                    raise ValueError(
                        f"{path} row {row} is {table['ox_mode'][row]:.0f} at {table['freq_mhz'][row]} MHz, "
                        f"expected {mode} at {f / 1e6} MHz: it was made for other inputs"
                    )
                row += 1

        status = table["status"].astype(int)
        returned = status == STATUS_RETURNED
        delay = np.where(returned, table["group_range_return_km"] * 1e3 / C_LIGHT, np.nan)
        refl_alt = np.where(returned, table["refl_height_km"] * 1e3, np.nan)
        absorb = np.where(returned & has_nu, table["absorption_return_db"], np.nan)
        amp = np.full(n, np.nan)
        for k in np.flatnonzero(returned):
            # One-way group path, as the analytic tier's default spreading range.
            a_db = absorb[k]
            if has_nu and np.isfinite(a_db):
                amp[k] = two_way_gain_db(out_freq[k], 0.5 * table["group_range_return_km"][k] * 1e3, float(a_db))
        flags = np.empty(n, dtype=object)
        for k in range(n):
            if status[k] == STATUS_FAILED and out_mode[k] == "X" and not has_field:
                flags[k] = X_NO_FIELD_FLAG
            else:
                flags[k] = FLAG_FOR_STATUS.get(int(status[k]), "raytrace_failed")

        self.last_tag = req.tag
        self.last_provenance = {
            "rays_file": str(path),
            "pharlap_version": sidecar.get("pharlap_version"),
            "commit": sidecar.get("commit"),
            "tolerance": sidecar.get("tol"),
            "grid_step_km": sidecar.get("grid_step_km"),
            "platform_alt_km": h_sat / 1e3,
        }
        self.last_rays = {
            "mode": out_mode,
            "freq_hz": out_freq,
            "status": status,
            "mu_sat": table["mu_sat"],
            "tol_step": table["tol_step"],
            "north_refl_m": table["north_refl_m"],
            "east_refl_m": table["east_refl_m"],
            "north_return_m": table["north_return_m"],
            "east_return_m": table["east_return_m"],
        }
        return EchoSet(
            freq_hz=out_freq,
            mode=out_mode,
            group_delay_s=delay,
            amplitude_db=amp,
            absorption_db=absorb,
            doppler_hz=np.full(n, np.nan),
            aoa_deg=None,
            reflection_alt_m=refl_alt,
            flags=flags,
            source=(
                f"tss.l1_propagation.raytrace (PHaRLAP {sidecar.get('pharlap_version', 'unknown')}, "
                f"modes={'+'.join(self.modes)}, tag={req.tag})"
            ),
        )

    # -- reading ------------------------------------------------------------

    @staticmethod
    def read_rays(path: str | Path) -> dict[str, np.ndarray]:
        """The ray file as a dict of columns."""
        path = Path(path)
        with path.open(encoding="utf-8") as fh:
            header = fh.readline().strip().split(",")
        if tuple(header) != RAY_COLUMNS:
            raise ValueError(f"{path} has columns {header}, expected {list(RAY_COLUMNS)}")
        data = np.atleast_2d(np.genfromtxt(path, delimiter=",", skip_header=1, dtype=float))
        return {name: data[:, i] for i, name in enumerate(header)}

    @staticmethod
    def _read_sidecar(path: Path, tag: str) -> dict[str, Any]:
        side = path.with_suffix(".json")
        if not side.is_file():
            warnings.warn(
                f"{path} has no sidecar, so its producer and PHaRLAP version are not recorded; "
                "docs/matlab-python-bridge.md treats a bridge file without one as untrusted",
                stacklevel=3,
            )
            return {}
        record = json.loads(side.read_text(encoding="utf-8"))
        if record.get("tag") != tag:
            raise ValueError(f"{side} is for tag {record.get('tag')!r}, expected {tag!r}")
        return record

