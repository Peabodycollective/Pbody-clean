"""Apply reviewed web boundary without changing the cryptographic wallet or backup formats."""
from pathlib import Path
import hashlib, base64, re
p=Path("Pbody-Wallet-1.0.html")
head,rest=p.read_text().split("<script>",1)
s,tail=rest.split("</script>",1)
a=s.index("      async function api(path,data){")
b=s.index("      }",a)+len("      }")
s=s[:a]+'''      function allowedOrigin(){return location.origin==="http://127.0.0.1:8788"||location.origin==="https://wallet.peabodycollective.com";}
      function apiProof(path,body,token,xpub){
        if(!current||!walletPublic||walletPublic.xpub!==xpub)throw Error("Unlock the matching wallet first.");
        const nonce=hexstr(crypto.getRandomValues(new Uint8Array(16)));
        const msg=["Pbody/API-ownership/v1",location.origin,token,"/api/"+path,nonce,hexstr(sha2562(new TextEncoder().encode(body)))].join("\\n");
        const seed=mnemonicToSeedSync(checked(current),""),keys=[];
        try{
          let k=HDKey.fromMasterSeed(seed);keys.push(k);
          for(const i of [84,9444,0]){k=k.deriveChild(i+2147483648);keys.push(k);}
          if(k.publicExtendedKey!==xpub)throw Error("Account proof mismatch.");
          return {"X-Pbody-Nonce":nonce,"X-Pbody-Proof":hexstr(k.sign(sha2562(new TextEncoder().encode(msg))))};
        }finally{seed.fill(0);for(const k of keys)k.wipePrivateData();}
      }
      async function api(path,data){
        if(!allowedOrigin())throw Error("Open the wallet at its official HTTPS domain or local test origin.");
        const token=document.querySelector('meta[name="pbody-session"]').content;
        const body=JSON.stringify(data),headers={"Content-Type":"application/json","X-Pbody-Token":token};
        if(Object.hasOwn(data,"xpub"))Object.assign(headers,apiProof(path,body,token,data.xpub));
        let resp;try{resp=await fetch("/api/"+path,{method:"POST",headers,body,credentials:"same-origin",cache:"no-store",redirect:"error",...(path.startsWith("chat-")&&typeof AbortSignal!=="undefined"&&typeof AbortSignal.timeout==="function"?{signal:AbortSignal.timeout(15000)}:{})});}catch{throw Error("Node connection failed. A payment may have been submitted; check before retrying.");}
        const r=await resp.json();if(!resp.ok||r.error)throw Error(r.error||"Wallet API rejected request.");return r;
      }'''+s[b:]
s=s.replace('if (location.origin !== "http://127.0.0.1:8788") throw Error("Open the local server at http://127.0.0.1:8788/");','if (!allowedOrigin()) throw Error("Open the official HTTPS wallet or local test origin.");')
assert s.count('location.origin')==3
for old,new in [
 ("Private Mainnet","Mainnet Review"),
 ("Private loopback/SSH deployment; not independently audited.","HTTPS or local development origin; not independently audited."),
 ("Keep encrypted backups and do not expose this service publicly.","Keep encrypted backups. Community review build; use dedicated test funds."),
 ("your local node","the Peabody node"),
 ("your private Peabody node","the Peabody node"),
 ("Private Mainnet","Mainnet Review")
]:
 head=head.replace(old,new);s=s.replace(old,new)
head=re.sub(r"sha256-[A-Za-z0-9+/=]+","sha256-"+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode(),head,count=1)
marker='<details><summary>Pbody project license — AGPLv3</summary>'
assert head.count(marker)==1
head=head.replace(marker,marker+'<p><a href="/source.zip" download>Download the corresponding source for this hosted build</a> (HTTPS deployment).</p>')
p.write_text(head+"<script>"+s+"</script>"+tail)
