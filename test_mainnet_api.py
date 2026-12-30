import json,sys,hashlib,struct,tempfile,threading,http.client
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric import ec,utils
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidSignature
import pbody as c,payment_journal as j
from chain_policy import CHAIN
f=json.load(open(sys.argv[1]));first,second=f["sent"]
h=lambda x:hashlib.sha256(hashlib.sha256(x).digest()).digest()
u32=lambda n:struct.pack("<I",n);u64=lambda n:struct.pack("<Q",n)
for record in f["sent"]:
    w=record["wire"];p=record["payload"];points=[bytes.fromhex(i["txid"])[::-1]+u32(i["vout"]) for i in w["inputs"]];seq=u32(0xffffffff)
    outputs=b"".join(u64(o["sat"])+bytes([len(bytes.fromhex(o["script"]))])+bytes.fromhex(o["script"]) for o in w["outputs"])
    for i,(sig,pub) in enumerate(w["ws"]):
        sig=bytes.fromhex(sig);pub=bytes.fromhex(pub);pkh=hashlib.new("ripemd160",hashlib.sha256(pub).digest()).digest()
        prev=next(x for x in record["prevouts"] if (x["txid"],x["vout"])==(w["inputs"][i]["txid"],w["inputs"][i]["vout"]))
        assert "0014"+pkh.hex()==prev["scriptPubKey"] and sig[-1]==1
        digest=h(u32(2)+h(b"".join(points))+h(seq*len(points))+points[i]+b"\x19\x76\xa9\x14"+pkh+b"\x88\xac"+u64(round(prev["amount"]*1e8))+seq+h(outputs)+u32(0)+u32(1))
        key=ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256K1(),pub)
        key.verify(sig[:-1],digest,ec.ECDSA(utils.Prehashed(hashes.SHA256())))
        try:key.verify(sig[:-1],bytes([digest[0]^1])+digest[1:],ec.ECDSA(utils.Prehashed(hashes.SHA256())))
        except InvalidSignature:pass
        else:raise AssertionError("Mutation accepted")
print("PASS: independent BIP143 ECDSA verification of all three browser signatures and mutation rejection.")
tmp=tempfile.TemporaryDirectory();j.DIR=Path(tmp.name)/"journal";c.RELAY_DIR=Path(tmp.name)/"relay"
from public_boundary import verify_chat_frame
msg={k:f["chat"][k] for k in ("box","id","iv","cipher","sender","signature")}
assert verify_chat_frame(msg)
assert not verify_chat_frame({**msg,"id":"ff"*16})
assert c.relay("/api/chat-send",msg)["accepted"]
assert c.relay("/api/chat-pull",{"box":msg["box"],"sender":msg["sender"]})["rows"][0]["signature"]==msg["signature"]
print("PASS: independently verified actual browser frame signature and Python relay interoperability.")

xpub=first["payload"]["xpub"];assert c.account_xpub(xpub)==xpub
src=c.witness_script(f["source"]);high=c.witness_script(f["high"]);dest=c.witness_script(f["destination"]);chg=f["change"]
paths={src:(0,0),high:(0,999),f["changeFirst"]:(1,1),chg:(1,2)}
c.public_range=lambda k:([],paths)
tip="a"*64;state={"chain":"main","genesis":CHAIN["main"]["genesis"],"reject":False,"changed":False,"lose":False,"pool":[],"sequence_calls":0,"sequence_change":False}
calls=[];coins={}
def load(record):
    coins.clear()
    coins.update({(u["txid"],u["vout"]):u for u in record["prevouts"]})
load(first)
records={r["payload"]["raw"]:r for r in f["sent"]}
def rpc(method,*args,**kw):
    calls.append((method,args))
    if method=="getblockchaininfo":return {"chain":state["chain"],"blocks":22387,"headers":22387,"initialblockdownload":False,"bestblockhash":tip}
    if method=="getblockhash":return state["genesis"] if args[0]==0 else tip
    if method=="getnetworkinfo":return {"connections":10}
    if method=="validateaddress":return {"isvalid":True,"scriptPubKey":c.witness_script(args[0])}
    if method=="getbestblockhash":return "b"*64 if state["changed"] else tip
    if method=="gettxout":
        u=coins.get((args[0],args[1]))
        return {"bestblock":tip,"confirmations":22387-u["height"]+1,"coinbase":u["coinbase"],"scriptPubKey":{"hex":u["scriptPubKey"]},"value":u["amount"]} if u else None
    if method=="scantxoutset":return {"success":True,"height":22387,"bestblock":tip,"unspents":[{k:v for k,v in u.items() if k not in ("branch","index")} for u in coins.values()]}
    if method=="decoderawtransaction":
        r=records[args[0]]["wire"];return {"version":2,"locktime":0,"txid":r["txid"],"vsize":r["vsize"],"vin":[{**u,"sequence":0xffffffff,"scriptSig":{"hex":""},"txinwitness":ws} for u,ws in zip(r["inputs"],r["ws"])],"vout":[{"n":i,"value":o["sat"]/1e8,"scriptPubKey":{"hex":o["script"]}} for i,o in enumerate(r["outputs"])]}
    if method=="testmempoolaccept":
        p=records[json.loads(args[0])[0]]["payload"];w=records[p["raw"]]["wire"];return [{"allowed":not state["reject"],"txid":p["txid"],"vsize":w["vsize"],"fees":{"base":p["fee_sat"]/1e8}}]
    if method=="sendrawtransaction":
        p=records[args[0]]["payload"];assert any(e[0]==p["txid"] for e in j.entries(c,j.wallet(c,xpub)));state["pool"].append(p["txid"])
        if state["lose"]:raise c.APIError("Lost response")
        return p["txid"]
    if method=="getrawmempool":
        if args==("false","true"):
            state["sequence_calls"]+=1
            return {"txids":state["pool"],"mempool_sequence":state["sequence_calls"] if state["sequence_change"] else 1}
        return state["pool"]
    if method=="getblock":return {"hash":tip,"height":22387,"tx":[first["wire"]["txid"],second["wire"]["txid"]],"previousblockhash":tip}
    raise AssertionError(method)
