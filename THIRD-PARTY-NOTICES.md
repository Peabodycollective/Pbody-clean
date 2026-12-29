# Third-party notices

All identified embedded vendor libraries declare MIT. Preserve the full
notices in LICENSES/ and the generated wallet's third-party license section
when distributing the wallet. The package-specific notices were compared
against the verified registry tarballs, including micro-packed 0.7.3.
qrcode-generator 1.4.4 does not ship a standalone license file in its npm
tarball; the matching JS source contains the copyright and MIT attribution
header. QR-LICENSE.txt retains that attribution and full MIT text.

| Component | Version in reconstructed build |
|---|---|
| @scure/bip39 | 1.6.0 |
| @scure/bip32 | 1.7.0 |
| @scure/base | 1.2.6 |
| @scure/btc-signer | 1.8.1 |
| @noble/hashes | 1.8.0 (vault), 1.8.2 (signer) |
| @noble/curves | 1.9.7 (vault), 1.9.8 (signer) |
| micro-packed | 0.7.3 |
| qrcode-generator | 1.4.4 |

VENDOR-LOCK.json records the exact tarball digests and reconstructed
dependency trees. See VENDOR-REPRODUCTION.md for scope and verification.
Original pre-bundling application source and the historical npm lockfile
are not supplied. esbuild is a separate build tool; no compiler binary or
npm tarballs are distributed in this draft. PCoin Core is separately
installed; no Core binary is distributed here.

Pbody's original project code is designated AGPL-3.0-only by the maintainer;
third-party licenses remain unchanged.
