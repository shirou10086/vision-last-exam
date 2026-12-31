#!/bin/bash
set -euo pipefail
"${VLE_PYTHON:-python3}" "$(dirname "$0")/recover.py" "${VLE_WORKSPACE_DIR:-/workspace}"
