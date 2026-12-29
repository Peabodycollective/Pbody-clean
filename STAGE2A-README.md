# Pbody 1.1 Stage 2A — private accounting preview

This is an incremental preview of the verified Pbody 1.0 release, NOT public
production approval. The original HTML filename is retained for compatibility.
The original encrypted wallet format, derivation paths, signing logic, transaction
preflight, journal schema, message protocol, and current spending restrictions
are retained. The service still listens on 127.0.0.1:8788.

## Changes

- Read-only account snapshot reuses PCoin Core scantxoutset and a stable
  getrawmempool(false,true) sequence with getrawtransaction for observed mempool
  transactions, and rejects snapshots if the active chain or mempool changes.
- Displays available funds, observed total, pending receipts, pending change,
  reserved confirmed outputs, and mining outputs (still excluded from spending).
- Pending activity shows net wallet change, 0 confirmations, txid and wallet
  input/output amounts. Fee shown only when all input amounts are known from
  wallet-owned outputs. No pending outputs are signed or spent.
- Polls when unlocked and visible on Overview or Activity, about every 25–30
  seconds; refreshes after successful submission; Activity reloads recent
  confirmed history when a previously visible pending transaction disappears
  and block height changes while Activity is open. Manual refresh remains.
- Core RPC allowlist requires two additional read-only methods:
  getrawtransaction and getmempoolinfo. Existing credentials remain unchanged.
- Unavailable or inconsistent snapshots are explicitly reported, not interpreted
  as zero. A node's mempool is a local observation, not a network-wide guarantee.
- Bounded private preview: max 128 mempool transactions, 5000 input/output
  records, 100 confirmed matching outputs, existing receive/change scan 0–999.
  Larger snapshots explicitly fail. This is not a scalable public index.

## Regression checks

Run from extracted folder:
  sha256sum -c SHA256SUMS
  python3 test_pending_view.py
  PBODY_TEST_OUT=/tmp/pbody-stage2-test.json node test_mainnet_ui.cjs
  python3 test_mainnet_api.py /tmp/pbody-stage2-test.json

Python API regression requires cryptography and browser fixture requires Node.js.
Developer tests used mocked Core, not live money or the exact Android UI.
All three scripts passed. No funds were broadcast in the test environment.

## Deployment boundary

The original machine-specific installer is deliberately excluded from this source-review draft. No public deployment or funding is authorized by this snapshot.
Preserve /var/lib/pbody and all browser wallet storage. Do not copy credentials,
seed phrases, or journal data into this archive. Do not expose 8788 or 9443.
README.md and RELEASE-GATES.md govern community review. These historical notes describe the private Stage 2A build.

## Remaining Stage 2 work

Live test with dedicated test funds; compare observed receipts, change, fees
and confirmation with official Android wallet. Reorg, dropped/uncertain
submission journal reconciliation and long outage recovery remain release
gates. Polling and coherent mempool reads tested only with mocks so far.
Fresh change derivation, larger UTXO discovery/coin selection and input capacity,
mature/immature coinbase distinction and spending, and controlled consolidation
are separate changes, not included in this preview. No public launch or PQ
spending. Independent security review and upstream Core test assessment remain.
