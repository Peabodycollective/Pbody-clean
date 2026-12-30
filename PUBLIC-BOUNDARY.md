# Pbody 1.1 — HTTPS multi-user review candidate

This revision replaces the private-preview web security boundary. It is the same
self-custody wallet, same BIP84 account derivation and encrypted backup format,
same transaction policy, same data directories and same restricted node RPC.
No personal wallet or node credentials are distributed. No funds moved by tests.

## Architecture

- The public origin is exactly https://wallet.peabodycollective.com. Local
  development remains http://127.0.0.1:8788. Python binds only to the IPv4
  loopback interface in both modes. The proxy preserves the original Host and
  overwrites the client IP header; the upstream is not Internet-accessible.
- Every browser receives an independently random session cookie plus a
  session-bound anti-CSRF token on the HTML page. The HTTPS cookie is
  host-only, Secure, HttpOnly and SameSite=Strict. Four-hour maximum lifetime; unproven sessions expire after ten minutes, proven sessions after 15 minutes of inactivity; reload after expiry. Restart invalidates sessions, not wallet state.
- All wallet-specific requests carry a single-use random nonce and an ECDSA
  signature of SHA-256 over a domain-separated string containing the origin,
  CSRF token, exact route, nonce, and SHA-256 of the exact request body. The
  already-vendored HDKey.sign signs using the unlocked BIP84 account key
  locally; Python cryptography verifies the low-S compact signature against
  the compressed public key in the supplied checksum-validated account xpub.
  There is no new seed derivation, remote signing, password upload or custody.
  An arbitrary xpub alone never authorizes journal or wallet operations. Proofs
  are rejected if replayed, modified, cross-session or routed elsewhere.
- Status requires a session but no wallet proof. Chat v2 uses pairwise ECDH-derived mailbox capabilities, encrypted payloads and signatures from the separate wallet-derived identity key. Sending requires a valid frame signature; receiver verifies against the expected contact identity. The relay exposes ciphertext to holders of the mailbox capability and sender identity. Old unsigned frames are not displayed. The server can link a sender pseudonym across mailboxes; no account xpub is required for chat.
  No claim of anonymity or forward secrecy.
- Admission limits: 512 total sessions, at most 128 unproven, 24 sessions per observed IP; unused sessions reclaimed without evicting proven sessions; 4096 proof nonces per session, bounded global/IP/
  session weighted budgets, maximum 12 upstream request threads, and a
  nonblocking single dispatch lock preserving existing node/journal
  serialization. Busy responses are deliberate; no automatic payment retry.
  The Caddy proxy must bound request duration. These are initial limits, not
  a verified capacity rating. Distributed or self-generated identity abuse can still exhaust capacity. Chat also has an IP admission budget, 30 messages per sender per hour, 100 retained per sender across all mailboxes (sending pauses until messages expire, up to seven days), and 2,000 signed messages globally. Older unsigned records expire separately; no sender can evict another sender’s messages.
- The browser retains its original CSP script hash; deterministic build
  recalculates it. No CDN analytics, scripts or dependencies are fetched at
  runtime. HTTPS prevents ordinary transit tampering, but a compromised
  hosting account or server can still alter JavaScript; use test-only funds
  until the independent review and release authentication gates close.
- Python cryptography is now a runtime dependency (Ubuntu package
  python3-cryptography). Browser cryptography/vendor bundle is unchanged.
  The OS package must stay patched. No handwritten elliptic curve arithmetic.
- A source link on the wallet page targets /source.zip; the proxy must serve
  the exact matching reviewed source archive, including license notices.

## Deployment status

The hosted wallet is publicly accessible for limited experimental beta. The operator retains emergency access restriction capability. Gatekeeping is separate from API authorization, not a security substitute. No mandatory personal accounts.
This is not a certification of safety for unrestricted public funds.
No server or DNS changes were performed by the candidate build.

Known remaining gates: independent adversarial/crypto review, live HTTPS and
cross-device restoration, upstream Core test failure characterization,
reorg and replacement reconciliation, address recovery/change policy and
large-UTXO limitations, load and operational recovery exercises, verified
release signing, licensing provenance/maintainer approval. Coin selection,
coinbase maturity and pending spending policy are unchanged from Stage 2A.
Keep tests on dedicated low-value wallets. No seed phrases or credentials
should be included in support reports.

## Regression command

Run bash review-check.sh with Python cryptography and Node installed. This
tests deterministic UI rebuilding, isolated synthetic browser payment and
recovery, independent transaction-signature and API-proof verification,
pending accounting, and HTTP session/proof/rate controls. It does not contact
the mainnet, verify a deployed TLS proxy or simulate a distributed attack.
