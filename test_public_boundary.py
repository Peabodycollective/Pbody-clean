"""HTTP boundary integration, isolated synthetic wallets, no live node/funds."""
import hashlib, http.client, json, re, threading
from unittest.mock import patch
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils
import pbody as c
from public_boundary import Boundary, DOMAIN, N, proof_digest

def fixture():
    key=ec.generate_private_key(ec.SECP256K1())
    pub=key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.CompressedPoint)
    raw=bytes.fromhex("0488b21e030000000080000000")+b"\x11"*32+pub
    v=int.from_bytes(raw+hashlib.sha256(hashlib.sha256(raw).digest()).digest()[:4],"big")
    x=""
    while v:v,r=divmod(v,58);x=c.BASE58[r]+x
    assert c.account_xpub(x)==x
    return key,x
key1,x1=fixture();key2,x2=fixture()
c.ORIGIN=DOMAIN;c.HOST_HEADER=DOMAIN.split("://")[1];c.BOUNDARY=Boundary(DOMAIN)
server=c.BoundedServer(("127.0.0.1",0),c.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
hits=[]
ip="127.0.0.1"
def request(method,path,body=None,headers=None):
    h={"Host":c.HOST_HEADER,"X-Pbody-Client-IP":ip}
    h.update(headers or {})
    cn=http.client.HTTPConnection("127.0.0.1",server.server_address[1],timeout=5)
    cn.request(method,path,body,h);r=cn.getresponse()
    result=(r.status,dict(r.getheaders()),r.read());cn.close();return result
def session():
    status,h,body=request("GET","/")
    assert status==200
    cookie=h["Set-Cookie"]
    assert "__Host-pbody=" in cookie and all(x in cookie for x in ("Secure","HttpOnly","SameSite=Strict","Path=/"))
    csrf=re.search(rb'<meta name="pbody-session" content="([^"]+)">',body)[1].decode()
    return cookie.split(";")[0],csrf
def make(cookie,csrf,key,xpub,path="/api/pending",nonce="ab"*16,**data):
    raw=json.dumps({"xpub":xpub,**data},separators=(",",":")).encode()
    digest=proof_digest(DOMAIN,csrf,path,nonce,raw)
    r,s=utils.decode_dss_signature(key.sign(digest,ec.ECDSA(utils.Prehashed(hashes.SHA256()))))
    sig=f"{r:064x}{min(s,N-s):064x}"
    return raw,{"Cookie":cookie,"Origin":DOMAIN,"Content-Type":"application/json","X-Pbody-Token":csrf,"X-Pbody-Nonce":nonce,"X-Pbody-Proof":sig}
def post(path,raw,h):return request("POST",path,raw,h)[0]
def dispatch(path,data):hits.append((path,data));return {"ok":True}
try:
    with patch.object(c,"dispatch",dispatch):
        a,ta=session();b,tb=session()
        assert a!=b and ta!=tb
        raw,h=make(a,ta,key1,x1)
        assert post("/api/pending",raw,h)==200
        assert post("/api/pending",raw,h)==429 # replay
        assert post("/api/pending",raw,{**h,"Cookie":b})==403
        assert post("/api/pending",raw,{**h,"Origin":"https://other.invalid"})==403
        assert post("/api/pending",raw,{**h,"Host":"other.invalid"})==403
        assert post("/api/pending",raw,{**h,"X-Pbody-Client-IP":""})==403
        assert post("/api/pending",raw,{**h,"X-Pbody-Proof":""})==403
        assert post("/api/pending",raw+b" ",h)==403
        raw2,h2=make(b,tb,key2,x1,nonce="cd"*16)
        assert post("/api/pending",raw2,h2)==403 # attacker has own key, victim xpub
        raw3,h3=make(b,tb,key2,x2,nonce="ef"*16)
        assert post("/api/pending",raw3,h3)==200
        assert post("/api/release-pending",raw3,h3)==403 # wrong route
        raw4,h4=make(a,ta,key1,x1,path="/api/release-pending",nonce="01"*16,txid="11"*32)
        assert post("/api/release-pending",raw4,h4)==200
        assert len(hits)==3
        assert post("/api/fund",b"{}",h)==404
        assert request("GET","/",headers={"Cookie":a})[1].get("Set-Cookie") is None
        # Verify bounded dispatch rejects rather than running concurrent journal work.
        raw5,h5=make(a,ta,key1,x1,nonce="02"*16)
        with c.WORK:assert post("/api/pending",raw5,h5)==503
        assert len(hits)==3
        # Relay sessions and origin checks still required; box is an opaque shared capability.
        relay={"Cookie":b,"Origin":DOMAIN,"Content-Type":"application/json","X-Pbody-Token":tb}
        # Use fresh simulated IP admission budget for separate device.
        ip="::1"
        assert post("/api/chat-pull",b'{"box":"' + b"1"*64+b'"}',relay)==200
        assert post("/api/chat-pull",b"{}",{**relay,"Cookie":a})==403
        from public_boundary import chat_digest
        sender=key1.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.CompressedPoint).hex()
        frame={"box":"22"*32,"id":"33"*16,"iv":"44"*12,"cipher":"55"*32,"sender":sender}
        r,t=utils.decode_dss_signature(key1.sign(chat_digest(*(frame[k] for k in ("box","id","iv","cipher","sender"))),ec.ECDSA(utils.Prehashed(hashes.SHA256()))))
        frame["signature"]=f"{r:064x}{min(t,N-t):064x}"
        assert post("/api/chat-send",json.dumps({**frame,"signature":""}).encode(),relay)==403
        assert post("/api/chat-send",json.dumps(frame).encode(),relay)==200
        assert hits[-1][0]=="/api/chat-send"

        # Session expiry tested without real wait.
        with c.BOUNDARY.lock:
            for s in c.BOUNDARY.sessions.values():s["expires"]=0
        assert post("/api/pending",raw,h)==403
finally:server.shutdown();server.server_close()
print("PASS: HTTPS-mode HTTP isolation, independent sessions, host/origin, request body and route binding, cross-wallet attack, replay, expiry, relay session checks and concurrent work rejection.")
# Resource-admission unit tests (no external activity).
from email.message import Message
boundary=Boundary(DOMAIN)
headers=Message()
for _ in range(24):assert boundary.page(headers,"::1")
assert boundary.page(headers,"::1") is None
assert boundary.page(headers,"127.0.0.1")
for _ in range(20):assert boundary.admit("::1",5)
assert not boundary.admit("::1",5)
print("PASS: per-IP session creation ceiling and weighted budget enforced.")
