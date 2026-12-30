# Private development operations — cutover and restore

This is a proposed runbook for the isolated H3 candidate, not authorization to
install it. Do not change the existing live wallet or PCoin node until owner
approval. Existing GitHub/source-download and HTTPS evidence remains valid for
the frozen release, not automatically for this later candidate.

## Payment state

The journal now includes durable change allocations. It contains public
transaction/outpoint metadata and hashed account identifiers, not seed words,
but is sensitive. Preserve its owner/mode (0700 directory, 0600 file).
A new installation only may initialize under the wallet service account:

    python3 pbody.py --initialize-journal

If an existing state directory or DB is missing, **stop**. Never run that
command to replace lost state. Restore a verified checkpoint after reconciling
all newer submissions, chain and mempool. Existing valid SQLite files migrate
on startup with existing journal rows intact. Freshness of change addresses
is conditional on continuous allocation history. An older checkpoint cannot
prove that later allocations never occurred, including abandoned previews;
historical chain inspection alone cannot prove that either. Seed recovery
still covers every index within the existing range. If history continuity
cannot be established, migrate to a new dedicated wallet instead of claiming
freshness of the old allocation range. Do not automatically rebroadcast.

## Encrypted checkpoint

Generate a dedicated RSA certificate and password-protected private key on an
offline trusted machine, or use an existing verified RSA encryption certificate.
For example, locally with OpenSSL (choose a strong passphrase when prompted):

    umask 077
    openssl req -x509 -newkey rsa:3072 -keyout recovery-key.pem -out recovery-cert.pem -days 3650 -subj '/CN=Pbody journal recovery'
    openssl x509 -in recovery-cert.pem -noout -fingerprint -sha256

Store the private key and its passphrase separately, off the VPS. Copy ONLY
the public certificate to the server and verify its complete SHA256 fingerprint
through an independent trusted channel. Never send the private key, seed
words or vault passwords to the server or chat. The backup procedure uses
standard authenticated CMS encryption and OAEP, not custom cryptography.

Stop only the wallet service, not PCoin, during an explicitly authorized
cutover backup. Confirm it is stopped and capture its exact deployed revision
and path to the journal as the service account. The script's
`--service-stopped` flag is an operator attestation, not an automatic
systemd check. Substitute actual paths/fingerprint/commit:

    python3 scripts/journal-checkpoint.py --certificate recovery-cert.pem --fingerprint VERIFIED_SHA256_WITHOUT_COLONS backup --journal /actual/private/journal.sqlite3 --revision EXACT_40_HEX_COMMIT --output pbody-state.cms --service-stopped

Transfer encrypted file off-host and store the printed SHA256 in a separately
trusted receipt. Encryption prevents reading/modification without detection,
but a recipient public certificate can encrypt new messages too: the CMS file
alone does not authenticate its origin or freshness. Verify the independently
retained digest, revision and time. A backup is a point-in-time snapshot,
not a guarantee of zero data loss; later transactions and allocations must be
reconciled. Protect temporary storage (private plaintext SQLite copies exist
during the operation; deletion is not secure erasure). The script deliberately
does not back up relay ciphertext, which has separate privacy retention.

On the offline machine, after verifying the receipt, run an isolated drill
with a new path; the private key may prompt for its password:

    python3 scripts/journal-checkpoint.py --certificate recovery-cert.pem --fingerprint VERIFIED_SHA256_WITHOUT_COLONS drill --input pbody-state.cms --output-dir restore-drill --private-key recovery-key.pem

Check PASS, compare journal counts and verify on the separate test service.
Do not overwrite live SQLite files. Retain old source and state and document
cutover, exact versions, operator, recovery-point time and latest
reconciliation before deployment. A real restore drill must verify journal
reservations and allocator continuity as well as file integrity.

## Acceptance work requiring the live test environment

- Regtest: run the already prepared pinned-PCoin integration harness against
  verified binaries. Record binary hashes, chain/genesis, result and logs.
- Runtime: retrieve existing upstream failed-test report rather than rerunning
  unchanged suites blindly; establish installed Core, Python, cryptography,
  OpenSSL, Caddy and OS package versions. Review actual dependency advisories
  and determine applicable patches before changing runtime.
- Private gated deployment: verify loopback-only upstream/RPC, separate HTTPS
  sessions and devices, source archive correspondence, backup recovery,
  stale/unsynced node behavior, concurrent load and proxy timeouts, large scan
  latency, failed/uncertain payment handling and safe restart/rollback.
- Monitor service health, stale chain/sync and peer status, TLS renewal,
  journal capacity, filesystem space, rate/worker rejection and backup age.
  Route alerts to an operator without addresses, xpubs, signed raw transactions,
  credentials, private messages or request bodies. Test alert delivery.
- Emergency stop: keep access gate; close public wallet route or stop only
  Pbody on suspected compromise, preserve evidence/state and reconcile uncertain
  transactions. Never clear reservations or distribute a replacement source
  without review. Restore only from independently verified state, check
  signatures/source, run affected acceptance tests, and obtain explicit
  approval before reopening. Follow SECURITY.md for private reporting.
- Independent security assessment and remediation remains a beta gate; code
  author self-review is not an independent audit.

This work is deliberately separate from the already-complete frozen-source
GitHub publication preparation. No aesthetic work is included.
