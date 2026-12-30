from pathlib import Path
import re,hashlib,base64
src=Path('source-0.26.html')
h=src.read_text()
head,rest=h.split('<script>',1);s,tail=rest.split('</script>',1)
# UI: keep tested core wallet, identity and messaging, discard all lab controls.
a=head.index('<details class="panel" id="mainnetPanel"');b=head.index('<div id="home"',a);head=head[:a]+head[b:]
a=head.index('<div id="view-pq"');b=head.index('<div id="view-vault"',a);head=head[:a]+head[b:]
head=head.replace('<button id="tab-pq">PQ wallet</button>','')
a=head.index('<section><h2>Post-quantum reference lab');b=head.index('<section><h2>Verify encrypted backup',a) if '<section><h2>Verify encrypted backup' in head[a:] else head.rfind('<section>',a,head.index('id="verifyBackupFile"',a))
head=head[:a]+head[b:]
a=head.index('<div class="notice"><h3>PQ payments');b=head.index('<label>Message<textarea',a)
head=head[:a]+'<button id="chatPay">Pay verified contact</button>'+head[b:]
head=re.sub(r'<button id="fund">[^<]*</button>','',head)
head=re.sub(r'<p>Test faucet only\..*?</p>','',head)
head=head.replace('<button id="mine">Mine one test block & verify</button>','<button id="mine">Check pending transactions</button>').replace('<label>Transaction ID<input id="lastTx" spellcheck="false" maxlength="64" placeholder="A submitted transaction ID"></label>','<label>Last transaction ID<input id="lastTx" readonly spellcheck="false" maxlength="64"></label>')
head=head.replace('<p>Regtest blocks are generated on demand. A transaction is only marked confirmed after the node verifies it in the active block.</p>','<p>Natural Mainnet confirmation. Pending inputs stay reserved until reconciled. Other confirmed outputs remain available.</p><div id="pendingList"></div>')
# Remove obsolete technical paragraph, retain third-party license details.
a=head.index('<details class="panel"><summary>Technical details');b=head.index('<details><summary>Third-party MIT licenses',a)
head=head[:a]+'''<details class="panel"><summary>Technical details and limitations</summary><p>Mainnet classical BIP84 account m/84'/9444'/0'. Receive/change 0–999; fixed change index 0. Confirmed non-coinbase UTXOs only, up to 100 matches and 20 inputs per transaction. Full balance scans share the account public xpub with your local node. No arbitrary funding cap or one-time authorization. Fee policy limits remain. PQ payment disabled until separately validated; no PQ deposits. Mainnet contacts and signed encrypted messages use separate mainnet identity paths and namespaces. Private loopback/SSH deployment; not independently audited. Protect your backup and browser. JavaScript cannot guarantee memory erasure. Relay retention seven days and 100 per direction, no forward secrecy.</p>'''+head[b:]
head=head.replace('Pbody Vault 0.26','Pbody Wallet 1.0').replace('0.26 · Private release candidate','1.0 · Private Mainnet')
head=head.replace('TEST ONLY — never enter an existing wallet\'s recovery words or deposit real PCN.','REAL MAINNET — private, unaudited wallet.').replace('Use only disposable Regtest keys. This browser trusts the local server\'s code; never expose it publicly.','Use your dedicated Pbody testing wallet. Keep encrypted backups and do not expose this service publicly.')
head=head.replace('Private Regtest wallet and public mainnet monitor connected to Peabody.','Self-custody PCN wallet and private messaging connected to Peabody.')
head=head.replace('Regtest only. Addresses are derived locally. No real PCN or mainnet signing.','Mainnet classical wallet. Addresses and signatures are derived locally.').replace('Regtest only. Mainnet spending stays disabled. General PQ payments are restricted to the bounded disposable Regtest tab.','Mainnet classical payments enabled. PQ deposits and spending remain disabled.')
head=head.replace('Amount (test PCN)','Amount PCN (blank = send available balance up to 20 inputs)').replace('Only test wallets.','Use independently verified Pbody Mainnet contacts.').replace('Test-only Pbody format','Pbody-specific format')
head=head.replace('Test recovery words','Recovery words').replace('test-wallet backup','wallet backup').replace('Derived Regaddresses','Derived addresses').replace('local test service','private service').replace('test wallet','wallet').replace('test PCN','PCN').replace('test phrase','recovery phrase').replace('test address','address').replace('test words','recovery words').replace('disposable phrase previously generated for testing','phrase from a dedicated Pbody Mainnet wallet').replace('disposable recovery words','recovery words').replace('Regtest','Mainnet').replace('pcrt1q','pc1q').replace('tpub','xpub').replace('Local Mainnet','Private Mainnet')
# JS: discard lab implementation and replace only the reused wallet logic.
a=s.index('      // SLH-LAB BEGIN');b=s.index('      $("checkProtocol").onclick',a);s=s[:a]+s[b:]
a=s.index('        $("pqFixtureStatus")') if '        $("pqFixtureStatus")' in s else -1
# wipe the lab references from one long clearFields line.
s=re.sub(r'(\$\("protocolStatus"\).textContent="Not checked in this session\.";)\$\("pqFixtureStatus"\).*?\n',r'\1\n',s,count=1)
s=s.replace('      var pqWalletMap=null,pqWalletVerified=false,pqSpendReviewed=null;\n','').replace('pqPaymentClear();','')
s=s.replace('pbody.vault.regtest.v1','pbody.vault.mainnet.live.beta.v1').replace('pbody-regtest-vault-v1','pbody-mainnet-live-beta-v1') # preserve prior beta backups
s=s.replace('function derive(m, main = false)','function derive(m, main = true)')
s=s.replace('HDKey.fromMasterSeed(seed,TEST)','HDKey.fromMasterSeed(seed)').replace('for(const i of [84,1,0])','for(const i of [84,9444,0])').replace('[10016,1,0]','[10016,9444,0]').replace('[10016,1,1]','[10016,9444,1]')
s=s.replace('m/84\'/1\'/0\'/','m/84\'/9444\'/0\'/')
s=s.replace('const REGNET={bech32:"pcrt",pubKeyHash:111,scriptHash:196,wif:239};','const REGNET={bech32:"pc",pubKeyHash:55,scriptHash:56,wif:183};')
s=s.replace('const result = derive(m);','if(checked(m)===vector)throw Error("Published fixture cannot be used for live funds.");\n        const result = derive(m);',1)
s=s.replace('pending = checked(m);','if(checked(m)===vector)throw Error("Published fixture cannot be used for live funds.");\n        pending = checked(m);')
s=s.replace('walletPublic={receive:result.receive,change:result.change,tpub:result.xpub}','walletPublic={receive:result.receive,change:result.change,xpub:result.xpub}').replace('walletPublic.tpub','walletPublic.xpub').replace('{tpub:','{xpub:')
s=s.replace('pcrt1q','pc1q').replace('d.prefix!=="pcrt"','d.prefix!=="pc"')
# Keep vector's testnet branch valid but never called in live product.
s=s.replace('8787','8788').replace('pbody.contacts.regtest.v1.','pbody.contacts.mainnet.v1.').replace('pbody.chat.read.v1.','pbody.chat.mainnet.read.v1.').replace('Pbody-Regtest-Identity-v1','Pbody-Mainnet-Identity-v1').replace('pbody-regtest-v1','pbody-mainnet-v1').replace('Pbody-Regtest-Chat-v1','Pbody-Mainnet-Chat-v1').replace('pbody-regtest-chat-v1','pbody-mainnet-chat-v1')
s=s.replace('r.chain!=="regtest"','r.chain!=="main"').replace('r.mainnet_spending!==false','r.mainnet_spending!==true').replace('Pbody mainnet disabled; bounded Regtest PQ payments use separate checks.','Classical payments enabled. PQ deposits and spending disabled.')
s=s.replace(',"pq","vault"',',"vault"')
s=s.replace('["chatCard","chatImport","chatText","chatPQAmount"]','["chatCard","chatImport","chatText"]').replace('$("chatPQIndex").value="0";','')
s=s.replace('pqChatText(', 'idText(').replace('if(!renderPQChatRequest(body,r,c))body.textContent=r.body;','body.textContent=r.body;').replace('if(body.startsWith(PQ_REQUEST_PREFIX))throw Error("Use the signed PQ request button.");','')
s=s.replace('if(requestIndex===null)$("chatText").value="";else $("chatPQAmount").value="";','$("chatText").value="";')
s=s.replace('      $("chatSend").onclick=', '      $("chatPay").onclick=exclusive(()=>{const c=chatContact(false);invalidate();$("recipient").value=c.address;nav("send");note("Verified contact loaded. Review payment before sending.");});\n      $("chatSend").onclick=')
# Remove Regtest faucet call.
a=s.index('      $("fund").onclick');b=s.index('      $("previewTx").onclick',a);s=s[:a]+s[b:]
# Add sweep and exact review arguments, maintain fee guard.
s=s.replace('const send=sats(amount);if(send<546n)','const sweep=amount==="";let send=sweep?0n:sats(amount);if(!sweep&&send<546n)')
s=s.replace('fee=BigInt(rate)*BigInt(11+69*selected.length+62);change=total-send-fee;if(change>=546n)break;if(selected.length>=20)break;', 'fee=BigInt(rate)*BigInt(11+69*selected.length+(sweep?31:62));if(sweep){if(selected.length>=20)break;continue;}change=total-send-fee;if(change>=546n)break;if(selected.length>=20)break;')
s=s.replace('if(!selected.length||change<546n)throw Error', 'if(sweep){send=total-fee;change=0n;}if(!selected.length||(sweep?send<546n:change<546n))throw Error')
s=s.replace('tx.addOutputAddress(plan.changeAddress,plan.change,REGNET);','if(plan.change)tx.addOutputAddress(plan.changeAddress,plan.change,REGNET);')
# Submit only with explicit exact review and durable server record.
a=s.index('      $("signTx").onclick');b=s.index('      let historyBefore',a)
s=s[:a]+Path('payment-ui.js').read_text()+s[b:]
s=s.replace('$("reviewBox").hidden=true;$("signedBox").hidden=true;}','$("reviewBox").hidden=true;$("signedBox").hidden=true;$("pendingList").replaceChildren();}',1)
# Human-facing text only. Remaining regtest literal in derive fallback is unused.
s=s.replace('Minimum test payment','Minimum payment').replace('Test address','Address').replace('Derive a address','Derive an address').replace('Regtest','Mainnet').replace('test wallet','wallet').replace('test PCN','PCN').replace('test phrase','recovery phrase').replace('test address','address').replace('test words','recovery words').replace('disposable test','dedicated')
# Ensure no accidental lab or mainnet-monitor references.
for x in ['pqPay','pqFixture','PQ_REQUEST_PREFIX','renderPQChat','chatPQ','/api/fund','/api/mine','"fund"','"pq"','tpub:','walletPublic.tpub']:
 assert x not in s, x
