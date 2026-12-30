# Release gates — current experimental beta

This file supersedes historical checklist status; archived evidence remains in
HARDENING-STATUS.md, OPERATIONS-HARDENING.md and prior Git history. Public source
and wallet access are not an assertion of production readiness or a full audit.

## Completed evidence

- [x] Exact public source repository, matching hosted candidate archive and
  published license/notices; deterministic build and vendor reproduction.
- [x] Private vulnerability reporting, protected main, pinned CI workflow,
  read-only workflow permissions and secret scanning.
- [x] Owner private wallet acceptance and public HTTPS cutover; loopback-only
  wallet/RPC, restricted proxy admin, exact served wallet and archive, API denial
  without session/ownership proof, monitor and rollback verified.
- [x] Offline transaction, signing, accounting, change and recovery regressions;
  isolated real PCoin Core Regtest maturity, confirmation, restart, reorg and
  conflicting-spend scenarios (not a live load test).
- [x] Encrypted checkpoint transfer and pre-migration isolated recovery drill;
  daily encrypted backups, hourly relay expiry and local five-minute monitoring.
- [x] First independent community source review received: no discovered outsider
  fund/key theft in examined code, simulated regressions passed, concrete
  messaging and session findings reported. Not a comprehensive audit.

## First review remediation candidate (deployment separately verified)

- Signed v2 relay frames, sender verification on receipt and server-side sender/
  IP quotas; old unsigned messages are not displayed. Both clients must update.
- Ten-minute unused-session and 15-minute proven idle expiry, bounded unproven pool with reclamation.
  Distributed abuse remains possible; local monitoring and access rollback retained.
- Accurate public-beta and contact storage disclosures; warn about abandoned
  change-index allocations and external recovery scan gaps. Do not recycle indices
  without proving that signed/pending transactions cannot conflict.

## Outstanding / before wider production use

- [ ] Review exact remediation revision and confirm deployment; resolve material
  findings. Full independent crypto/dependency assessment remains outstanding.
- [ ] Record final clean-device seed/backup recovery and actual post-H3 checkpoint
  drill, signed release provenance, ongoing recovery/rollback evidence.
- [ ] Continue monitoring load, relay capacity, journal/disk growth, stale node
  and uncertain submissions. External notifications deferred for supervised beta.
- [ ] Review remaining upstream Core test discrepancies and corresponding-source
  rights/completeness, including missing historical entry and original lockfile.
- [ ] PQ spending/deposits excluded until independently validated; not a beta gate.

Use dedicated low-value wallets only. No broad promotion or production-safety
claim. Current support and private reporting details are in SECURITY.md.
