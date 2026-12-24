"""Write the configuration files of the WP7 crossed grid.

    python scripts/make_wp7_configurations.py           # write config/configurations/wp7_a1_<alt>km_<len>m_<class>.yaml
    python scripts/make_wp7_configurations.py --check   # write nothing, exit 1 if a file differs from the grid

The grid is ``trade_space.grid`` of ``config/campaigns/trade_space.yaml``.  The files are generated and are
not edited by hand, so a change of the grid is a change of the campaign file and a rerun of this script.
"""

from __future__ import annotations

import argparse
import sys

from tss.config import config_dir
from tss.studies import trade_space as ts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if a file is missing or differs")
    args = ap.parse_args()
    files = ts.configuration_files(ts.load_grid({})["grid"])
    out_dir = config_dir() / "configurations"
    bad = []
    for name, text in files.items():
        path = out_dir / name
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                bad.append(name)
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
    if args.check:
        print(f"{len(files) - len(bad)} of {len(files)} files agree with the grid" + (f"; differ or missing: {', '.join(bad)}" if bad else ""))
        return 1 if bad else 0
    print(f"wrote {len(files)} files to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
