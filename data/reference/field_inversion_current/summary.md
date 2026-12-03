# field_inversion

Field-free against magnetoionic lamination, alone and through the whole chain

Status: **implemented**.  Work packages: WP2, WP6.  Claims: C2.  Requirements: SCI-05, SCI-07.

Inverting an exact ordinary-mode trace of an exponential topside, the field-free
lamination is in error by up to 32 km when the field is 10 degrees from
the vertical and 14 km at 50 degrees.  The magnetoionic lamination is
within 2.9 km at every angle, which is the discretisation of the laminae.

Through the whole chain with the ordinary echo alone, the field-free inversion
gives a height error of 0.5 to 23.2 km rms across the latitudes run,
and the magnetoionic inversion 2.1 to 5.6 km.  SCI-07 asks for 20 km
at threshold and 10 km at goal.

A scalar receiver does not label the modes.  With both echoes present the
baseline trace extractor follows the nearer extraordinary echo above its cutoff
at the spacecraft, and that error is not in these numbers.

---

Run 2026-12-02T14:49:17+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study field_inversion` from the same commit and the same configuration reproduces it.
