# Experimental beta — source review status

This source candidate builds on the H3 private review revision. Its presentation
cleanup does not change the executable wallet script, CSP hash, API, signing,
payment journal, storage formats or network rules. Prior evidence relates to
the original H3 logic; the updated source candidate is not automatically the
exact live hosted build until separately deployed. No formal human audit is
claimed and source review is not authorization to expose a live wallet publicly.

## Community review

Review key derivation, vault encryption, transaction intent and signing, session
and proof authorization, replay protection, per-wallet isolation, pending/reorg
accounting, change allocation and recovery, dependencies, privacy and failure
bounds. Use only local disposable fixtures. Report concrete security concerns
privately; see SECURITY.md. No private VPS access or actual funds are needed.
Resolve material findings before wider wallet access.

## Experimental terms

Use a dedicated low-value PCN wallet; retain offline recovery words and encrypted
backups. The host serves executable JavaScript and the browser/device is trusted
with secrets. HTTPS and local signing do not protect against a compromised host
or device. The API receives account xpubs, signed transaction data and network
metadata. The journal retains account identifiers, transaction IDs, input
outpoints, state, timestamps and allocated change indices for reconciliation;
encrypted checkpoints contain this metadata. This is not anonymity or a promise
of immediate deletion. Public chain history cannot be erased. Message payloads
are encrypted, while traffic metadata and mailbox capabilities remain observable.
Relay retention targets seven days; no forward secrecy or recipient-copy deletion
guarantee. No PQ spending or deposits.

Scan limits, 20-input transaction limit, finite 0–999 recovery paths and allocator
state continuity are documented in HARDENING-STATUS.md. Do not blindly resend
an uncertain payment. If wallet integrity, authorization or privacy is in doubt,
stop using the service and contact the maintainer privately.

## Source provenance

The actual human-readable historical HTML and build patch scripts are the
current form used for modifications. The vendored signer and vault dependency
sections can be reproduced using the recorded pinned inputs. The original
pre-bundling vault entry and historical lockfile remain unavailable; no attempt
is made to invent them. See LICENSING-AND-SOURCE.md and VENDOR-REPRODUCTION.md.
Source distribution and access to a hosted wallet are separate decisions.
