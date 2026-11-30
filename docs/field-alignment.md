# Field alignment of topside irregularities: what the literature gives (WP5 P4, step A4)

2026-11-30.  Plan: `Dissertation\Plans\WP5_P4_plan.md`, step A4.  Earlier pass of
2026-10-08: `Plans\project-notes\WP5\C3-research\route-one-tilt-map-and-irregularity-orientation.md`
and `bib-candidates-irregularity-orientation.md`.  This note adds to that pass and does not repeat it.

## The question

Route one on a sheet along a field line needs the sheet's rotation about B, the angle of its normal
around the field direction (`docs/drift-tier.md` section 19, TV `sec:c3fieldaligned`).  Off the
magnetic meridian that rotation enters with the sine of the heading off the meridian, so its spread
decides how far from the meridian a track can be.  Four quantities are asked for:

1. the spread of the rotation about B,
2. the departure of the irregularities from alignment with B,
3. the tilt of kilometre-scale facets in the topside, and
4. the uncertainty of the field direction (IGRF), which is shared with WP6 decision D5.

The echoes of interest are specular, at 0.3 to 20 MHz, from a satellite at 600 km.

## How this was searched

The FastTrack literature tools (OpenAlex and Semantic Scholar) were used on 30 November 2026, in
thirteen queries.  They covered field-aligned irregularities and their deviation from alignment,
aspect sensitivity, tilt of reflecting surfaces from topside sounding, IGRF uncertainty, Alouette and
ISIS ducted echoes, the tilt of equatorial plasma bubbles and in-situ irregularity structure.  The
general queries returned mostly off-field papers (scintillation, palaeomagnetism, astrophysics), which
suggests that the topside sounder literature of the 1960s and 1970s is thinly indexed.  Only abstracts were read.  No full
text was opened, so every number below is the abstract's own and must be checked in the paper
before it goes into the Technical Volume.

Crossref confirmed that each DOI in the table is registered and gave the authors, volume and pages
(`verify_reference`, 30 November 2026).  None of the new entries is in `PropBib.bib` yet.  Their
fields are in `Dissertation\bib_candidates\field_alignment_2026-11-30.bib`.

What did not load: no full text of any source; the Digisonde tilt statistics of Paznukhov et al.
(2020) from the earlier pass; and any numerical IGRF error for the field direction, because the
IGRF abstracts give none.  Searches for a topside-sounder measurement of facet tilt, of the
rotation about B, or of the angle between a topside echo's normal and B returned nothing.

## Sources and their numbers

Sources already in `PropBib.bib` (earlier pass) are listed last, for completeness.

### New in this pass

| Source | What it is | Numbers (abstract) | Altitude and region | Relevance to a 0.3 to 20 MHz specular echo |
|---|---|---|---|---|
| Park et al. (2009), Ann. Geophys. 27(7), 2685 to 2697, doi 10.5194/angeo-27-2685-2009 | Field-aligned currents of equatorial plasma bubbles from CHAMP magnetometer | The perpendicular magnetic deflection is tilted 40 deg from the magnetic meridional plane toward the west, so the depleted volume is tilted westward by 40 deg above the magnetic equator | CHAMP orbit, low latitude, post-sunset (altitude not in the abstract) | The only number found for the angle between a structure and the magnetic meridian.  It is a bubble of tens to hundreds of km, not a kilometre facet |
| Song et al. (2025), J. Space Weather Space Clim. 15, 38, doi 10.1051/swsc/2025032 | One night of bubbles in an all-sky airglow imager over South China | Tilt angles from -12 to +25 deg by principal component analysis, from westward to eastward within 17 min, eastward for 4 h | Airglow layer, low magnetic latitude | The tilt of a bubble changes sign in one night.  Spread of the order of 10 to 30 deg, for large structures |
| Wu et al. (2017), J. Geophys. Res. Space Phys. 122(10), doi 10.1002/2017ja024561 | Bubbles in two all-sky imagers, 9.5 and 13.9 deg magnetic latitude | Wavefronts of planar bubbles about 30 deg from the geomagnetic meridian, and an I-shaped bubble at about 30 deg | As above | A second number of the same order as Park et al. |
| Karan et al. (2024), Space Weather 22(6), e2023SW003847, doi 10.1029/2023sw003847 | GOLD observation of bubbles reaching mid-latitudes in the 23 April 2023 storm | Reversed-C bubbles to about +/-36 deg magnetic latitude, apex altitudes about 4,000 km, westward tilts of about 52 deg | Storm time, equatorial to mid-latitude | Shows that large tilts occur at mid-latitude in storms.  Large scale, not facet scale |
| Kil et al. (2009), J. Geophys. Res. 114(A11), 2009JA014369, doi 10.1029/2009ja014369 | Model of the depletion of a bubble as a shell | The westward tilt is the trace of a shell whose zonal drift shears with latitude and altitude | Near the F peak, equatorial | Explains why the tilt varies with latitude.  It gives no spread |
| Loi et al. (2016), Radio Science 51(6), 659 to 679, doi 10.1002/2015rs005878 | Field-aligned irregularities from total-electron-content gradients in a radio telescope (MWA, 15 October 2013) | The inclination of the plane of the irregularities, fitted from the data, is consistent with the known magnetic inclination (no number in the abstract) | Mid-latitude, ground view | Closest to a measured alignment at mid-latitude, but on total electron content and not on specular facets.  The full text may give the fit and its error |
| Alken et al. (2021), Earth Planets Space 73, 49, doi 10.1186/s40623-020-01288-x | IGRF-13 | Defines the field to epoch 2020.0 and a linear secular variation to 2025.0.  No error in the abstract | Global | The field direction is a model value.  Its error is not given |
| Beggan et al. (2026), Earth Planets Space 78, 127, doi 10.1186/s40623-025-02360-0 | IGRF-14, adopted November 2024 | Definitive field for 2020.0, main field for 2025.0, linear secular variation for 2025.0 to 2030.0.  No error in the abstract | Global | The model to use for a 2026 to 2027 mission.  The evaluation of the IGRF-13 candidates (Alken et al., doi 10.1186/s40623-020-01281-4, not yet checked with Crossref) compares the candidate models and may give the spread between them |

