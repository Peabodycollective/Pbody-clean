# Release gates — current status

## Before source-review publication (not mainnet launch)

- [x] Review snapshot selected: privately tested Stage 2A, not draft Stage 2B.
- [x] Machine-specific installer and prior mainnet operation instructions excluded.
- [x] Obsolete PQ payment control removed from generated classical UI.
- [x] Documentation, threat model and security reporting policy drafted.
- [x] Maintainer selected AGPL-3.0-only.
- [ ] Confirm copyright attribution and rights to license the original code.
- [x] Verify dependency archive hashes, embedded vendor code reproduction
      and license notices (including micro-packed). Reconstructed pins, not
      the original historical lockfile; see VENDOR-REPRODUCTION.md.
- [ ] Enable and verify private vulnerability reporting in repository.
- [x] Internal package review, tests and third-party provenance evidence.
- [ ] Review corresponding-source completeness and plan for AGPL compliance
      before public distribution; historical vault entry remains unavailable.
- [ ] Final maintainer review, including contribution and dual-license policy.
- [ ] Publish source-only community review after these gates close.

## Before any public mainnet service

- [ ] Verify incoming/outgoing pending activity, transition to confirmed,
      realistic multi-wallet use, dropped/replaced/conflicting transactions,
      deep reorgs and browser/server restart/restore; preserve reservations.
- [ ] Industry-informed coin selection, scalable discovery, fresh change
      addresses and recovery indexing, coinbase maturity, large UTXO sets,
      consolidation and explicit handling of operational limits.
- [ ] Prove encrypted backup/protocol compatibility across clean browsers
      and devices; verify supported receive/send formats.
- [ ] Resolve or rigorously characterize failed upstream Core tests; verify
      binary provenance, independent chain agreement and PQ activation
      behavior. pc1z remains excluded unless separately validated.
- [ ] Independent crypto, dependency and adversarial security assessment;
      fix findings and rerun tests.
- [ ] Production domain/TLS, per-user security, abuse limits, privacy,
      least privilege, private RPC, safe logs, backups, recovery exercises.
- [ ] Provide prominent source access for the exact hosted revision; confirm
      corresponding-source and license notices under AGPL.
- [ ] Signed releases, authenticated distribution and documented rollback.
- [ ] Limited mainnet beta; review risks and feedback before public release.

## Current private-preview limits

100 matched confirmed outputs, 20 inputs per transaction, recovery
indices 0–999 per branch, fixed change index 0, fee policy 1–10 sat/vB
with preflight and absolute cap, native P2WPKH only, coinbase excluded
from spendable funds. Pending view max 128 mempool transactions / 5,000
input/output records. These are private-preview bounds, not consensus
limits. Exceeding a bound must fail explicitly, not show a false zero.

Stage 2B is draft work (not deployed or included): increased UTXO
capacity and bounded fee-aware selection. Neither stage is public-ready.

## HTTPS boundary update

- [x] Implemented independently scoped sessions, signed account-specific
      requests, replay resistance and bounded API admission.
- [x] Synthetic HTTP isolation and browser signature integration tests.
- [ ] Verify live proxy configuration, origin, HTTPS cookie, certificate,
      source download, gate behavior and direct-port isolation.
- [ ] Cross-device tests with dedicated wallets; restore, send, receive,
      pending and messaging. Independent review and other gates above remain.

## Isolated H2 candidate (not deployed)

See HARDENING-STATUS.md for implemented 500-output capacity, bounded selection and coinbase maturity policy, offline test evidence and remaining real-node integration and scalability gates. Fixed change, the 20-input bound and recovery range remain unchanged.

## Isolated H3 candidate (not deployed)

Durable change allocation, bounded node work, explicit journal state protection, browser stale-response handling and encrypted checkpoint/drill tooling are implemented. See HARDENING-STATUS.md and OPERATIONS-HARDENING.md. Real-node, live proxy, off-host restore, dependencies and independent assessment remain open.
