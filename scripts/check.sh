#!/usr/bin/env bash
# Lint and test. Needs only uv, no API keys; CI runs the same file.
set -euo pipefail
cd "$(dirname "$0")/.."
uv sync -q --frozen --no-install-project
uv run --no-sync ruff check .
uv run --no-sync pytest -q -p no:cacheprovider
