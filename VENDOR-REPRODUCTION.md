# Reproducible vendor verification

The pinned vendor packages and esbuild 0.25.12 reproduce the original
browser vendor sections exactly. This is an independent reconstruction
using the current evidence, not an original historical build record.

- All 10 candidate npm archives matched their recorded SHA-256 and registry
  SHA-512 integrity values and internal package identities.
- esbuild Linux x86-64 archive and extracted compiler matched pinned hashes.
- QR generator matches the original source byte-for-byte after trimming
  surrounding whitespace.
- Complete signer bundle: 218550 bytes, SHA-256
  ed914226637671d664d53f1b35561195bafbcd1f2cb3651be584369a91fcb836.
- Vault generated vendor prefix: 136457 bytes, SHA-256
  2b29208e7a14d804daa422c6a204392eb56e2095d4a8ee5f81d9e4fb0e105cd0.
  Its six module initialization calls and bundled license footer match too.
- These sections are identical in historical source and generated wallet.

vendor-rebuild/signer.js is a minimal reconstructed export entry.
vendor-rebuild/vault.js is a synthetic probe to reproduce the vendor
prefix and initialization; it is NOT the original application source
and must not replace the vault application body. The full original vault
application entry is not recovered; the tested historical app body remains.
Identical code establishes correspondence to the pinned package bytes, not
that those packages are bug-free or that registry metadata is independently
authenticated. The two hashes package versions have identical bytes for
all referenced ESM modules, so their historical package version is inferred
from the separately pinned Curves dependency relationship.

## To repeat in an isolated Linux x86-64 development environment

Using the previously collected Pbody-Vendor-Evidence.tar.gz and
Pbody-Build-Evidence.tar.gz:

    python3 verify-vendor.py /path/to/Pbody-Vendor-Evidence.tar.gz /path/to/Pbody-Build-Evidence.tar.gz
    bash review-check.sh

The verifier extracts the pinned packages only in a temporary directory,
checks digests, executes the verified compiler (not package scripts or
bundled JS), and compares output. The regression script uses simulated
transactions; no real RPC node, secrets, or funds are needed. Run neither
on the production VPS. The exact evidence can be independently retrieved
using collect-vendor-evidence.py and the compiler tarball listed in the lock.
No binary or package tarballs are part of this distribution.

Reconstruction passes do not waive the independent audit, upstream Core
test characterization, recovery, reorg, user isolation, public deployment
and limited beta gates. No VPS changes have been made.
