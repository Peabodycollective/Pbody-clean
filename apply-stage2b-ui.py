"""Stage 2B: reuse the original signer; extend bounded selection and coinbase policy."""
from pathlib import Path
import hashlib,base64,re
p=Path("Pbody-Wallet-1.0.html")
head,rest=p.read_text().split("<script>",1)
s,tail=rest.split("</script>",1)
def replace(text,old,new):
    if text.count(old)!=1:raise RuntimeError("Unexpected stage2b build input: "+old[:100])
    return text.replace(old,new,1)
head=replace(head,"Confirmed non-coinbase UTXOs only, up to 100 matches and 20 inputs per transaction.","Confirmed eligible outputs, including mature coinbase rewards (100 confirmations for next-block spending), up to 500 matches and 20 inputs per transaction.")
head=replace(head,"Available funds are confirmed non-coinbase outputs only.","Available funds are confirmed eligible outputs, including mature mining rewards.")
s=replace(s,"scan.unspents.length>100","scan.unspents.length>500")
s=replace(s,"paths.length>101","paths.length>501")
s=replace(s,'if(u.coinbase===true)continue;if(u.coinbase!==false)throw Error("Coinbase status missing; use the node\'s complete scan output.");','if(typeof u.coinbase!=="boolean"||(u.coinbase&&data.height-u.height+1<100))throw Error("Invalid or immature coinbase output in spendable scan.");')
s=replace(s,'if(u.coinbase!==false||!keys.some','if(typeof u.coinbase!=="boolean"||(u.coinbase&&scan.height-u.height+1<100)||!keys.some')
s=replace(s,'Mining outputs (not spendable in this build)','Immature mining outputs (not spendable)')
a=s.index('      coins.sort((a,b)=>a.value>b.value?-1:')
b=s.index('      function signPlan(',a)
s=s[:a]+'''      const choice=selectCoins(coins,send,Number(rate),sweep);
      const changeKey=keys.find(k=>k.branch===1&&k.index===0);
      if(!changeKey)throw Error("Change key unavailable.");
      return {...choice,rate:Number(rate),dest,changeAddress:changeKey.address,height:data.height};}
'''+s[b:]
marker='      function scanPlan('
s=replace(s,marker,Path("coin-selection.js").read_text()+"\n"+marker)
head=re.sub(r'sha256-[A-Za-z0-9+/=]+','sha256-'+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode(),head,count=1)
p.write_text(head+"<script>"+s+"</script>"+tail)
