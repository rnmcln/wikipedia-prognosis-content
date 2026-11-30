#!/usr/bin/env bash
# Reproduce all derived data, tables and figures from the archived revisions.
# Offline by default. With --fetch, revisions, page views and citation metadata
# are retrieved again from the web (network access required; set NCBI_API_KEY
# optionally for PubMed requests).
set -euo pipefail
export SOURCE_DATE_EPOCH=1769040000
cd "$(dirname "$0")"
if [[ "${1:-}" == "--fetch" ]]; then
  python3 code/01_fetch_revisions.py
  python3 code/02_window_revisions.py
  python3 code/03_pageviews.py
fi
sha256sum --quiet -c data/raw/SHA256SUMS
sha256sum --quiet -c data/derived/rules_sha256_initial.txt
python3 -m pytest -q tests
python3 code/04_extract.py
python3 code/05_citation_metadata.py
python3 code/06_analysis.py
python3 code/07_figures.py
python3 code/08_tables_and_values.py
python3 code/09_verification_package.py
python3 code/11_audit_package.py
echo "done"
