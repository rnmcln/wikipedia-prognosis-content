#!/usr/bin/env bash
# Full pipeline. Steps 1, 2 and 4 query Wikipedia and Wikimedia APIs; the archived
# responses in data/ allow steps 3 and 5 to 8 to be run offline.
set -euo pipefail
if [[ "${1:-}" == "--fetch" ]]; then
  python3 code/01_fetch_revisions.py 2026-11-30T00:00:00Z
  python3 code/02_window_revisions.py
  python3 code/04_pageviews.py
fi
python3 code/03_extract_units.py
python3 code/05_analysis.py
python3 code/06_figures.py
python3 code/07_supplementary_data.py
python3 code/08_tables.py
