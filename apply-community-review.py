"""Signed relay frames, privacy and recovery-gap disclosures; deterministic final build step."""
from pathlib import Path
import base64,hashlib,re
p=Path("Pbody-Wallet-1.0.html")
head,rest=p.read_text().split("<script>",1);s,tail=rest.split("</script>",1)
def rep(t,a,b):
    assert t.count(a)==1,a[:100]
    return t.replace(a,b,1)
s=rep(s,'const own=walletPublic.receive[0], ownPub=chatPub(current);','const own=walletPublic.receive[0], ownPub=chatPub(current), ownIdentity=identityKeys(current,k=>hexstr(k.publicKey));')
s=rep(s,'async function direction(a,ap,b,bp){','async function direction(a,ap,b,bp,sender){')
s=rep(s,'Pbody-Mainnet-Chat-v1','Pbody-Mainnet-Chat-v2')
s=rep(s,'return {box:hexstr(bits.slice(32)),key:','return {box:hexstr(bits.slice(32)),sender,key:')
s=rep(s,'return {out:await direction(own,ownPub,c.address,c.chatKey),in:await direction(c.address,c.chatKey,own,ownPub)};','return {out:await direction(own,ownPub,c.address,c.chatKey,ownIdentity),in:await direction(c.address,c.chatKey,own,ownPub,c.identityKey)};')
s=rep(s,'const chatAAD=(box,id)=>enc.encode(JSON.stringify(["pbody-mainnet-chat-v1",box,id]));','''const chatAAD=(box,id)=>enc.encode(JSON.stringify(["pbody-mainnet-chat-v2",box,id]));
      const chatFrameDigest=(box,id,iv,cipher,sender)=>idTag("chat-frame-v2",[box,id,iv,cipher,sender]);''')
s=rep(s,'return {box:dir.box,id,iv:hexstr(iv),cipher:hexstr(new Uint8Array(cipher))};','''const ivHex=hexstr(iv),cipherHex=hexstr(new Uint8Array(cipher));
        if(!current)throw Error("Wallet locked before message signing.");
        const signature=identityKeys(current,k=>{
          if(hexstr(k.publicKey)!==dir.sender)throw Error("Messaging identity changed.");
          return idSign(k.privateKey,chatFrameDigest(dir.box,id,ivHex,cipherHex,dir.sender));
        });
        return {box:dir.box,id,iv:ivHex,cipher:cipherHex,sender:dir.sender,signature};''')
s=rep(s,'        const plain=await crypto.subtle.decrypt({name:"AES-GCM",iv:unhex(row.iv),additionalData:chatAAD(dir.box,row.id),tagLength:128},dir.key,unhex(row.cipher));','''        if(row.sender!==dir.sender||!idVerify(dir.sender,row.signature,chatFrameDigest(dir.box,row.id,row.iv,row.cipher,row.sender)))throw Error("Message sender signature invalid.");
        const plain=await crypto.subtle.decrypt({name:"AES-GCM",iv:unhex(row.iv),additionalData:chatAAD(dir.box,row.id),tagLength:128},dir.key,unhex(row.cipher));''')
s=rep(s,'api("chat-pull",{box:dir.box})','api("chat-pull",{box:dir.box,sender:dir.sender})')
s=rep(s,'Relay retention: 7 days, 100 per direction.','Relay retention: 7 days. Sender limits: 30/hour, 100 retained across all contacts; sending pauses at capacity.')
head=rep(head,'<button id="previewTx" class="primary">Preview transaction</button>','<p class="muted">Preview only when ready: each change-producing preview retires a recovery index even if not sent. Pbody scans indices 0–999; another wallet may need an extended recovery scan.</p><button id="previewTx" class="primary">Preview transaction</button>')
head=rep(head,'<div id="view-contacts" hidden>','<div id="view-contacts" hidden><p class="muted">Contacts and message-read state are stored locally but are not encrypted. Avoid sensitive personal labels on shared devices.</p>')
head=rep(head,'Messages are encrypted in the browser; Peabody stores ciphertext, not message text.','Messages are encrypted and individually signed in the browser. The relay sees a pseudonymous sender key and mailbox metadata, not message text. Older unsigned messages are not displayed; update both clients.')
head=rep(head,'<button id="chatSend" class="primary">Encrypt & send</button>','<button id="chatSend" class="primary">Sign, encrypt & send</button>')
head=rep(head,'Record these recovery words. They restore your addresses independently of your encryption password.','Record these recovery words. They restore your addresses independently of your encryption password. Take your time and save the encrypted backup first. If setup takes longer than 10 minutes, the website session may expire; reload and unlock the saved vault before using the network.')
head=rep(head,'Relay retains up to 7 days or 100 messages per direction (purges on access).','Relay retains messages up to seven days. Each sender can send up to 30 messages per hour and retain up to 100 messages across all contacts. New sends are rejected until older messages expire if a limit is reached.')
head=re.sub(r'sha256-[A-Za-z0-9+/=]+','sha256-'+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode(),head,count=1)
p.write_text(head+"<script>"+s+"</script>"+tail)
