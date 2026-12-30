# Pbody — Peabody Collective

**Experimental PCoin wallet · public experimental beta, limited low-value testing.**

Pbody is an independent browser-based self-custodial PCoin (PCN) wallet
with local transaction signing, address-control verification, contacts,
signed payment requests and experimental encrypted messaging. It is not
affiliated with or endorsed by the official PCoin project.

## Status and safety

The hosted wallet at https://wallet.peabodycollective.com is available without a site login for limited experimental testing. This community-review update adds individually signed encrypted messaging and tighter admission limits to H3. The matching deployed source archive identifies the live revision. Public access is not a production readiness claim or a full independent audit.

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
- Each v2 message is signed by the sender identity key and encrypted locally. The relay sees a pseudonymous sender key, ciphertext and mailbox metadata; no forward secrecy. Both clients must update; legacy unsigned frames are not displayed. Sending is limited to 30 messages per hour and 100 retained per sender across contacts, with up to seven days of retention; sending pauses at capacity.
- Contacts and message-read state are stored unencrypted in browser storage. Do not use sensitive labels on shared devices.
- Change-producing previews retire indices even when abandoned; Pbody scans 0–999, while another wallet may require an extended recovery scan. Avoid unnecessary previews and never blindly reset the allocator.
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
