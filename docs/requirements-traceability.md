# Requirements traceability

`config/requirements/requirements.yaml` is the single machine-readable source of
the requirement set.  L5 scores against that file and against nothing else.  No
threshold is written into a tier, a study or a figure script.

The reason is the first governing principle of Section 3.1 of the proposal: no
simulated performance figure is scored pass or fail until the number it is
scored against exists and is traced to a source.  Putting the numbers in one
file makes that principle checkable by a program rather than by a reader.

The loader and the scorer are `src/tss/requirements.py`.  The command line view
is `tss requirements`, which prints the set and validates it, and exits with
status 2 if any entry cannot be used to score.

## Schema of an entry

```yaml
revision: H

requirements:

  INS-01:
    title: Sounding band and profile coverage
    sense: range
    unit: MHz
    threshold: [0.33, 20.0]
    goal: [0.30, 20.0]
    claims: [C1]
    work_packages: [WP0, WP1, WP12]
    source: TSS_Science_Requirements_RevH.docx section 4.2
    derivation: ""
    notes: >
      95% profile coverage across the band.  The lower edge is derived from
      the minimum sounding frequency study over 1.2 million IRI-2020 profiles.
      The external noise reference below 0.6 MHz is extrapolated, so a verdict
      on coverage below that frequency carries the extrapolated-noise flag.

  INS-10:
    title: Sensitivity, signal to noise per range cell
    sense: min
    unit: dB
    threshold: 10.0
    goal: 13.0
    claims: [C1]
    work_packages: [WP3, WP8]
    source: derived
    derivation: docs/derivations/ins10_snr_threshold.md
    notes: >
      Set by the trace detection probability needed to meet the INS-01
      coverage figure at the worst-case absorption condition.

  INS-18:
    title: Vector receive capability
    sense: bool
    unit: ""
    threshold: true
    goal: null
    claims: [C5]
    work_packages: [WP11]
    source: TSS_Science_Requirements_RevH.docx section 4.6
    derivation: ""
    notes: Goal level.  Not required for the baseline configuration.
```

The fields:

| Field | Meaning |
| --- | --- |
| `id` | The mapping key, for example `INS-01` or `SCI-09`.  `INS-` for instrument requirements, `SCI-` for science requirements.  IDs are never reused.  A retired requirement keeps its ID and gains a `notes` entry saying it was retired and in which revision. |
| `title` | One short line.  This is what appears in the assessment table, so keep it under about 60 characters. |
| `sense` | One of `min`, `max`, `range`, `bool`.  See below. |
| `unit` | The unit the threshold and goal are expressed in, as a human-readable string.  Empty for dimensionless and for `bool`. |
| `threshold` | The number that must be met.  A two-element list for `sense: range`.  `true` for `bool`.  Required for every sense except `bool`. |
| `goal` | The number one would like to meet.  May be `null`, in which case there is no goal verdict and the best achievable outcome is `threshold`. |
| `claims` | The claims this requirement contributes to, from C1 to C5.  May be empty for a requirement that is a constraint rather than evidence, though in practice most map to at least one. |
| `work_packages` | The work packages that produce an achieved value for this requirement, or that validate it. |
| `source` | Where the number comes from.  Either a citation into the requirements document, an external standard, a literature reference, or the literal string `derived`. |
| `derivation` | Required when `source: derived`.  A path to the document or notebook that derives the number.  Ignored otherwise. |
| `notes` | Free text.  Caveats, conditions, and anything a reader needs in order not to misread the verdict.  This is where conditional results are recorded. |

## The four senses

`sense` says which direction is better, and it is what `Requirement.evaluate`
dispatches on.

**`min`** means the achieved value must be at or above the stated number.  Used
for sensitivity, isolation, coverage and coherent processing interval.  INS-10
at 10 dB SNR per range cell, INS-15 at 0.05 s coherent processing and INS-23 at
35 dB transmit-receive isolation are all `min`.  The verdict is `goal` if the
achieved value reaches the goal, `threshold` if it reaches the threshold, and
`fail` otherwise.  The margin is achieved minus the level that was met, or
achieved minus threshold when it failed, so a negative margin says how far
short it fell.

**`max`** means the achieved value must be at or below the stated number.  Used
for limits on error, resolution, mass and power.  INS-05 at 10 km virtual range
resolution, SCI-09 at 50 km along-track sampling, SCI-23 at 50 m/s drift
accuracy and INS-26 at 5.8e-8 Allan deviation are `max`.

**`range`** means the achieved value must lie inside `[lower, upper]`.  INS-01's
sounding band is the case this exists for.  `threshold` and `goal` are both
two-element lists, and `validate()` rejects an entry whose `range` threshold is
not a pair.  The margin is the distance to the nearer edge.

