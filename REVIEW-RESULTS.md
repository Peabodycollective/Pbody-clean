# Internal pre-publication review results

Source: saved Stage 2A preview archive (SHA-256
9d76346f240ea2e9709bc981568b5b680a1b1b41734e8c2cbd4a98cfd7db4c67).
Private release checksums passed before changes. The unmodified generated
HTML reconstructed byte-for-byte from the supplied historical build source.
This draft is derived from that version; no VPS changes were made.

Changes: removed machine-specific installer and old live-use instructions;
removed broken unsupported PQ payment button in generated browser UI;
added source-review README, contribution guidance, security disclosure,
threat model, release gates, dependency inventory and offline verification.
Original signing algorithms, RPC methods, API logic, journal and backup
format remain unchanged. Historical source retains public Regtest fixtures;
do not fund fixture addresses or serve it as the mainnet wallet.

Review scope: limited secret-pattern and private-path inspection found
no recognizable embedded actual keys, credential tokens or service IPs
in the review snapshot after removing the installer. The published BIP39
fixture and disposable PQ fixtures are deliberate, not live keys.
This is not exhaustive secret detection, code audit or supply-chain attestation.

Tests: deterministic browser build, pending accounting/chain-mempool
consistency checks, simulated browser signing, independent BIP143
signature verification and tamper rejection, payment review/reservation
and lost response behavior, HTTP guards and encrypted messaging. No
real transactions in tests. Tool versions used in review: Python 3,
Node.js 24.24.0 and Python cryptography 50.0.0.

Vendor verification: all package hashes checked; esbuild 0.25.12
reproduced the entire signer and vault vendor prefix, init sequence and
footer exactly. Full license notices included in archive and generated
HTML. See VENDOR-REPRODUCTION.md. No change to the executable wallet
script. Historical original vault entry and npm lockfile remain absent.

Maintainer selected AGPL-3.0-only. Remaining source-publication blockers:
copyright attribution and authority, corresponding-source completeness,
verified private vulnerability reporting and maintainer final review. This is a source-review draft, not authorization
to launch a mainnet service.

Mainnet deployment blockers remain as described in RELEASE-GATES.md
and THREAT-MODEL.md. Do not misrepresent this review as an independent audit.

## HTTPS boundary candidate — December 28, 2026

Local regression suite passed in localhost and public HTTPS-origin browser
simulation modes. Actual Python HTTP handler integration exercised separate
session cookies, origin and host rejects, wrong ownership proof, modified
body/route, nonce replay, expiry, busy response, and admission ceilings.
Actual generated browser API signatures were verified independently with
Python cryptography. Existing transaction signatures, journal and pending
accounting, recovery and encrypted messaging regressions passed. Deterministic
HTML regeneration and static publication checks passed. No deployed TLS
connection, real browser network, actual VPS configuration or network funds
were tested in this turn. No upstream PCoin consensus code was modified.
