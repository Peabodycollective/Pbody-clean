"""Mainnet P2WPKH review and durable per-transaction submission journal.
No wallet RPC, no arbitrary payment amount cap. Bounded inputs/fee and exact output review.
"""
import hashlib,json,os,stat,sqlite3,time,re
from pathlib import Path
DIR=Path.home()/".local/share/pbody-mainnet-payments"
def need(c,ok,msg):
    if not ok:raise c.APIError(msg)
def wallet(c,x):
    k=c.account_xpub(x)
    from chain_policy import MAIN_XPUB
    need(c,k!=MAIN_XPUB,"Published fixture wallet cannot be used.")
    return hashlib.sha256(k.encode()).hexdigest()
def db(c):
    DIR.mkdir(parents=True,mode=0o700,exist_ok=True)
    s=DIR.lstat()
    need(c,stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and s.st_mode&0o077==0,"Unsafe payment state directory.")
    p=DIR/"journal.sqlite3";fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        s=os.fstat(fd);need(c,stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_mode&0o077==0,"Unsafe payment journal.")
    finally:os.close(fd)
    d=sqlite3.connect(p,timeout=5);d.execute("PRAGMA synchronous=FULL")
    d.execute("CREATE TABLE IF NOT EXISTS transactions(wallet TEXT NOT NULL, txid TEXT PRIMARY KEY, inputs TEXT NOT NULL, created INTEGER NOT NULL, state TEXT NOT NULL, height INTEGER, block TEXT)")
    return d
def migrate_beta(c,key,w):
    """Preserve a previous beta attempt for this exact wallet, without changing old files."""
    old=Path.home()/".local/share/pbody-live-beta"
    attempt=old/"attempt.json";arm=old/"authorization.json"
    if not attempt.exists() and not attempt.is_symlink():return
    def read(p):
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd) as f:
            st=os.fstat(f.fileno());need(c,stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_mode&0o077==0 and st.st_size<=4096,"Unsafe previous beta record.")
            return json.load(f)
    a=read(arm);p=read(attempt)
    _,paths=c.public_range(key)
    if paths.get(c.witness_script(a["source"]))!=(0,0) or paths.get(c.witness_script(a["change"]))!=(1,0):return
    t=c.hash64(p["txid"]);prev=c.hash64(p["input_txid"]);n=p["input_vout"];need(c,type(n) is int and 0<=n<=0xffffffff,"Invalid previous beta input.")
    d=db(c)
    try:
        with d:d.execute("INSERT OR IGNORE INTO transactions VALUES(?,?,?,?,?,?,?)",(w,t,json.dumps([[prev,n]]),int(time.time()),"pending",None,None))
    finally:d.close()
def entries(c,w):
    d=db(c)
    try:return d.execute("SELECT txid,inputs,created,state,height,block FROM transactions WHERE wallet=? ORDER BY created DESC",(w,)).fetchall()
    finally:d.close()
def reserved(c,w):
    return {tuple(i) for t,raw,created,state,h,b in entries(c,w) if state=="pending" for i in json.loads(raw)}
def filter_scan(c,data,r):
    w=wallet(c,data["xpub"]);migrate_beta(c,data["xpub"],w);held=reserved(c,w);before=len(r["unspents"])
    r["unspents"]=[u for u in r["unspents"] if (u["txid"],u["vout"]) not in held];r["reserved_count"]=before-len(r["unspents"])
    return r
