# Legal, privacy & terms

Effective December 29, 2026. Applies to the experimental Pbody hosted wallet operated by Peabody Collective. These service terms do not restrict your rights under the open-source licenses.

## Experimental self-custody and risk

Pbody is an independent, experimental PCoin (PCN) wallet; it is not affiliated with or endorsed by the official PCoin project. It is not a bank, exchange, custodial wallet or investment advisory service. It does not provide financial, tax or legal advice. PCN held using this wallet is not insured by FDIC or NCUA. Use dedicated low-value funds only.

Pbody is designed to generate, recover and sign with wallet keys in your browser. The operator does not intentionally receive your recovery phrase or private keys, hold your funds, or have an independent signing key. The service supplies executable browser code and relays user-signed transactions to a connected node. A compromised website, device, browser or extension, software defect, network failure, or lost credentials could cause permanent loss. There has been no independent security audit.

You are responsible for protecting your recovery words and encrypted backups, checking the intended recipient, amount, fee and network, and using the service lawfully. Confirmed blockchain transactions generally cannot be reversed by Pbody. The operator cannot reset recovery words, recover lost private keys or reverse transfers for you. Do not use funds you cannot afford to lose.

## No warranty and limitation of liability

THE SOFTWARE AND HOSTED SERVICE ARE PROVIDED AS IS AND AS AVAILABLE. TO THE FULLEST EXTENT PERMITTED BY APPLICABLE LAW, PEABODY COLLECTIVE, ITS MAINTAINERS AND CONTRIBUTORS DISCLAIM ALL EXPRESS AND IMPLIED WARRANTIES, INCLUDING MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NON-INFRINGEMENT. THERE IS NO GUARANTEE OF SECURITY, ACCURACY, AVAILABILITY, TRANSACTION CONFIRMATION, SUPPORT OR RECOVERY OF ASSETS.

To the fullest extent permitted by applicable law, Peabody Collective, its maintainers and contributors disclaim liability for losses or damages arising out of use of, reliance on, or inability to use Pbody, including loss of digital assets, data, profits, indirect, incidental, special or consequential damages, even if advised that such losses might occur. Use is voluntary and at your own risk. Access may be suspended or discontinued, including for maintenance or safety.

Nothing in these terms excludes or limits liability where doing so is prohibited by law, waives non-waivable statutory or consumer rights, or alters the permissions, warranty disclaimer or liability provisions of the applicable open-source license. These notices do not establish a regulatory exemption.

## Privacy and retention

Pbody is not anonymous. The API receives your account extended public key (xpub) for scans and derives public addresses; it processes signed transaction data and can associate wallet activity. The payment journal stores account identifiers derived from xpubs, transaction IDs, input outpoints, timestamps, status and allocated change indices to reconcile payments and prevent unsafe reuse. Journal data and encrypted operational backups are retained for continuity and recovery; no fixed deletion date is promised. Public blockchain history is outside our control and cannot be deleted by Pbody.

Session identifiers, anti-forgery tokens, IP addresses and request metadata are used for operation and abuse prevention. Routine reverse-proxy access logging is disabled in the reviewed deployment; system, network and hosting-provider records may still exist. The reviewed wallet uses no external analytics or advertising scripts. Browser storage holds encrypted vault data, local contact records and local message state; contacts are not encrypted or synchronized. Protect your device and backups. Never send a recovery phrase, key, password or backup to support.

Message bodies are encrypted and individually signed in the browser. The relay stores ciphertext, pseudonymous messaging identity public keys, signatures and mailbox metadata; the sender identity can link a sender’s messages across mailboxes. The relay does not require the account xpub to send messages. Relay messages have a seven-day retention target and scheduled purge, with sender, admission and storage limits (30 messages/hour and 100 retained per sender across all contacts; sending pauses until older messages expire); recipient copies may persist. Older unsigned frames are not shown by updated clients. The relay does not provide anonymity, guaranteed delivery or forward secrecy. The hosting provider and PCoin network may observe operational or public blockchain data within their roles. If you contact support, your contact details and report are processed to respond and investigate.

For privacy questions, relevant access or deletion requests, or security concerns, contact support@peabodycollective.com. Requests are handled subject to applicable law, safety, data availability, and the limitations of public blockchain data. Do not include sensitive wallet material.

## Open source and contact

Original Pbody project code is licensed under AGPL-3.0-only to the extent the project has rights to license it; third-party components retain their own licenses. You may copy and redistribute or modify the software under the applicable license terms. The wallet provides the matching source archive and full license notices. The hosted service is distinct from the software license.

Maintainer: Peabody Collective. Contact: support@peabodycollective.com.