**`bool`** is a capability that is either demonstrated or not.  INS-18 vector
receive is the example.  There is no margin, and the verdict is `goal` when the
capability is demonstrated and `fail` when it is not.  There is no intermediate
`threshold` verdict for a boolean, which is a slight asymmetry with the other
senses and is accepted because a half-demonstrated capability is not a useful
thing to report.

A requirement that is not present in the achieved mapping L5 hands to
`RequirementSet.score` is reported as `not_evaluated`, not as a failure.  That
distinction matters.  A campaign that did not exercise Doppler should not be
recorded as having failed INS-09.

## A requirement without a source cannot be used to score

`RequirementSet.validate()` returns a problem for any entry with an empty
`source`, and `tss requirements` exits with status 2 when there are problems.
It also returns a problem for an entry whose `source` is `derived` but which
names no `derivation`.

The rule is not a formality.  The difference between a number that came from the
mission science case and a number that someone picked because it looked
reasonable is the difference between a defensible result and an unfalsifiable
one.  If a threshold is invented in order to make a result pass, that fact is
visible in the diff of this file rather than buried in a script.

The practical consequence when adding a requirement is that you cannot add it
and fill in the source later.  Either cite the requirements document, or write the
derivation note first and cite that.  A derivation note is short: what the
number is, what it is derived from, the arithmetic, and what would change it.
They live under `docs/derivations/`.

The same rule is why `threshold` is required for every non-boolean sense.  An
entry with a goal and no threshold would silently score everything below the
goal as a failure.

## The catalogue, and the requirements that are not scored

The SRM workbook is the requirement set of record, and it holds more than a
simulation can score: mission requirements, bench measurements, inspections,
software requirements and a TBD.  Two files keep it whole without pretending
otherwise.

`config/requirements/srm_catalog.yaml` is generated from the workbook by
`scripts/import_srm.py`.  It carries every requirement ID with the workbook's
own wording, the verification methods (A, S, R, B, I, T, D, O) and the SHA-256
of the workbook it came from.  It is never edited by hand.

`requirements.yaml` names it under `catalog:`.  Every catalogue ID is then
either a scored entry under `requirements:` or an entry under `not_scored:`:

```yaml
not_scored:
  SCI-06:
    category: flowed_down
    scored_through: [INS-05]
    reason: >-
      The virtual range resolution part is scored per band as INS-05.  The
      height sampling part is not yet a metric.
  INS-06:
    category: pending
    work_packages: [WP3]
    reason: >-
      L2 picks its sample rate from the deepest simulated echo, so there is no
      designed digitiser rate to score.
```

The categories are `flowed_down` (scored through the derived requirements named
in `scored_through`), `pending` (scorable in simulation, metric not yet
produced; `work_packages` says who will produce it), `analysis`, `bench`,
`mission`, `software` and `tbd`.  `RequirementSet.validate()` fails on a
catalogue ID that is in neither place or in both, on a scored ID missing from
the catalogue, on a `flowed_down` entry whose targets are not scored, and on a
`pending` entry that names no work package.  The L5 report prints the coverage
line and every not-scored requirement with its reason, after the scored table.

## Keeping the YAML in step with the documents

Three artefacts have to agree:

1. `TSS_Science_Requirements_RevH.docx`, the prose requirement document.  It is
   the authority.  It carries the rationale, the negotiation history and the
   sign-off.
2. `TSS_SRM_RevH.xlsx`, the science requirements matrix, which carries the same
   requirements in tabular form with their traceability.
3. `config/requirements/requirements.yaml` and its generated catalogue, which
   are what actually score results.

The YAML is downstream of the other two.  It is never edited first.  The
procedure for a change is:

1. Change the requirement document and the SRM workbook.  If the change alters
   a threshold, a goal or a sense, the revision letter goes up; a revision is
   not edited in place once results have been scored against it.
2. Run `python scripts/import_srm.py <path>/TSS_SRM_RevX.xlsx`.  It rewrites
   the catalogue and prints which IDs were added, removed or changed.  Review
   the `git diff` of `srm_catalog.yaml`: that diff is the change to the
   requirement set.
3. For each changed ID, amend its scored entry (threshold, goal, sense, unit,
   source, notes) or its `not_scored` reason.  Give an added ID one or the
   other.  Set `revision` to the new letter.
4. Run `tss requirements`.  A non-zero exit means the set is not scorable or a
   catalogue ID is unaccounted for.
5. Run `pytest`.  `tests/unit/test_requirements_catalog.py` fails if the
   catalogue on disk does not match the workbook in `..\Dissertation`, which is
   what catches a workbook edited without the import being rerun.
6. Commit the workbook, the catalogue and the YAML together, with a `Refs:`
   line naming the requirement IDs.

`python scripts/import_srm.py <workbook> --check` writes nothing and exits 1 if
the catalogue is out of date, for use in CI.

Results already scored against an earlier revision are not silently
invalidated.  Each run manifest records the requirement set revision it scored
against, so an old result remains interpretable; it just says Rev F on it.  When
a threshold changes, the affected campaigns are rerun and the old results are
kept until the new ones exist, rather than deleted first.

