# Private development hardening checkpoint — Stage 2B

Not the frozen publication candidate and not deployed. Derived from the
H1 reorganization correction. The baseline already provided local signing,
Core preflight, 2,000-path recovery, session/ownership proof isolation,
encrypted backup, and bounded Stage 2A accounting. Those mechanisms are
preserved rather than reimplemented.

## H2 changes

- Confirmed scan and accounting limits aligned at 500 outputs (previously
  100); the existing 20-input transaction bound, fee constraints and
  recovery indices 0–999 remain. The node's live output evidence must match
  the scan height, amount, script, coinbase flag and confirmations; invalid
  and duplicate outputs fail closed. Mature coinbase outputs become eligible.
- PCoin pinned v1.5.3 source, commit
  da8b88f7236757dac6d15af84dd34827cf44a3c4, defines COINBASE_MATURITY=100
  in consensus.h. tx_verify.cpp rejects spend height minus coin height
  below 100; next-block eligibility is therefore at 100 confirmations.
  Browser, server review and accounting independently honor this boundary;
  Core testmempoolaccept remains authoritative. Immature rewards still
  appear separately in observed balance.
- The prior unretained Stage 2B draft described 500 outputs and exact/smaller
  coin choice, keeping 20 inputs. The new bounded effective-value helper
  realizes that documented approach using the existing signer; it is not a
  copy of Bitcoin Core's coin selection or a globally optimal solver.
  Exact single/two/multi-input no-change candidates, smaller singletons
  and largest-first feasible fallback; deterministic bounded search;
  change is at least 546 sat or exactly zero. No hidden extra fee from a
  dust remainder. Sweep selects at most 20 positive-effective-value inputs.
- Existing fixed change index 0 is *not* changed here. Fresh change must
  survive multi-device use and backup restoration without relying solely on
  currently unspent outputs or a local counter. It remains open.
- Test fixtures exercise 99/100 maturity, rollback below maturity, 500/501
  scan boundary, browser refusal of immature rewards, actual local
  ECDSA signing with mature coinbase fixture plus Core-mocked check and
  broadcast, selection edge cases and 256 brute-force feasibility comparisons.
  Real coinbase mining/spending and reorg behavior on pinned PCoin Regtest,
  actual 500-output scan latency and independent review remain required.

## Primary references (retrieved pinned source)
- https://github.com/pars5555/pcoin/blob/da8b88f7236757dac6d15af84dd34827cf44a3c4/src/consensus/consensus.h
- https://github.com/pars5555/pcoin/blob/da8b88f7236757dac6d15af84dd34827cf44a3c4/src/consensus/tx_verify.cpp
- https://bitcoincore.reviews/17331 (effective-value and bounded search approach)

Original release documents describe the archived Stage 2A / HTTPS review
candidate unless expressly updated. This checkpoint does not authorize
deployment, publication, use of real funds, or an unrestricted beta.

## H2 follow-up — disposable integration harness

`test_regtest_journal.py` launches a new, temporary PCoin Regtest process
with a unique RPC port, empty configuration, no peers and a pinned Regtest
genesis check before any wallet or mining operation. It creates a disposable
wallet and journal, tests 99/100 maturity, confirmation, restart, reorg,
maturity rollback, reconfirmation and a competing confirmed spend. It never
uses the existing wallet service, wallet files or mainnet. Syntax and CLI
help verified here; real execution is still pending because this workspace
has no PCoin binaries. On a machine with the pinned daemon and CLI:

```sh
python3 test_regtest_journal.py --daemon /path/to/bitcoind --cli /path/to/bitcoin-cli
```

Pinned genesis source: https://github.com/pars5555/pcoin/blob/da8b88f7236757dac6d15af84dd34827cf44a3c4/src/kernel/chainparams.cpp

## H3 — durable change and bounded payment work

- New change allocations are scoped to the wallet's proven account key and
  committed in the existing SQLite journal using an immediate transaction.
  Abandoned previews retire their indices; index zero is reserved for legacy
  recovery. Change indices 1–999 are locally re-derived before review and
  again before signing, then bound to the exact preflight transaction ID.
  Neither another account nor another signed transaction can reuse a bound
  allocation. No-change exact payments and sweeps require no allocation.
- Existing current UTXO scans advance past observed change indices, including
  held or otherwise ineligible outputs. A seed/older encrypted vault still
  recovers all 2,000 paths independently of the journal. Cross-device allocation
  freshness requires continuity of the same server journal. A stale/lost
  journal or externally used, already-spent change addresses cannot be fully
  discovered from current UTXOs; do not claim historical non-reuse in those
  cases. Before using restored allocator state, reconcile the full relevant
  history and newer submissions or migrate to a new independently backed-up
  wallet. The 999-allocation capacity is explicit and requires later expansion
  or migration before exhaustion; exact no-change and sweep remain possible.
- Production startup checks journal integrity and refuses to silently recreate
  missing state. A brand-new install requires explicit initialization, never
  to recover a missing journal from an existing deployment.
- The scan checks mempool sequence and chain tip before/after live output
  verification; a changing snapshot is rejected rather than displayed as a
  complete balance. The HTTP worker shares one 45-second RPC budget across
  all node calls. A timed-out broadcast remains an uncertain durable pending
  transaction. A timed-out Core task may continue inside Core; real-node
  capacity and failure behavior still need measurement.
- Browser requests have timeouts, manual lock is available during in-flight
  work, and wallet/intent epochs prevent late review responses from restoring
  cleared signed data. Web Locks do not indefinitely queue a payment behind
  another tab.
- New `scripts/journal-checkpoint.py` prepares a private, encrypted SQLite
  checkpoint using OpenSSL CMS AES-256-GCM and a pinned offline recipient RSA
  certificate with OAEP/SHA-256. The restore drill accepts a fresh isolated
  directory only; it never installs state. Actual disposable local encryption,
  decryption, state equality, wrong certificate, tamper and overwrite denial
  tested. Off-host transfer, trusted receipt and actual VPS restore remain
  operator-run. See OPERATIONS-HARDENING.md.
- New offline tests: concurrent same-account allocation, independent account
  isolation, binding, restart persistence, observed outputs, exhaustion,
  clean browser seed restore with nonzero change, locked in-flight preflight,
  unavailable tab lock, changing mempool, cumulative RPC budget and missing
  production journal protection. Existing offline suite retained.

No deployment, launch, GitHub publication or mainnet transaction is authorized.