c.rpc=rpc
def reject(f):
    try:f()
    except c.APIError:pass
    else:raise AssertionError("Unsafe request accepted")
p=first["payload"];q=second["payload"]
# An abandoned first preview must never be reused.
assert c.dispatch("/api/change-allocate",{"xpub":xpub,"recipient":f["destination"]})["index"]==1
assert c.dispatch("/api/change-allocate",{"xpub":xpub,"recipient":f["destination"]})=={"index":2,"script":chg}
reject(lambda:c.dispatch("/api/broadcast",p)) # even valid signed tx needs bound preflight
reject(lambda:c.dispatch("/api/check",{**p,"change_index":1}))
reject(lambda:c.dispatch("/api/check",{**p,"change_index":0}))
reject(lambda:c.dispatch("/api/check",{**p,"change_index":1000}))
assert c.dispatch("/api/scan",{"xpub":xpub})["unspents"][1]["index"]==999
state["sequence_change"]=True
reject(lambda:c.dispatch("/api/scan",{"xpub":xpub}))
state["sequence_change"]=False
mature=next(u for u in coins.values() if u["coinbase"])
assert mature["height"]==22387-99
mature["height"]+=1
assert all(not u["coinbase"] for u in c.dispatch("/api/scan",{"xpub":xpub})["unspents"])
reject(lambda:c.dispatch("/api/check",p))
mature["height"]-=1
assert c.dispatch("/api/check",p)["submitted"] is False
# Capacity boundary with 500 coherent outputs, then fail closed at 501.
original=dict(coins);coins.clear()
sample=next(iter(original.values()))
for i in range(500):
    u={**sample,"txid":f"{i+1000:064x}","vout":0,"coinbase":False,"amount":0.01}
    coins[(u["txid"],0)]=u
assert len(c.dispatch("/api/scan",{"xpub":xpub})["unspents"])==500
u={**sample,"txid":"9"*64,"vout":0,"coinbase":False,"amount":0.01}
coins[(u["txid"],0)]=u
reject(lambda:c.dispatch("/api/scan",{"xpub":xpub}))
coins.clear();coins.update(original)

for k,v in [("amount_sat",p["amount_sat"]+1),("recipient",f["source"]),("fee_sat",100001)]:
    reject(lambda:c.dispatch("/api/broadcast",{**p,k:v}))
for k,v in [("chain","regtest"),("genesis","b"*64),("reject",True),("changed",True)]:
    old=state[k];state[k]=v;reject(lambda:c.dispatch("/api/broadcast",p));state[k]=old
assert not any(x[0]=="sendrawtransaction" for x in calls)
state["lose"]=True;reject(lambda:c.dispatch("/api/broadcast",p));reject(lambda:c.dispatch("/api/broadcast",p))
assert len(c.dispatch("/api/scan",{"xpub":xpub})["unspents"])==0
assert c.dispatch("/api/pending",{"xpub":xpub})["rows"][0]["state"]=="mempool"
# Second payment uses independent confirmed change, not the held original inputs.
load(second);state["lose"]=False;assert c.dispatch("/api/broadcast",q)["submitted"]
assert sum(x[0]=="sendrawtransaction" for x in calls)==2
state["pool"]=[];coins.clear();r=c.dispatch("/api/pending",{"xpub":xpub});assert len(r["rows"])==2 and all(x["state"]=="confirmed" for x in r["rows"])
assert c.dispatch("/api/pending",{"xpub":xpub})["rows"]==[]
print("PASS: 100 PCN simulated input total, exact review, wrong chain/genesis, fee and recipient tamper rejection, lost response, reservations, second payment, confirmation reconciliation.")
# Verify actual emitted browser ownership proofs independently against account xpub.
from public_boundary import proof_digest,verify_proof,LOCAL
assert len(f["proofs"])>=4
for entry in f["proofs"]:
    raw=entry["body"].encode();headers=entry["headers"];x=json.loads(raw)["xpub"]
    digest=proof_digest(f.get("origin",LOCAL),headers["X-Pbody-Token"],entry["path"],headers["X-Pbody-Nonce"],raw)
    assert verify_proof(x,headers["X-Pbody-Proof"],digest,c.account_xpub)
    assert not verify_proof(x,headers["X-Pbody-Proof"],proof_digest(f.get("origin",LOCAL),headers["X-Pbody-Token"],entry["path"],headers["X-Pbody-Nonce"],raw+b" "),c.account_xpub)
print("PASS: independently verified actual browser-generated account signatures; altered request bytes rejected.")
tmp.cleanup()
