"""Read-only, bounded wallet accounting from a coherent Core chain/mempool snapshot.
Separate from spending: never returns spendable inputs or mutates the journal.
"""
import time
import json
import payment_journal as journal
from chain_policy import MAX_SCAN_OUTPUTS, eligible_output

MAX_POOL=128
MAX_OUTPUTS=5000
MAX_UTXOS=MAX_SCAN_OUTPUTS
MAX_SAT=21000000*100000000

def snapshot(c,data,info):
    c.exact(data,["xpub"])
    key=c.account_xpub(data["xpub"])
    w=journal.wallet(c,key)
    tip=c.hash64(info["bestblockhash"])
    height=info["blocks"]
    start=time.monotonic()
    def need(ok,msg):
        if not ok:raise c.APIError(msg)
    def amount(x):return c.satoshis(x)
    def point(t,n):
        need(type(n) is int and 0<=n<=0xffffffff,"Invalid outpoint in accounting snapshot.")
        return c.hash64(t),n
    def pool():
        r=c.rpc("getrawmempool","false","true")
        need(isinstance(r,dict) and type(r.get("mempool_sequence")) is int and isinstance(r.get("txids"),list),"Node lacks coherent mempool snapshot support.")
        ids=[c.hash64(t) for t in r["txids"]]
        need(len(ids)==len(set(ids)) and len(ids)<=MAX_POOL,"Mempool exceeds private accounting limit; pending status unavailable.")
        return r["mempool_sequence"],set(ids)
    need(c.rpc("getmempoolinfo").get("loaded") is True,"Node is still loading the mempool; refresh.")
    seq,ids=pool()
    descriptors,paths=c.public_range(key)
    r=c.rpc("scantxoutset","start",json.dumps(descriptors,separators=(",",":")))
    need(isinstance(r,dict) and r.get("success") is True and r.get("bestblock")==tip and r.get("height")==height and isinstance(r.get("unspents"),list) and len(r["unspents"])<=MAX_UTXOS,"Incomplete or changed chain snapshot; refresh.")
    confirmed={}
    for u in r["unspents"]:
        p=point(u.get("txid"),u.get("vout"))
        s=u.get("scriptPubKey")
        need(p not in confirmed and s in paths and type(u.get("coinbase")) is bool,"Unexpected confirmed output.")
        h=u.get("height")
        need(type(h) is int and 1<=h<=height,"Invalid confirmed output height.")
        # Only immature mining outputs are excluded from available balance.
        immature=not eligible_output(u["coinbase"],height-h+1)
        confirmed[p]=(amount(u.get("amount")),paths[s],immature)
    pending={}; transactions={}; spent=set(); count=0
    for t in sorted(ids):
        need(time.monotonic()-start<15,"Accounting snapshot timed out; refresh.")
        tx=c.rpc("getrawtransaction",t,"1")
        need(isinstance(tx,dict) and tx.get("txid")==t and isinstance(tx.get("vin"),list) and isinstance(tx.get("vout"),list),"Invalid mempool transaction.")
        ins=[];outs=[]
        for i in tx["vin"]:
            p=point(i.get("txid"),i.get("vout"))
            need(p not in spent,"Conflicting mempool snapshot; refresh.")
            spent.add(p);ins.append(p)
        for o in tx["vout"]:
            p=point(t,o.get("n"));v=amount(o.get("value"));s=o.get("scriptPubKey",{}).get("hex")
            need(p[1]==len(outs),"Unexpected mempool output order.")
            outs.append((p,v))
            if s in paths:pending[p]=(v,paths[s],False)
        count+=len(ins)+len(outs)
        need(count<=MAX_OUTPUTS,"Mempool accounting work limit reached; refresh later.")
        transactions[t]=(ins,outs)
    # The confirmed scan cannot see a parent mined during the scan, or a
    # replaced transaction. Reject the entire view instead of showing zero.
    held=journal.reserved(c,w,info)
    need(c.rpc("getbestblockhash",plain=True)==tip and pool()==(seq,ids) and c.rpc("getbestblockhash",plain=True)==tip and c.rpc("getmempoolinfo").get("loaded") is True,"Chain or mempool changed; refresh.")
    owned={**confirmed,**pending}
    rows=[]
    for t,(ins,outs) in transactions.items():
        incoming=sum(v for p,v in outs if p in pending)
        outgoing=sum(owned[p][0] for p in ins if p in owned)
        if not incoming and not outgoing:continue
        fee=sum(owned[p][0] for p in ins)-sum(v for p,v in outs) if ins and all(p in owned for p in ins) else None
        need(fee is None or 0<=fee<=MAX_SAT,"Invalid observed fee.")
        rows.append({"txid":t,"received_sat":incoming,"spent_sat":outgoing,"net_sat":incoming-outgoing,"fee_sat":fee})
    available=reserved=mining=receipt=change=0
    for p,(v,path,coinbase) in confirmed.items():
        if p in spent:continue
        if coinbase:mining+=v
        elif p in held:reserved+=v
        else:available+=v
    for p,(v,path,_) in pending.items():
        if p in spent:continue
        own_spend=any(i in owned for i in transactions[p[0]][0])
        if path[0]==1 and own_spend:change+=v
        else:receipt+=v
    total=available+reserved+mining+receipt+change
    need(0<=total<=MAX_SAT,"Accounting total outside supply.")
    return {"height":height,"bestblock":tip,"available_sat":available,"reserved_sat":reserved,
            "mining_sat":mining,"receipt_sat":receipt,"change_sat":change,"total_sat":total,"rows":rows}
