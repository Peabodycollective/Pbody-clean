"""Presentation-only community beta cleanup. Keep executable script unchanged."""
from pathlib import Path
p = Path("Pbody-Wallet-1.0.html")
original = p.read_text()
head, script_and_tail = original.split("<script>", 1)

def replace(old, new):
    global head
    if head.count(old) != 1:
        raise RuntimeError("Unexpected beta UI input: " + old[:100])
    head = head.replace(old, new, 1)

replace("Pbody Wallet 1.1 Preview · Mainnet Review", "Pbody Wallet · Experimental beta")
replace("Pbody Vault<small>1.1 Preview · Mainnet Review Regwallet</small>", "Pbody<small>Wallet · Experimental beta</small>")
replace('<main><h1>Your PCN wallet</h1><p>Self-custody PCN wallet and private messaging connected to Peabody.</p>\n<div class="notice warning"><strong>REAL MAINNET — private, unaudited wallet.</strong> Use your dedicated Pbody testing wallet. Keep encrypted backups. Community review build; use dedicated test funds.</div>\n<div class="panel"><small>Recovery compatibility self-test</small><strong id="test">Checking…</strong></div>', '''<main>
<div class="notice warning beta-warning"><strong>Experimental · Real PCN</strong> Unaudited. Use a dedicated wallet with low-value funds and keep an offline backup.</div>''')
replace('<div id="unlocked" hidden><div class="row"><span class="chip">Mainnet Review</span><button id="lock">Lock wallet</button></div><nav', '<div id="unlocked" hidden><div class="wallet-toolbar"><h1>Wallet</h1><button id="lock">Lock wallet</button></div><nav')
replace('<section><div class="row"><h2 style="margin-right:auto">Available PCN</h2><button id="refresh" class="primary">Refresh balance</button></div><small id="nodeState">Not checked</small><div id="balance" style="font-size:36px;font-weight:700;letter-spacing:-1px;margin:10px 0">— PCN</div><p>Available funds are confirmed eligible outputs, including mature mining rewards. No pending outputs are eligible for signing. Scans share only the account public key (xpub) with the Peabody node.</p><div class="addr">', '<section class="balance-card"><div class="row balance-heading"><h2>Available PCN</h2><button id="refresh" class="primary">Refresh</button></div><div id="balance" class="balance-amount">— PCN</div><small id="nodeState">Not checked</small><p>Confirmed, spendable funds only. Pending funds are not available.</p><div class="addr">')
replace('<p>Includes pending receipts, change, reserved and mining outputs. Not all funds are spendable.</p>', '<p>Includes pending receipts, change, reservations and mining rewards.</p>')
replace('</div><div class="receive-grid"><div><small>Receive address</small>', '</div></section><section class="receive-card"><h2>Receive PCN</h2><div class="receive-grid"><div><small>Your receiving address</small>')
replace('Scan the QR with another compatible Regwallet.', 'Share this address or QR code to receive PCN.')
replace('Public Regaddresses saved in this browser for this wallet. Not encrypted or shared between devices.', 'Contacts are saved locally in this browser. They are not encrypted or synced across devices.')
replace('Derived Regaddresses', 'Derived addresses')
replace('Restore only a phrase from a dedicated Pbody Mainnet wallet.', 'Use the recovery phrase of your dedicated Pbody wallet.')
replace('Choose your Pbody Mainnet backup file', 'Choose your encrypted Pbody backup')
replace('Keep this private service private.', 'Use only with trusted contacts during beta.')
replace('<details class="panel"><summary>Technical details and limitations</summary><p>', '<details class="panel technical"><summary>Security, privacy & technical details</summary><div class="diagnostic"><small>Recovery compatibility self-test</small><strong id="test">Checking…</strong></div><p>Hosting supplies executable wallet code; a compromised host, browser or device could put funds at risk. Your account public key (xpub), transaction metadata and network metadata are visible to the service. Pbody is not anonymous. Payment records are retained for reconciliation. Relay ciphertext is retained for up to seven days; recipient copies may persist. No analytics scripts. </p><p>')
replace('<div class="foot">Peabody Collective · Independent Mainnet development preview</div>', '<footer class="foot"><span>Peabody Collective · Independent experimental wallet</span><a href="/source.zip" download>Source code</a></footer>')
# Append overrides so existing hidden styles and all original controls remain intact.
replace('</style></head><body>', '''
/* Community beta: compact, readable wallet dashboard at phone and desktop widths. */
:root{--bg:#10161b;--panel:#182128;--line:#34434b;--muted:#a9bac0}
header{padding:13px max(16px,calc((100vw - 900px)/2));gap:10px}
.brand{font-size:22px;line-height:1.15;gap:10px;min-width:0}
.brand small{font-size:11px;line-height:1.4;margin-top:3px;color:var(--muted)}
.mark{width:34px;height:34px;flex:none}
header .chip{font-size:11px;white-space:normal;text-align:center;max-width:45%;line-height:1.3}
main{padding:16px 16px 38px}
h1{font-size:24px;line-height:1.25;margin:0}
h2{font-size:17px;line-height:1.3}
p{margin:7px 0 12px}
section,.panel{padding:18px;margin:12px 0;border-radius:14px}
.notice{margin:10px 0;padding:10px 12px;font-size:14px;line-height:1.45}
.beta-warning{margin-top:0;font-size:13px;padding:10px 12px}
.beta-warning strong{display:inline-block;margin-right:4px}
#notice:empty{display:none}
.wallet-toolbar{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:15px 0 10px}
.wallet-toolbar button{font-size:13px;min-height:44px;padding:9px 13px}
.wallet-nav{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px;margin:0 0 12px}
.wallet-nav button{min-width:0;min-height:44px;padding:9px 4px;font-size:13px;border-radius:9px}
.balance-card{background:linear-gradient(155deg,#1c2b2b,#182128 65%);border-color:#3a514f}
.balance-heading{justify-content:space-between;gap:8px}
.balance-heading h2{margin:0;color:var(--muted);font-size:15px;font-weight:600}
.balance-heading button{padding:9px 13px;min-height:44px}
.balance-amount{font-size:clamp(28px,5vw,42px);line-height:1.2;font-weight:750;letter-spacing:-1.2px;margin:5px 0 8px;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
.balance-card .addr{padding-bottom:0;margin-top:13px}
.receive-card h2{margin-bottom:12px}
.receive-grid code{margin:6px 0;word-break:break-all}
#qrCanvas{max-width:160px;height:auto}
.technical{font-size:13px;overflow-wrap:anywhere}
.technical summary{font-weight:600;color:var(--text)}
.diagnostic{border:1px solid var(--line);border-radius:9px;padding:10px;margin-top:12px}
.diagnostic strong{font-size:13px;display:block;margin-top:4px}
.foot{display:flex;gap:10px;justify-content:space-between;flex-wrap:wrap;padding:5px 0}
a{color:var(--accent);text-underline-offset:3px}
button,input,textarea,select{min-height:44px}
@media(max-width:650px){
 main{padding:12px 12px 32px}
 section,.panel{padding:15px}
 .wallet-nav{grid-template-columns:repeat(4,minmax(0,1fr))}
 .wallet-nav #tab-vault{grid-column:span 2}
 .receive-grid{grid-template-columns:minmax(0,1fr) auto;gap:10px}
 #qrCanvas{max-width:108px}
 .receive-grid p{font-size:13px}
 .brand{font-size:20px}
}
@media(max-width:340px){.wallet-nav button{font-size:12px}.receive-grid{grid-template-columns:1fr}#qrCanvas{max-width:140px}.brand small{font-size:10px}}
</style></head><body>''')
p.write_text(head + "<script>" + script_and_tail)
assert p.read_text().split("<script>", 1)[1] == script_and_tail
