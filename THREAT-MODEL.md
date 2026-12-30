# Threat model — source review boundary

Assets: recovery words, signing keys, encrypted backups, transaction intent,
balances, account xpub, contact identity keys, messaging keys, relay metadata,
release files and server RPC credentials.

Browser -> application API -> restricted local Core RPC -> PCoin peers.
The browser downloads executable JavaScript from the application host. The
account xpub is sent to the API; private keys are not intended to cross
that boundary. The host is trusted to deliver correct code and node data.
TLS does not eliminate a malicious or compromised host. Such a host can
replace both the HTML script and its embedded CSP hash. Browser extensions,
malware or device access can subvert local keys.

## Controls observed

- Browser-generated entropy, encrypted local backup (PBKDF2-SHA256, 600,000
  iterations, AES-GCM), local signing and reviewed fees/outputs. This is
  not a crypto audit or memory-erasure guarantee.
- Host/origin/token checks, loopback bind, request bounds, restrictive
  meta CSP and selected response headers. The shared process token is NOT
  per-user authorization.
- Core preflight, journal recorded before broadcast, unique txid and
  input reservation/reconciliation; bounded input and fee policy.
- Mainnet genesis and sync checks, explicit PQ-disabled policy.
- Encrypted message bodies, individually signed v2 relay frames, and signed identity protocol; static ECDH
  has no forward secrecy and relay metadata remains visible to the operator.
- Separate pending account view with bounded coherent snapshot checks;
  it never authorizes spending pending funds.

## Unresolved high-priority risks (not accepted for production)

1. Server-side code delivery/dependency substitution: independently
   authenticated release distribution, dependencies, signatures and rollback.
2. Public multi-user API: ownership proofs, rate/work limits and isolation implemented; distributed resource exhaustion and self-created identity abuse remain residual risks. Monitor live use.
3. Journal/reorganization: confirmed entries are not comprehensively
   revalidated across reorgs; recent-block reconciliation is bounded.
   Exercise restart, eviction, replacement, conflicts, retries and races.
4. Address recovery: finite scan range, reused change index and safe
   restoration of address-allocation state require improvement.
5. Core trust: verify pinned build provenance, upstream test failures,
   independent chain agreement and behavior around PQ activation.
6. Local wallet/identity protocols: independent crypto/library review;
   backup corruption, wrong passwords, browser storage, recovery, identity
   lifecycle and messaging metadata.
7. Operations: DoS stress, alerting, backups, restore drills and incident
   response.

Community review is intended to find defects, not certify handling of
funds. Private mainnet testing remains separate.

## Boundary revision

The shared-token risk in item 2 is addressed in code by per-browser sessions
and signed, route/body-bound account proof (PUBLIC-BOUNDARY.md). Mailbox access
remains capability-based. Rate and concurrency limits are bounded but are not
proof of Internet-scale availability; hosting/proxy compromise and distributed
resource exhaustion still matter. Live proxy verification and external audit
remain open.

## Isolated hardening candidate update

H1 revalidates recorded confirmations and reserves orphaned transaction inputs; H2 checks coinbase maturity, consistent scan evidence and bounded selection. Offline tests are not real-node reorg, multi-user load or independent security evidence.
