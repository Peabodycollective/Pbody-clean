# Pbody — Peabody Collective

**Development preview / source review only — not a public mainnet release.**

Pbody is an independent browser-based self-custodial PCoin (PCN) wallet
with client-side transaction signing, address-control verification, contacts,
signed payment requests and experimental encrypted messaging. It is not
affiliated with or endorsed by the official PCoin project.

This draft is based on privately tested Stage 2A (1.1), with the obsolete
unsupported PQ contact-payment control removed and publication documentation
added. The privately deployed version has not been changed. Stage 2B coin
selection work is separate and not part of this snapshot.

## Status and safety

- The browser handles recovery words, key derivation and signing locally.
  The server receives account-level extended public keys for wallet scans;
  these reveal linked addresses and transaction activity. This is not
  anonymity or trustless operation.
- Classical PCoin native SegWit pc1q addresses only. PQ pc1z deposits or
  payments, legacy formats, additional coins and swaps are not supported.
- Confirmed eligible outputs are spendable; pending receipts and change
  are displayed separately. Mining outputs are displayed but excluded
  from spending. Operational limits are listed in RELEASE-GATES.md.
- Mainnet broadcast is irreversible. The code can broadcast actual
  transactions when connected to a real node; the tests use simulated
  node responses only.
- **Do not expose this endpoint publicly, import substantial holdings,
  or assume an audit has occurred.** No public hosted wallet is offered.
- source-0.26.html is historical build input containing Regtest and
  public disposable fixtures. Never serve it or fund fixture addresses.
  The generated browser page is Pbody-Wallet-1.0.html (historical internal
  filename retained).

## Review without real funds

Use an isolated development environment. Python 3 and Node.js are
required; the API fixture additionally requires Python cryptography.
No node, RPC credentials or actual wallet is necessary for these tests.

    sha256sum -c SHA256SUMS
    bash review-check.sh

The script checks that the generated HTML can be reconstructed from
the included build input, tests pending accounting and existing wallet
behavior, and independently verifies simulated signatures. It does not
run a real node or send real funds. The vendor libraries have also been reproduced byte-for-byte with the
pinned dependency trees. See VENDOR-REPRODUCTION.md for the offline
verification commands and scope. The original vault application entry
and historical npm lockfile are not recovered; no independent audit is implied.

See THREAT-MODEL.md, RELEASE-GATES.md, THIRD-PARTY-NOTICES.md,
DEPENDENCY-INVENTORY.json and SECURITY.md before assessing the code.

## Feedback

General contact: [support@peabodycollective.com](mailto:support@peabodycollective.com).

After the repository is published, report normal functionality problems
through repository Issues. Route security issues through GitHub private
vulnerability reporting as specified in SECURITY.md. Use disposable
fixtures and keep real keys, credentials, payments and private
infrastructure identifiers out of reports.

## License

The maintainer selected GNU Affero General Public License version 3
only (AGPL-3.0-only) for original Pbody project code; see [LICENSE](LICENSE)
and [NOTICE.md](NOTICE.md). Third-party libraries retain their respective
licenses. See THIRD-PARTY-NOTICES.md and LICENSES/.

This is a pre-publication review snapshot, not approval to deploy a
public mainnet wallet. See LICENSING-AND-SOURCE.md for corresponding-source
and contribution gates. Future commercial dual licensing may be considered
where the necessary rights are held; no alternative license is offered.

## HTTPS boundary revision

See PUBLIC-BOUNDARY.md for implementation and limits and DEPLOYMENT.md for the
operator deployment sequence. Prior private-preview language and results above
describe the earlier source-review snapshot, not the new session architecture.
The new runtime requires Ubuntu's python3-cryptography. Do not expose the node
RPC or Python upstream. Access gating is an optional deployment policy, not
wallet authorization.
