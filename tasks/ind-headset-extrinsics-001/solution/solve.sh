#!/bin/bash
set -euo pipefail
"${VLE_PYTHON:-python3}" "$(dirname "$0")/calibrate.py" "${VLE_WORKSPACE_DIR:-/workspace}"
