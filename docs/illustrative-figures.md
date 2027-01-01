# Illustrative 3-D figures and movies

Drawings for readers who are not specialists, made to go with the `glance_*` set of the Technical Volume (chapter `tv_glance.tex`).  They show how
the instrument works, how route one and route two collect the data, how the two orbit classes cover the globe, and why the profiles matter to three
applications.  They are explanations, not results: every drawing says what is schematic, and none changes the model or a pinned result.

```
tss figure ill_<name> --out figures_out          # stills: PDF and PNG on a light page
tss figure ill_movie_<name> --out <folder>       # movies: MP4, 1280 x 720, 20 frames per second, dark page
```

Code: `src/tss/figures/scene3d.py` (a small painter's-algorithm renderer on 2-D matplotlib axes: sheets, boxes, tubes, lines, dots, labels; no new
dependency), `src/tss/figures/illustrate/` (one module per scene, `pins.py` for the numbers, `figs.py` for the registry and the movie driver).
Tests: `tests/unit/test_illustrative_figures.py`.

| Name | What it shows | Numbers on it come from |
| --- | --- | --- |
| `ill_sounding` | A pulse, the sweep, the ionogram and the retrieved profile at 500 km | the stored run `data/reference/glance_case` (real simulation) |
| `ill_route_one` | One pass over a compact facet: tilt reads as drift (the 0.218 s gap, 25 m/s and 0.19 degrees) | closed forms of TV `sec:c3sep`; the pin `wp5_route_one_follow` (worst RMS 16.9 m/s at 500 km, SCI-15 goal 50 m/s) |
| `ill_route_two` | A follower 4.4 min behind sees the layer at a new height: w times dt | closed form of TV `sec:c3second`; the pin `wp6_startdefaults_route_two` (11.7, 5.0, 2.8, 1.1 m/s at 1, 2, 4.4, 8.7 min) |
| `ill_route_two_walls` | The same depletion walls 10 min later: shift divided by time is the drift | pins `wp6_startdefaults_walls`, `_walls_exit` (entry wall 122, 62, 54 m/s; mean of both walls 69, 35, 30 m/s at 4.4, 8.7, 10 min; SCI-23 threshold 50 m/s) |
| `ill_orbits` | O1 (80 degrees) and O2 (30 degrees) over a day, the 18 to 03 h belt, O2's local-time drift | `tss.platform.orbits` (J2 precession), 700 km |
| `ill_app_hf` | HF communications: one TEC, three topside shapes, three highest usable frequencies | calculation in `illustrate/apps.py` |
| `ill_app_oth` | Over-the-horizon radar: a layer height 20 km off puts a target about 110 km away | calculation in `illustrate/apps.py` |
| `ill_app_geoloc` | RF geolocation: excess range 40.3 TEC / f^2, and the share of the TEC above the peak | calculation in `illustrate/apps.py` |
| `ill_movie_sounding` (34 s), `ill_movie_route_one` (44 s), `ill_movie_route_two` (56 s), `ill_movie_orbits` (40 s) | The same scenes in motion | as above |

## What is schematic

- Heights are stretched (x2.2 or x2.3) in the scenes of the layer; the drift of the layer (x6) and the shift of the walls (x5) are drawn larger than real; the
  spacecraft, its dipoles and the facet plate are enlarged icons.  Each drawing carries a chip or a footnote that says which.
- The layer is the alpha-Chapman layer of the at-a-glance case (NmF2 5.24e11 m^-3, hmF2 260 km, plasma scale height 80 km), moved, tilted or depleted where a
  drawing needs it.  The depletion patches on the globe are hand-drawn; the magnetic equator is that of a centred dipole; there are no coastlines.
- Route one and route two numbers are at 500 km, where the pins are.  At 900 km the route-two and wall results are open (SCI-15, SCI-23); the figures do not
  claim otherwise.  The 5 m antenna at 900 km and the cost of the O/X gap rule are limits stated in the Technical Volume, not drawn here.

## The three application figures: an expected benefit, not a demonstrated one

The project has no result showing that topside profiles improve an HF link, an over-the-horizon radar registration or an RF geolocation, and the literature
search found none.  The drawings therefore show (a) how large the error is that the ionosphere puts into each application (textbook geometry and dispersion,
computed in `apps.py` and labelled "calculation for illustration"), and (b) the two routes by which a topside profile could reach the application:
it constrains the topside shape that TEC-constrained assimilation must otherwise assume, and it describes the medium of a transionospheric path such as a
satellite HF receiver.  Sky-wave paths reflect at or below the F2 peak and do not enter the topside directly.  Each carries the chip "EXPECTED BENEFIT, NOT
DEMONSTRATED".

The calculation of the HF and geolocation figures takes the case layer, varies only the topside scale height (78, 130 and 194 km, the spread of retrieved
topside scale heights for one TEC quoted in the proposal deck from Stankov 2003) and holds the TEC to 2,000 km fixed, so foF2 falls from 6.5 to 5.4 and
4.6 MHz and the highest usable frequency on a 2,000 km hop from 20.2 to 16.8 and 14.3 MHz (mirror at hmF2, spherical Earth, no bottomside delay; a first
estimate).  The plasmasphere is neglected.  The radar figure uses a one-hop mirror model at a fixed take-off elevation.  Sources named on the figures are context
for the size of the ionospheric error (the range error that Dao 2016 reports for HF geolocation comes from neglecting the geomagnetic field in the mirror model and not from a wrong density profile, so the geolocation figure does not use it as an ionospheric-profile error) and are listed in the notes of the Dissertation repository (branch `claude/whitepaper-framing`); read the full text
before quoting a number from one.

## Movies

No ffmpeg is installed on the PC.  `scene3d.encode_movie` tries, in order, ffmpeg (on the PATH, `TSS_FFMPEG`, or `imageio_ffmpeg`), MATLAB's `VideoWriter`
(MPEG-4, H.264, started with `matlab -batch`) and an animated GIF through Pillow.  Frames are drawn in worker processes; a movie of 700 to 1,100 frames takes
about 5 to 20 minutes.  Nothing is added to the environment.
