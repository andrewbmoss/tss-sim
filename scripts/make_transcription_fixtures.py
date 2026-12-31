"""Write the transcription fixtures: the input cases and the Python reference outputs (WP8, V2).

    python scripts/make_transcription_fixtures.py

Writes tests/fixtures/bridge/transcription_cases.json and transcription_python.json.  Run it after any change to the
Python link budget, sky temperature or collision frequency, then run the MATLAB side
(matlab/tss/tss_verify_transcription.m).  See docs/matlab-python-bridge.md.
"""

from __future__ import annotations

import json

from tss.studies import transcription as tr


def main() -> None:
    paths = tr.repo_paths()
    cases = tr.build_cases()
    paths["cases"].parent.mkdir(parents=True, exist_ok=True)
    paths["cases"].write_text(json.dumps(cases, indent=1) + "\n", encoding="utf-8")
    paths["python"].write_text(json.dumps(tr.evaluate_reference(cases), indent=1) + "\n", encoding="utf-8")
    print(f"wrote {paths['cases']}\nwrote {paths['python']}")


if __name__ == "__main__":
    main()