### Amendments made in place

A change to wording only, with no threshold, goal or sense in the documents
changing, may amend the current revision in place, on Andrew's say.  The
amendment is dated in the requirement document's revision history and in the
SRM's revision notes (`SRM!A2`, `Read Me!B5`), and the catalogue is regenerated
as above.

* **Rev H, 2026-12-04 (WP6 gate G1): SCI-18 and SW-01.**  The SCI-18
  verification (requirement document section 6.5, SRM `Measurement Reqs!F22`)
  now reads: a per-point uncertainty delivered for every retrieved point (pass
  or fail), with the coverage stated with its tails and not scored (within 1
  and 2 sigma, beyond 3 sigma, the share too high outside 1 sigma).  SW-01
  (section 6.4, `Software (tss-sim)!C5`) asks for the same coverage, reported
  and not scored, in place of "the fraction of points lying within their
  reported 1σ".  The threshold, "Ionogram + profile + uncertainty", is
  unchanged.  `requirements.yaml` scores SCI-18 `bool` on
  `sigma_delivered_for_every_point`, which is that threshold.  The earlier
  `range` of 0.60 to 0.76 was a criterion proposed in tss-sim and never a Rev H
  number, so no verdict against a Rev H value changes.  The edit was made in
  the documents' XML, so formatting is untouched.  The wording was drafted in
  the Dissertation's `Plans/SCI18_verification_wording.md`.
* **Rev H, 2026-12-07 (WP6 Phase 2): the SW-01 status.**  The SW-01 status line (section 6.4,
  `Software (tss-sim)!C5`) now says that NmF2 and hmF2 are implemented (WP6 Phase 2) as an estimate with its sigma,
  that their errors and the coverage gap (`nmf2_error_fractional`, `hmf2_error_m`, `coverage_gap_m`) are reported and
  not scored, that the completed segment is model-derived and excluded from the span scores, and that ISIS-1 is
  scored against IRI's peak because the archive carries no scaled F2 parameter.  One row was added to the
  revision history and one sentence to the SRM's revision notes (`SRM!A2`, `Read Me!B5`).  No threshold, goal or
  sense changes, SCI-01's entry is untouched, and the catalogue was regenerated with `scripts/import_srm.py`
  (text changed: SW-01 only).  Edited in the XML as on 2026-12-04; every other paragraph, cell and zip entry
  compares identical, and both files open in Word and Excel.
* **Rev H, 2026-12-31 (WP6 numbers on the final pins, Andrew: "Update the WP6 numbers").**  The quoted numbers and pin
  names moved from `wp6_p6b_*` and `wp6_p6c_*` to `wp6_startdefaults_*`: the SW-01 status line (entry edge, hmF2 46.1 km,
  NmF2 13.9 %, beyond 3 sigma 0.124 and 0.202), the SCI-01 verification, the SCI-23 verification and basis (mean of both
  edges 69, 35 and 30 m/s, entry edge 122, 62 and 54 m/s, pooled 114, 58 and 50 m/s, share within 50 m/s 53, 74 and 77 %,
  edge error 13 and 23 km), the section 5.5 table and the MIS-10 explanation (50 m/s needs 6.09 minutes on the equatorial
  evening and 10.0 on the pool).  The MIS-10 lower bound is kept at 6.6 minutes (Andrew, 2026-12-31) with the analysed limit of 6.09 minutes noted beside it, and no threshold, goal or sense changes.
  The status lines of SCI-05, SCI-07, SCI-18, SCI-23 and SCI-15 were replaced from `verification_status.yaml` (entries
  with `updated: 2026-12-31`).  Done by `Plans/amend_revh_2026-12-31.py` and `Plans/amend_srm_status_2026-12-31.py` in
  the Dissertation repository, one history row and one sentence in the SRM revision notes, and the catalogue was
  regenerated with `scripts/import_srm.py` (text changed: MIS-10, SCI-01, SCI-05, SCI-07, SCI-15, SCI-18, SCI-23, SW-01).

## Reading the traceability in the other direction

`RequirementSet` supports both directions, which is what the dissertation
chapters need.

```python
from tss.requirements import load_requirements

reqs = load_requirements()
reqs.for_claim("C3")          # every requirement C3 is scored against
reqs.for_work_package("WP3")  # every requirement WP3 has to produce
reqs["INS-23"].evaluate(42.1) # score one achieved value
```

From the command line:

```bash
tss requirements --claim C4
tss requirements --json > results/requirements_revG.json
```

The module docstring metadata block described in `CONTRIBUTING.md` closes the
last link, from a requirement ID back to the module that produces an achieved
value for it.  With the YAML, the metadata blocks and the manifests, the chain
runs: science objective, SRM row, requirement, YAML entry, implementing
module, campaign run, manifest, scored assessment.  Any break in that chain
should be visible to one of the checks above rather than to a reader.
