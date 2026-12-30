#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
sha256sum -c SHA256SUMS
python3 check-publication.py
D="$(mktemp -d)"
trap 'rm -rf "$D"' EXIT
cp Pbody-Wallet-1.0.html "$D/original.html"
python3 build-wallet.py
cmp "$D/original.html" Pbody-Wallet-1.0.html
echo "PASS: deterministic final HTML regeneration from bundled source."
python3 test_pending_view.py
python3 test_journal_reorg.py
python3 test_change_allocations.py
python3 test_request_budget.py
python3 test_journal_checkpoint.py
node test_coin_selection.cjs
PBODY_TEST_OUT="$D/simulated-fixtures.json" node test_mainnet_ui.cjs
python3 test_mainnet_api.py "$D/simulated-fixtures.json"
python3 test_public_boundary.py
python3 test_community_review.py
PBODY_TEST_ORIGIN=https://wallet.peabodycollective.com PBODY_TEST_OUT="$D/https-fixtures.json" node test_mainnet_ui.cjs
python3 test_mainnet_api.py "$D/https-fixtures.json"
