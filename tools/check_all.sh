#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python tools/sync_api.py
python -m compileall -q src custom_components tests tools
python -m unittest discover -s tests -v
python -m pip check
