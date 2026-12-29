# Stage 2A preview supplement
See STAGE2A-README.md for changes, mock regression results, and unresolved gates. The original 1.0 review follows.

# Pbody 1.0 private Mainnet release — review boundary
User hardware passing 0.26 provides verified genesis, sync reporting,
10 peers and public chain snapshot at height 22387. Mainnet PQ
scheduled per that report. Running and on-disk binary hashes matched
but independent attestation is absent.

The user requested normal live wallet functionality without the
one-shot pilot cap. The release replaces the isolated beta server at
8788, retains its distinct Mainnet backup format, and ports the
previously validated classical wallet, scanning, recovery and contact
protocol to Mainnet with distinct domains. Existing 8787 Regtest
service remains independent. The full Mainnet wallet has exact
transaction intent/address/ownership checking, mempool preflight, and
durable SQLite record before broadcast. Multiple payments can occur
from distinct confirmed inputs, with no fixed payment amount ceiling.
Mainnet PQ remains disabled; no faucet/mining/wallet RPC.

Developer tests actual locally signed 2-input/2-output payment of
60 PCN against simulated 100 PCN inputs, and a second 1-input/1-output
sweep. Python cryptography independently verified all 3 BIP143
signatures and rejected changes. Tests cover mainnet genesis,
authorization of owned scripts, fee/recipient/amount mismatch,
Core rejection, lost response, reserved input protection, subsequent
payment and active chain confirmation, origin and token guard,
encrypted message relay, signed address challenge and payment request.
No actual Mainnet payment was performed in development.

Remaining: live acceptance with dedicated funds, independent review
of crypto/libs, complete transaction and reorg behavior, confirmation
recovery and SQLite migration, message protocol security, supply-chain
attestation, production hosting architecture, and separately verified
PQ activation/implementation. Do not interpret "1.0" as independent
audit or public-ready custody guarantee. Fee, UTXO and input limits
are operational safeguards rather than funding restrictions.