def review(c,data,info,submit):
    c.exact(data,["xpub","raw","txid","recipient","amount_sat","fee_sat","change_sat"])
    w=wallet(c,data["xpub"]);migrate_beta(c,data["xpub"],w);txid=c.hash64(data["txid"]);raw=data["raw"]
    need(c,isinstance(raw,str) and re.fullmatch(r"(?:[0-9a-f]{2}){100,4000}",raw),"Invalid bounded raw transaction.")
    amount,fee,change=(data[k] for k in ("amount_sat","fee_sat","change_sat"))
    need(c,all(type(v) is int for v in (amount,fee,change)) and 546<=amount<=2100000000000000 and 0<fee<=100000 and (change==0 or change>=546) and amount+fee+change<=2100000000000000,"Invalid amount or fee.")
    dest=c.witness_script(c.address(data["recipient"]));_,paths=c.public_range(data["xpub"]);change_script=next((s for s,p in paths.items() if p==(1,0)),None)
    need(c,change_script is not None and (not change or dest!=change_script),"Invalid change script.")
    net=c.rpc("getnetworkinfo");need(c,type(net.get("connections")) is int and net["connections"]>0,"Mainnet node has no peers.")
    tip=c.hash64(info["bestblockhash"]);dec=c.rpc("decoderawtransaction",raw);ins=dec.get("vin");outs=dec.get("vout");vs=dec.get("vsize")
    need(c,dec.get("txid")==txid and dec.get("version")==2 and dec.get("locktime")==0 and type(ins) is list and 1<=len(ins)<=20 and type(outs) is list and len(outs)==(2 if change else 1) and type(vs) is int and 100<=vs<=2000 and vs<=fee<=min(vs*12,100000),"Transaction outside reviewed policy.")
    held=reserved(c,w);seen=set();total=0
    for row in ins:
        t=c.hash64(row.get("txid"));v=row.get("vout");witness=row.get("txinwitness")
        need(c,type(v) is int and 0<=v<=0xffffffff and (t,v) not in seen and (t,v) not in held and row.get("sequence")==0xffffffff and row.get("scriptSig",{}).get("hex")=="" and type(witness) is list and len(witness)==2 and isinstance(witness[0],str) and re.fullmatch(r"(?:[0-9a-f]{2}){9,73}",witness[0]) and witness[0].endswith("01") and isinstance(witness[1],str) and re.fullmatch(r"(02|03)[0-9a-f]{64}",witness[1]),"Invalid, duplicate or pending input.")
        seen.add((t,v));live=c.rpc("gettxout",t,v,"true");pubhash=hashlib.new("ripemd160",hashlib.sha256(bytes.fromhex(witness[1])).digest()).hexdigest();script="0014"+pubhash
        need(c,type(live) is dict and live.get("bestblock")==tip and live.get("confirmations",0)>=1 and live.get("coinbase") is False and live.get("scriptPubKey",{}).get("hex")==script and script in paths,"Input not live, confirmed or owned by account.")
        total+=c.satoshis(live.get("value"))
    need(c,total==amount+fee+change,"Input total differs from reviewed payment.")
    for j,(s,value) in enumerate([(dest,amount)]+([(change_script,change)] if change else [])):
        o=outs[j];need(c,o.get("n")==j and o.get("scriptPubKey",{}).get("hex")==s and c.satoshis(o.get("value"))==value,"Output differs from exact reviewed payment.")
    need(c,c.rpc("getbestblockhash",plain=True)==tip,"Mainnet tip changed; refresh.")
    a=c.rpc("testmempoolaccept",json.dumps([raw]),"0.001")
    need(c,type(a) is list and len(a)==1 and a[0].get("allowed") is True and a[0].get("txid")==txid and a[0].get("vsize")==vs and c.satoshis(a[0].get("fees",{}).get("base"))==fee,"Core rejected or differs from reviewed payment.")
    if submit:
        need(c,c.rpc("getbestblockhash",plain=True)==tip,"Tip changed, no broadcast.")
        d=db(c)
        try:
            with d:
                # Single-threaded API; SQLite UNIQUE txid prevents repeated submissions.
                d.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?,?)",(w,txid,json.dumps(sorted(seen)),int(time.time()),"pending",None,None))
        except sqlite3.IntegrityError:raise c.APIError("Transaction already recorded; reconcile, do not resend.") from None
        finally:d.close()
        need(c,c.rpc("sendrawtransaction",raw,"0.001",plain=True)==txid,"Submission uncertain; reconcile journal, do not resend.")
    return {"txid":txid,"submitted":submit,"vsize":vs,"fee_sat":fee}
def statuses(c,w,info):
    rows=entries(c,w);pending={t:(raw,created) for t,raw,created,s,h,b in rows if s=="pending"}
    tip=c.hash64(info["bestblockhash"]);height=info["blocks"];result=[]
    if not pending:return []
    pool=c.rpc("getrawmempool");need(c,type(pool) is list,"Invalid mempool.")
    found={}
    for t in pending:
        if t in pool:found[t]=("mempool",0,None,None)
        else:
            # An unspent confirmed output is direct evidence even after the recent-block window.
            for v in (0,1):
                u=c.rpc("gettxout",t,v,"true")
                if isinstance(u,dict) and u.get("bestblock")==tip and type(u.get("confirmations")) is int and u["confirmations"]>=1:
                    h=height-u["confirmations"]+1;b=c.hash64(c.rpc("getblockhash",h,plain=True));found[t]=("confirmed",u["confirmations"],h,b);break
    if set(pending)-set(found):
        h=tip
        for depth in range(min(32,height+1)):
            block=c.rpc("getblock",h,1);need(c,block.get("hash")==h and block.get("height")==height-depth and type(block.get("tx")) is list,"Invalid active block.")
            for t in set(pending)-set(found):
                if t in block["tx"]:found[t]=("confirmed",depth+1,height-depth,h)
            if set(pending)<=set(found):break
            if depth<min(32,height+1)-1:h=c.hash64(block["previousblockhash"])
    for t,(raw,created) in pending.items():
        state,conf,h,b=found.get(t,("unknown",0,None,None))
        if state=="unknown":
            live=[c.rpc("gettxout",x[0],x[1],"true") for x in json.loads(raw)]
            if all(isinstance(u,dict) and u.get("bestblock")==tip and u.get("confirmations",0)>=1 for u in live):state="inputs-live"
        result.append({"txid":t,"state":state,"confirmations":conf,"created":created})
    need(c,c.rpc("getbestblockhash",plain=True)==tip,"Mainnet tip changed; reconcile again.")
    d=db(c)
    try:
        with d:
            for t,(s,conf,h,b) in found.items():
                if s=="confirmed":d.execute("UPDATE transactions SET state='confirmed',height=?,block=? WHERE txid=? AND wallet=?",(h,b,t,w))
    finally:d.close()
    return result
def dispatch(c,path,data,info):
    if path in {"/api/check","/api/broadcast"}:return review(c,data,info,path.endswith("broadcast"))
    c.exact(data,["xpub"] if path=="/api/pending" else ["xpub","txid"])
    w=wallet(c,data["xpub"]);migrate_beta(c,data["xpub"],w);rows=statuses(c,w,info)
    if path=="/api/release-pending":
        t=c.hash64(data["txid"]);need(c,any(r["txid"]==t and r["state"]=="inputs-live" for r in rows),"Cannot release: transaction may be submitted or inputs spent.")
        d=db(c)
        try:
            with d:d.execute("UPDATE transactions SET state='released' WHERE wallet=? AND txid=? AND state='pending'",(w,t))
        finally:d.close()
        return {"released":True,"txid":t}
    return {"rows":rows}