s=s.replace('scan.unspents.length+" eligible output(s) · indices 0–999"','scan.unspents.length+" eligible output(s) · indices 0–999"+(scan.reserved_count?" · "+scan.reserved_count+" reserved pending output(s)":"")')
head=re.sub(r'sha256-[A-Za-z0-9+/=]+','sha256-'+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode(),head,count=1)
Path('Pbody-Wallet-1.0.html').write_text(head+'<script>'+s+'</script>'+tail)

# Stage 2A accounting-only UI extension
import runpy
runpy.run_path("apply-accounting-ui.py")

# Include verified third-party notices in the standalone generated page too.
from html import escape
page=Path("Pbody-Wallet-1.0.html")
html=page.read_text()
start=html.index('<details><summary>Third-party MIT licenses</summary>')
end=html.index('</details>',start)+len('</details>')
notices="\n\n".join(p.name+"\n"+p.read_text().strip() for p in sorted(Path("LICENSES").glob("*.txt")))
html=html[:start]+'<details><summary>Third-party MIT licenses</summary><pre style="white-space:pre-wrap">'+escape(notices)+'</pre></details>'+html[end:]
page.write_text(html)

# Standalone review wallet includes the project license (script unchanged).
html=page.read_text()
marker='<details><summary>Third-party MIT licenses</summary>'
project_license='<details><summary>Pbody project license — AGPLv3</summary><p>Original Pbody project code: AGPL-3.0-only. Maintained by Peabody Collective. See accompanying source and NOTICE.md. Third-party components retain their own licenses.</p><pre style="white-space:pre-wrap">'+escape(Path("LICENSE").read_text())+'</pre></details>'
assert html.count(marker)==1
page.write_text(html.replace(marker,project_license+marker,1))

# Public HTTPS/session/ownership boundary.
runpy.run_path("apply-public-ui.py")

# Stage 2B bounded selection and mature coinbase policy.
runpy.run_path("apply-stage2b-ui.py")

# Durable, locally verified change allocation.
runpy.run_path("apply-change-ui.py")

# Community beta presentation-only cleanup.
runpy.run_path("apply-beta-ui.py")

# Consolidated hosted-service terms and privacy notice.
runpy.run_path("apply-legal-ui.py")

# Require password again for sensitive phrase reveal; acknowledge risk locally each unlock.
runpy.run_path("apply-recovery-guard.py")

# First community review: authenticated relay and clear limitations.
runpy.run_path("apply-community-review.py")
