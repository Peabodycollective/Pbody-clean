# Development and verification evidence

Pbody is an independent PCN wallet and communications source-review project. This repository begins with a privacy-reviewed snapshot derived from the December 28, 2026 HTTPS review candidate. The snapshot is a new Git history, not a recreation of earlier development commits.

## Source integrity

The published snapshot omits private operational records, summarizes the development roadmap, and updates publication documentation and the checksum manifest. Runtime wallet files and generated HTML are unchanged relative to the reviewed candidate.

Use the current SHA256SUMS file to verify this source snapshot. The GitHub Actions workflow verifies the browser rebuild, runs simulated wallet tests, and creates a checksum-verified review ZIP on successful main-branch builds. Build artifacts are review candidates, not approved production releases.

## Validation recorded on December 28, 2026

- Deterministic reconstruction of the generated browser wallet.
- Pending accounting and confirmation/reconciliation checks.
- Simulated browser signing and independent cryptographic signature verification.
- Transaction intent, fee and recipient tamper rejection; wrong-chain rejection.
- Encrypted messaging and account ownership proof verification.
- HTTPS-origin simulation, HTTP session isolation, request binding, replay/expiry and resource limits.
- Byte-for-byte reproduction of pinned vendor sections, initialization sequence and bundled notices using the preserved vendor/compiler evidence.

All automated transaction tests use simulated inputs and mocked node behavior. No live funds, independent security audit or production deployment approval are implied. See REVIEW-RESULTS.md, RELEASE-GATES.md and VENDOR-REPRODUCTION.md for scope and limitations.

## Publication policy

Include only reviewed source, documentation, test fixtures, dependency metadata and license notices. Do not include private infrastructure records, personal contact details, credentials, wallet data, runtime logs or earlier private archives. Use public disposable fixtures only. A limited static privacy check is not an exhaustive security audit.
