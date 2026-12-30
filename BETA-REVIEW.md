# Experimental beta — source review status

The H3 wallet is publicly accessible for limited experimental testing after an
owner-authorized cutover. This candidate addresses the first community review:
signed v2 chat frames, per-sender quotas and session admission changes. Both
chat clients must update; earlier unsigned frames are not authenticated and are
not displayed. Identity/contacts and vault/payment storage formats are unchanged.
The matching hosted source ZIP identifies the live revision. No full audit is
claimed and wider use is not encouraged until material findings are resolved.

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
are encrypted and signed, while traffic metadata, pseudonymous sender keys and mailbox capabilities remain observable. Contacts and message-read state are not encrypted.
Relay retention targets seven days; 30 messages/hour and 100 retained per sender across contacts, with sending paused at capacity. No forward secrecy or recipient-copy deletion
guarantee. No PQ spending or deposits.

Scan limits, 20-input transaction limit, finite 0–999 recovery paths and allocator
state continuity are documented in HARDENING-STATUS.md. Do not blindly resend
an uncertain payment. If wallet integrity, authorization or privacy is in doubt,
stop using the service and contact the maintainer privately.

## Local recovery phrase guard

A new wallet must first display its initial recovery words for backup before a
vault password exists. For an existing unlocked wallet, reveal requires the
current backup password and decrypts the existing vault locally; neither password
nor phrase is sent to the API. Reveal is cleared after 30 seconds, locking,
leaving the Vault tab, losing focus, or page visibility changes. This deters
casual access to an unlocked session, not compromised devices or executable code.
Risk acknowledgment is local, unchecked at each lock, and is not a server-tracked
record of assent. No new storage format or key derivation is introduced.

## Hosted service disclosures

See LEGAL.md for the user-facing consolidated terms and privacy notice.
The legal notice is informational and does not establish a regulatory exemption,
formal legal approval, or waiver of rights that cannot be waived.

## Source provenance

The actual human-readable historical HTML and build patch scripts are the
current form used for modifications. The vendored signer and vault dependency
sections can be reproduced using the recorded pinned inputs. The original
pre-bundling vault entry and historical lockfile remain unavailable; no attempt
is made to invent them. See LICENSING-AND-SOURCE.md and VENDOR-REPRODUCTION.md.
Source distribution and access to a hosted wallet are separate decisions.