### Already in `PropBib.bib`

| Key | Number | Relevance |
|---|---|---|
| Dyson1969 | Topside irregularities are field aligned and extend far along the field.  Typically 1.3 km thick, under 2 km along the path, amplitude 5 to 70 percent | The size of a facet.  It supports a 2 km facet |
| DysonBenson1978 | Bubbles have a great field-aligned extent relative to their cross section (Alouette 2, ISIS 1) | Supports alignment with B for bubbles, with no angle |
| Ramasastry1971 | Scale sizes and density deviations of ducts from over 400,000 Alouette 2 ionograms | Ducts follow B.  No angle in the earlier note |
| deLarquier2013 | HF backscatter needs propagation within about 1 deg of perpendicular to B (SuperDARN) | Aspect sensitivity of decametre irregularities, in the sub-auroral F region |
| Bates1971 | 10 to 20 dB per degree of off-perpendicularity | The same, from E-region backscatter |
| Bahcivan2014 | RAX-2 gives an rms of 0.1 to 0.5 deg | E region, UHF |
| Reinisch2018 | Medium-scale travelling disturbances can tilt reflecting isodensity contours by 3 to 5 deg | Extended layers, which route one declines |
| Paznukhov2020 | Tilt climatology from Digisonde angle of arrival (numbers not opened) | Extended layers |
| Ma2023 | Plumes usually tilt westward and extend far along B | Qualitative |

## What this gives

**The rotation about B.**  There is no published spread for kilometre-scale facets in the topside.  The
only numbers are for large equatorial bubbles in the meridional plane: a westward tilt of 40 deg
(Park et al., 2009), wavefronts 30 deg from the meridian (Wu et al., 2017), tilts of -12 to +25 deg in
one night (Song et al., 2025) and about 52 deg in a storm (Karan et al., 2024).  These are of the order
of 10 to 50 deg, at low latitude and after sunset, and they refer to structures hundreds of
kilometres across.  They show that a structure's normal is not fixed relative to the meridian, but
they do not give the spread for the kilometre facets that route one uses, and they cannot be carried
to mid-latitude.  This is therefore **an absence**, with an order-of-magnitude indication of 10 to
50 deg for the largest structures at the equator.

**The departure from alignment.**  Aspect sensitivity gives 0.1 to 1 deg for decametre-scale
irregularities at E-region and sub-auroral heights, at VHF and UHF, and at HF for SuperDARN.  No
topside value at 0.3 to 20 MHz was found.  The usable statement is 0.1 to 1 deg as a stated range
for decametre irregularities and **an absence** for the topside specular case.  These numbers are for backscatter from decametre irregularities.  They do not measure the departure
of a kilometre-scale facet, and they should not be carried over to it without a reason.

**The facet tilt population.**  None for facets.  Extended isodensity contours tilt by 3 to 5 deg in
medium-scale disturbances (Reinisch et al., 2018).  The Digisonde statistics (Paznukhov et al., 2020)
could not be opened.  These layers are declined by route one.  This is **an absence** for facets.

**The field direction.**  The IGRF abstracts give no direction error.  A number should come from WP6
decision D5, which holds the shared IGRF analysis, and not from this note.

## What route one and B3 should assume

The following is a modelling choice and is not a result of the literature.  Because no source bounds
the rotation about B for kilometre facets, B3 treats it as unknown in the range that the
track's heading allows, and reports the bias for rotations of 10, 30 and 50 deg, which are the
orders found for the largest structures.  The bounded-negative fallback keeps the full range.  A
near-meridional track makes the term second order in the rotation (TV `sec:c3fieldaligned`).  How
near is a result for B3 to give, and it sets the working limit on the track until a source bounds
the spread.  The decision is for Andrew at G2.

## Open items

1. Read the full texts of Park et al. (2009) and Loi et al. (2016) for the fitted angles and their errors.
2. Ask Andrew to place `bib_candidates\field_alignment_2026-11-30.bib` in `PropBib.bib` after the full texts are read.
3. Take the IGRF direction error from WP6 decision D5.
4. The Alouette and ISIS literature (Benson 1984, Herman 1968) may contain duct angles to B.  Both are in `PropBib.bib` with `VERIFY` flags, and the report numbers are not confirmed.
