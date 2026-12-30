# Pbody — Peabody Collective

**Experimental PCoin wallet · public source review, controlled wallet testing.**

Pbody is an independent browser-based self-custodial PCoin (PCN) wallet
with local transaction signing, address-control verification, contacts,
signed payment requests and experimental encrypted messaging. It is not
affiliated with or endorsed by the official PCoin project.

## Status and safety

This is the H3 hardening candidate with a compact beta UI, legal/privacy notice, and fresh local password verification before displaying existing recovery words.
The hosted wallet is separately access-controlled; source publication is
not an unrestricted mainnet launch or an independent security audit.

- Recovery words, keys and signing are handled in the browser by design.
  The hosting service supplies executable wallet code. A compromised host,
  device or browser could compromise funds.
- The server receives account extended public keys for scans, signed
  transaction data and public blockchain metadata. It can associate derived
  addresses and activity. Network/session metadata is also observable.
  Pbody is not anonymous.
- Classical native SegWit PCoin addresses (pc1q) only. PQ payments and
  deposits, legacy formats, additional coins and swaps are not supported.
- Confirmed eligible outputs including mature mining rewards are spendable;
  pending funds, reservations and change are displayed separately. Work
  and recovery ranges are bounded; see HARDENING-STATUS.md.
- Real mainnet transfers are irreversible. Use dedicated low-value wallets,
  keep offline recovery backups and never share secrets.
- Encrypted messaging has relay metadata and does not provide forward secrecy.
- No formal security audit is claimed. Community source review is welcome.

## Review without real funds

Use a disposable development environment with Python 3, Node.js and Python
cryptography. No production node, secrets or funds are needed.

    sha256sum -c SHA256SUMS
    bash review-check.sh

This checks deterministic HTML generation and mocked wallet/API scenarios;
it does not move funds or certify security. H3 has also passed a separate
isolated PCoin Regtest integration covering maturity, confirmation, restart,
reorg and competing spend. See HARDENING-STATUS.md, PUBLIC-BOUNDARY.md,
THREAT-MODEL.md and VENDOR-REPRODUCTION.md for scope and limitations.
Historical documents describe their dated snapshots; BETA-REVIEW.md
summarizes the current scope and residual risks.

The generated browser page is Pbody-Wallet-1.0.html (internal filename
retained). source-0.26.html is a historical, modifiable build input with
public disposable fixtures; never serve it or fund fixture addresses.

## Feedback

General contact: support@peabodycollective.com. Normal functionality issues
can be reported through GitHub Issues. Report security issues privately
according to SECURITY.md, using disposable fixtures and describing the
affected revision. Never submit real wallet secrets, private data or
credentials. Do not probe the live service.

## Legal and privacy

See [LEGAL.md](LEGAL.md) for the hosted service terms, risks, warranty and
liability limitations, data handling, retention and contact information. These
terms do not remove rights under the applicable open-source licenses or law.

## License and source

Original project code is offered under GNU Affero General Public License
version 3 only (AGPL-3.0-only) as applicable; third-party components retain
their licenses. See LICENSE, NOTICE.md, THIRD-PARTY-NOTICES.md and LICENSES/.
The actual modifiable build inputs, generated wallet, build scripts, pinned
dependency inventory and reproduction documentation are included. Original
historical unbundled vault entry and npm lockfile were not recovered.
See LICENSING-AND-SOURCE.md; no legal compliance certification is claimed.
