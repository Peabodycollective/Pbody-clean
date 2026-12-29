#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
# If an earlier beta attempt exists, the new per-wallet journal imports its
# public outpoint on the first matching wallet scan or payment check.
sha256sum -c SHA256SUMS
exec python3 pbody.py
