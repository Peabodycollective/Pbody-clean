"""Allocate a recoverable change path for each reviewed payment, not for each scan."""
from pathlib import Path
import hashlib,base64,re
p=Path("Pbody-Wallet-1.0.html")
head,rest=p.read_text().split("<script>",1)
s,tail=rest.split("</script>",1)
def replace(text,old,new):
    if text.count(old)!=1:raise RuntimeError("Unexpected change-build input: "+old[:100])
    return text.replace(old,new,1)
head=replace(head,"fixed change index 0","change indices 1–999 allocated durably per account; index 0 remains recoverable")
s=replace(s,'return [...scan.unspents,{branch:1,index:0}];','return scan.unspents;')
s=replace(s,'''      const changeKey=keys.find(k=>k.branch===1&&k.index===0);
      if(!changeKey)throw Error("Change key unavailable.");
      return {...choice,rate:Number(rate),dest,changeAddress:changeKey.address,height:data.height};}''','''      return {...choice,rate:Number(rate),dest,changeAddress:null,changeIndex:null,height:data.height};}
      async function allocateChange(plan){
        if(!plan.change)return plan;
        const a=await api("change-allocate",{xpub:walletPublic.xpub,recipient:plan.dest});
        if(!Number.isSafeInteger(a.index)||a.index<1||a.index>RANGE_END||!/^0014[a-f0-9]{40}$/.test(a.script))throw Error("Invalid change allocation.");
        const key=withKeys(current,keys=>({address:keys[0].address,script:hexstr(keys[0].script)}),[{branch:1,index:a.index}]);
        if(key.script!==a.script||key.address===plan.dest)throw Error("Change allocation does not match the locally derived wallet.");
        return {...plan,changeAddress:key.address,changeIndex:a.index};
      }''')
s=replace(s,'draft=withKeys(current,keys=>scanPlan(JSON.stringify(scan),$("recipient").value,$("sendAmount").value.trim(),$("feeRate").value,keys),scanPaths(scan));','draft=await allocateChange(withKeys(current,keys=>scanPlan(JSON.stringify(scan),$("recipient").value,$("sendAmount").value.trim(),$("feeRate").value,keys),scanPaths(scan)));')
s=replace(s,'+draft.changeAddress+"\\nScan height: "','+(draft.changeAddress||"None")+"\\nScan height: "')
s=replace(s,'change_sat:Number(d.change)}','change_sat:Number(d.change),change_index:d.changeIndex}')
# Re-derive and verify the change path immediately before signing.
s=replace(s,'const d=draft,r=withKeys(current,keys=>signPlan(d,keys),d.selected),payload=reviewPayload(d,r);','''const d=draft,paths=d.change?[...d.selected,{branch:1,index:d.changeIndex}]:d.selected;
        const r=withKeys(current,keys=>{if(d.change&&!keys.some(k=>k.branch===1&&k.index===d.changeIndex&&k.address===d.changeAddress))throw Error("Change path mismatch.");return signPlan(d,keys);},paths),payload=reviewPayload(d,r);''')
# Bounded network requests and stale async payment prevention. The lock
# remains usable even while a request is in flight.
s=replace(s,'let draft=null, signed=null, walletPublic=null;','let draft=null, signed=null, walletPublic=null, walletEpoch=0, intentEpoch=0;')
s=replace(s,'function clearTx(){resetExtras();','function clearTx(){walletEpoch++;intentEpoch++;resetExtras();')
s=replace(s,'function invalidate(){draft=null;','function invalidate(){intentEpoch++;draft=null;')
s=replace(s,'          document.querySelectorAll("button,input,textarea,select").forEach((x) => x.disabled = true);','          document.querySelectorAll("button,input,textarea,select").forEach((x) => {if(x!==$("lock")||!current)x.disabled = true;});')
s=replace(s,'let resp;try{resp=await fetch("/api/"+path,{method:"POST",headers,body,credentials:"same-origin",cache:"no-store",redirect:"error",...(path.startsWith("chat-")&&typeof AbortSignal!=="undefined"&&typeof AbortSignal.timeout==="function"?{signal:AbortSignal.timeout(15000)}:{})});}catch{throw Error("Node connection failed. A payment may have been submitted; check before retrying.");}\n        const r=await resp.json();if(!resp.ok||r.error)throw Error(r.error||"Wallet API rejected request.");return r;','''const epoch=walletEpoch,controller=new AbortController();
        const timer=setTimeout(()=>controller.abort(),path.startsWith("chat-")?15000:60000);
        let resp,r;
        try{resp=await fetch("/api/"+path,{method:"POST",headers,body,credentials:"same-origin",cache:"no-store",redirect:"error",signal:controller.signal});r=await resp.json();}
        catch{throw Error("Node connection failed or timed out. Check pending before retrying a payment.");}
        finally{clearTimeout(timer);}
        if(epoch!==walletEpoch)throw Error("Wallet changed or locked during request. Reconcile any submission after unlocking.");
        if(!resp.ok||r.error)throw Error(r.error||"Wallet API rejected request.");return r;''')
s=replace(s,'invalidate();const scan=await refresh();draft=await allocateChange(','invalidate();const epoch=intentEpoch,scan=await refresh();if(epoch!==intentEpoch)throw Error("Payment preview invalidated.");const planned=await allocateChange(')
s=replace(s,'scanPaths(scan)));$("review").textContent=','scanPaths(scan)));if(epoch!==intentEpoch)throw Error("Payment preview invalidated.");draft=planned;$("review").textContent=')
s=replace(s,'const d=draft,paths=d.change?','const epoch=intentEpoch,d=draft,paths=d.change?')
s=replace(s,'const out=await api("check",payload);','const out=await api("check",payload);if(epoch!==intentEpoch)throw Error("Payment review invalidated.");')
s=replace(s,'const r=signed;\n        if(!confirm','const r=signed,epoch=intentEpoch;\n        if(!confirm')
s=replace(s,'await navigator.locks.request("pbody-mainnet-send."+walletPublic.receive[0],async()=>{','await navigator.locks.request("pbody-mainnet-send."+walletPublic.receive[0],{ifAvailable:true},async lock=>{\n          if(!lock||!current||epoch!==intentEpoch||signed!==r)throw Error("Payment invalidated or another tab is sending. Refresh and reconcile before retrying.");')
head=re.sub(r'sha256-[A-Za-z0-9+/=]+','sha256-'+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode(),head,count=1)
p.write_text(head+"<script>"+s+"</script>"+tail)
