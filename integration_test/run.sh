#!/usr/bin/env bash
# The installed program as a real service, under hero_proc and with the real hero_router. First: make run.
# It keeps nothing of a call, so there is nothing to clean up.
set -euo pipefail
exec python3 "$(dirname "$0")/service.py"
