"""Apply Stage 2A display-only changes to the reproducibly built 1.0 HTML."""
from pathlib import Path
import re,hashlib,base64
p=Path("Pbody-Wallet-1.0.html")
h=p.read_text()
head,rest=h.split("<script>",1);s,tail=rest.split("</script>",1)
old="Confirmed non-coinbase outputs across receive and change indices 0–999. Scans share the account public key (xpub) with your private Peabody node; no private keys. Pending receipts are not included."
assert old in head
head=head.replace(old,"Available funds are confirmed non-coinbase outputs only. No pending outputs are eligible for signing. Scans share only the account public key (xpub) with your private Peabody node.")
target='<div class="receive-grid">'
assert target in head
head=head.replace(target,'''<div class="addr"><strong>Observed wallet balance</strong><div id="observedTotal">— PCN</div><small id="pendingSummary">Pending accounting not checked.</small><p>Includes pending receipts, change, reserved and mining outputs. Not all funds are spendable.</p><small id="accountStatus">No snapshot yet.</small></div>'''+target,1)
head=head.replace("Pending transactions are not included.","Pending transactions observed by your node appear below; confirmed history is scanned separately.")
target='<small id="historyStatus"></small>'
assert target in head
head=head.replace(target,'''<div class="addr"><strong>Pending activity</strong><div id="activityPending">No snapshot yet.</div></div>'''+target,1)
head=head.replace("Pbody Wallet 1.0","Pbody Wallet 1.1 Preview").replace("1.0 · Private Mainnet","1.1 Preview · Private Mainnet")
# Keep all signing functions, policy, journal, and backup format exactly intact.
a='      async function refreshAfter(){try{await refresh();}catch(e){$("nodeState").textContent="Refresh failed; balance unknown";}}'
assert a in s
s=s.replace(a,'''      let pendingTick=0, pendingHeight=null, pendingIds=[];
      function resetAccounting(){
        pendingHeight=null;pendingIds=[];
        $("observedTotal").textContent="— PCN";
        $("pendingSummary").textContent="Pending accounting not checked.";
        $("accountStatus").textContent="No snapshot yet.";
        $("activityPending").replaceChildren();
        $("activityPending").textContent="No snapshot yet.";
      }
      async function refreshAccounting(){
        if(!current||!walletPublic)return false;
        const account=walletPublic.xpub;
        try{
          const r=await api("pending-view",{xpub:account});
          if(!current||!walletPublic||walletPublic.xpub!==account)return false;
          const fields=["available_sat","reserved_sat","mining_sat","receipt_sat","change_sat","total_sat"];
          if(!Number.isSafeInteger(r.height)||r.height<1||!/^([a-f0-9]{64})$/.test(r.bestblock)||!Array.isArray(r.rows)||r.rows.length>128||fields.some(k=>!Number.isSafeInteger(r[k])||r[k]<0||BigInt(r[k])>MAX)||fields.slice(0,5).reduce((a,k)=>a+BigInt(r[k]),0n)!==BigInt(r.total_sat))throw Error("Invalid accounting snapshot.");
          const ids=new Set();
          for(const row of r.rows){
            if(!/^[a-f0-9]{64}$/.test(row.txid)||ids.has(row.txid)||![row.received_sat,row.spent_sat,row.net_sat].every(Number.isSafeInteger)||row.received_sat<0||row.spent_sat<0||BigInt(row.received_sat)>MAX||BigInt(row.spent_sat)>MAX||row.net_sat!==row.received_sat-row.spent_sat||(row.fee_sat!==null&&(!Number.isSafeInteger(row.fee_sat)||row.fee_sat<0)))throw Error("Invalid pending activity.");
            ids.add(row.txid);
          }
          const disappeared=pendingHeight!==null&&r.height!==pendingHeight&&pendingIds.some(t=>!ids.has(t));
          pendingHeight=r.height;pendingIds=[...ids];
          const fmt=n=>pcn(BigInt(n))+" PCN";
          $("balance").textContent=fmt(r.available_sat);
          $("nodeState").textContent="Read-only accounting · Mainnet block "+r.height;
          $("observedTotal").textContent=fmt(r.total_sat);
          $("pendingSummary").textContent="Available "+fmt(r.available_sat)+" · Pending receipts "+fmt(r.receipt_sat)+" · Pending change "+fmt(r.change_sat)+" · Reserved "+fmt(r.reserved_sat)+" · Mining outputs (not spendable in this build) "+fmt(r.mining_sat);
          $("accountStatus").textContent="Node snapshot · block "+r.height+" · "+new Date().toLocaleTimeString();
          const list=$("activityPending");list.replaceChildren();list.textContent="";
          if(!r.rows.length)list.textContent="No matching transactions in this node's mempool.";
          for(const row of r.rows){
            const item=document.createElement("div");item.className="addr";
            const title=document.createElement("strong");
            const n=BigInt(row.net_sat);title.textContent=(n<0n?"Sent ":n>0n?"Received ":"Self transfer ")+(n<0n?"−":n>0n?"+":"")+pcn(n<0n?-n:n)+" PCN · Pending (0 confirmations)";
            const detail=document.createElement("small");detail.textContent="Wallet inputs "+fmt(row.spent_sat)+" · Wallet outputs "+fmt(row.received_sat)+(row.fee_sat===null?"":" · Fee "+fmt(row.fee_sat));
            const tx=document.createElement("code");tx.textContent=row.txid;item.append(title,detail,tx);list.append(item);
          }
          return disappeared;
        }catch(e){
          if(current&&walletPublic&&walletPublic.xpub===account){
            $("nodeState").textContent="Pending snapshot failed; manually refresh available balance.";
            $("observedTotal").textContent="— PCN";$("pendingSummary").textContent="Pending amounts unknown.";
            $("accountStatus").textContent="Snapshot unavailable: "+e.message;
            $("activityPending").replaceChildren();$("activityPending").textContent="Pending status unavailable; refresh.";
          }
          return false;
        }
      }
      async function refreshAfter(){try{await refresh();}catch(e){$("nodeState").textContent="Refresh failed; balance unknown";}await refreshAccounting();}
      setInterval(()=>{
        if(!ready||busy||!current||!walletPublic||draft||signed||document.visibilityState==="hidden"||($("view-overview").hidden&&$("view-activity").hidden))return;
        const now=Date.now();if(now-pendingTick<25000)return;pendingTick=now;
        void exclusive(async()=>{const changed=await refreshAccounting();if(changed&&!$("view-activity").hidden)await loadHistory(false);})();
      },3000);
''')
s=s.replace('function clearTx(){resetExtras();','function clearTx(){resetExtras();resetAccounting();')
# Initial refresh after unlock is via polling (preserves original unlock flow).
s=s.replace('await refresh();note("Balance refreshed from Peabody.");','await refresh();await refreshAccounting();note("Balance refreshed from Peabody.");')
s=s.replace('$("loadHistory").onclick=exclusive(()=>loadHistory(false));','$("loadHistory").onclick=exclusive(async()=>{await refreshAccounting();await loadHistory(false);});')
# Clear stale amounts on submission before network response.
s=s.replace('$("balance").textContent="— PCN";\n          const out=await api("broadcast",r.payload);','$("balance").textContent="— PCN";resetAccounting();\n          const out=await api("broadcast",r.payload);')
# Remove obsolete PQ payment action from the generated classical-only contacts UI.
obsolete='const pay=document.createElement("button");pay.textContent="Pay from PQ";pay.onclick=()=>{if(busy||!current)return;if(!c.identityKey&&!confirm("Unverified contact address. Continue to payment review?"))return;loadPQPayment(c.address);};actions.append(send,pay,remove);'
assert obsolete in s
s=s.replace(obsolete,'actions.append(send,remove);')
assert 'loadPQPayment(' not in s and 'Pay from PQ' not in s
head=re.sub(r'sha256-[A-Za-z0-9+/=]+','sha256-'+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode(),head,count=1)
p.write_text(head+"<script>"+s+"</script>"+tail)
