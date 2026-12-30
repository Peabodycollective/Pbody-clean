"""Local recovery-phrase reauthentication and per-unlock risk acknowledgment."""
from pathlib import Path
import base64, hashlib, re
p=Path("Pbody-Wallet-1.0.html")
head, rest=p.read_text().split("<script>",1)
s, tail=rest.split("</script>",1)
def rep(text,old,new):
    if text.count(old)!=1:
        raise RuntimeError("Unexpected recovery guard input: "+old[:100])
    return text.replace(old,new,1)
head=rep(head,'<div id="notice" class="notice" role="status" aria-live="polite"></div>','''<div id="notice" class="notice" role="status" aria-live="polite"></div>
<div id="riskAckPanel" class="risk-ack">
<label><input id="riskAck" type="checkbox" autocomplete="off"> <span>I acknowledge the <a href="#legal">legal, privacy &amp; terms</a>, including experimental real-fund risks and no warranty.</span></label>
</div>''')
head=rep(head,'<button id="reveal">Show / hide recovery phrase</button></div><div id="revealed" class="phrase" hidden></div>','''<button id="reveal">Show recovery phrase</button></div>
<div id="revealAuth" hidden><p>Re-enter your vault password to view the recovery phrase. Make sure no one can see your screen.</p>
<label>Vault password<input id="revealPass" type="password" autocomplete="off" maxlength="256"></label>
<div class="row"><button id="revealConfirm" class="primary">Verify &amp; reveal</button><button id="revealCancel">Cancel</button></div></div>
<div id="revealed" class="phrase" hidden></div><small id="revealStatus" role="status" aria-live="polite"></small>''')
head=rep(head,'</style></head><body>','''
.risk-ack{border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin:10px 0;background:var(--panel)}
.risk-ack label{display:flex;align-items:flex-start;gap:10px;margin:0;font-size:14px;color:var(--text)}
.risk-ack input{width:20px;height:20px;min-height:20px;margin:2px 0 0;flex:none;accent-color:var(--accent)}
#revealAuth{margin-top:14px}#revealStatus:empty{display:none}
</style></head><body>''')
s=rep(s,'      var lastActivity = Date.now();','''      var lastActivity = Date.now();
      let revealEpoch=0, revealTimer=null;
      function requireRiskAck() {
        if ($("riskAck").checked !== true) throw Error("Acknowledge the legal, privacy and experimental risks before opening a wallet.");
      }
      function hideRecovery() {
        revealEpoch++;
        if(revealTimer!==null){clearTimeout(revealTimer);revealTimer=null;}
        $("revealPass").value="";
        $("revealed").textContent="";
        $("revealed").hidden=true;
        $("revealAuth").hidden=true;
        $("reveal").textContent="Show recovery phrase";
        $("revealStatus").textContent="";
      }''')
s=rep(s,'        $("revealed").textContent = "";\n        $("revealed").hidden = true;','        hideRecovery();')
s=rep(s,'        for (const x of ["home", "setup", "locked", "unlocked"]) $(x).hidden = x !== view;','''        for (const x of ["home", "setup", "locked", "unlocked"]) $(x).hidden = x !== view;
        $("riskAckPanel").hidden = view === "unlocked";''')
s=rep(s,'        current = null;\n        pending = null;\n        clearFields();','''        current = null;
        pending = null;
        $("riskAck").checked=false;
        clearFields();''')
s=rep(s,'      function enter(m) {\n','      function enter(m) {\n        requireRiskAck();\n')
s=rep(s,'      function start(m) {\n','      function start(m) {\n        requireRiskAck();\n')
s=rep(s,'      $("generate").onclick = exclusive(() => start(generateMnemonic(wordlist, Number($("length").value))));','      $("generate").onclick = exclusive(() => {requireRiskAck();start(generateMnemonic(wordlist, Number($("length").value)));});')
s=rep(s,'      $("save").onclick = exclusive(async () => {\n        if (!pending)','      $("save").onclick = exclusive(async () => {\n        requireRiskAck();\n        if (!pending)')
s=rep(s,'        $("unlockPass").value = "";\n        enter(await openVault(backup, p));','        $("unlockPass").value = "";\n        requireRiskAck();\n        enter(await openVault(backup, p));')
s=rep(s,'''      $("reveal").onclick = () => {
        if (!current) return;
        const x = $("revealed");
        x.hidden = !x.hidden;
        x.textContent = x.hidden ? "" : current;
      };''','''      $("reveal").onclick = () => {
        if (!ready || busy || !current || !backup || $("view-vault").hidden) return;
        if (!$("revealed").hidden || !$("revealAuth").hidden) {hideRecovery();return;}
        hideRecovery();
        $("revealAuth").hidden=false;
        $("reveal").textContent="Hide recovery phrase";
        $("revealPass").focus();
      };
      $("revealCancel").onclick=hideRecovery;
      $("revealConfirm").onclick=exclusive(async()=>{
        if(!current||!backup||$("view-vault").hidden||$("revealAuth").hidden||document.hidden) {hideRecovery();return;}
        const epoch=revealEpoch, expected=current, encrypted=backup;
        let password=$("revealPass").value;
        $("revealPass").value="";
        if(!password||password.length>256){$("revealStatus").textContent="Enter your vault password.";throw Error("Enter your vault password.");}
        $("revealStatus").textContent="Verifying password locally…";
        let recovered;
        try{recovered=await openVault(encrypted,password);}
        catch(e){if(epoch===revealEpoch&&current===expected)$("revealStatus").textContent="Wrong password or damaged backup.";throw e;}
        finally{password="";}
        if(epoch!==revealEpoch||current!==expected||backup!==encrypted||$("view-vault").hidden||document.hidden){recovered=null;return;}
        if(recovered!==expected){recovered=null;hideRecovery();throw Error("Encrypted backup does not match the open wallet.");}
        $("revealAuth").hidden=true;
        $("revealed").textContent=recovered;
        recovered=null;
        $("revealed").hidden=false;
        $("revealStatus").textContent="Visible for 30 seconds. Hide when finished.";
        lastActivity=Date.now();
        revealTimer=setTimeout(hideRecovery,30000);
      });
      document.addEventListener("visibilitychange",()=>{if(document.hidden)hideRecovery();});
      globalThis.addEventListener?.("pagehide",hideRecovery);
      globalThis.addEventListener?.("blur",hideRecovery);''')
s=rep(s,'function nav(name){if(name==="chat")','function nav(name){if(name!=="vault")hideRecovery();if(name==="chat")')
head=re.sub(r'sha256-[A-Za-z0-9+/=]+','sha256-'+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode(),head,count=1)
p.write_text(head+"<script>"+s+"</script>"+tail)
