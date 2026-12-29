"""Pbody mainnet read-only public network information and one-address UTXO snapshot.
No mainnet wallet RPC, transaction construction, signing, or submission.
"""
import re, json, subprocess
from pathlib import Path
from decimal import Decimal
from chain_policy import CHAIN, deployment_state

CLI=Path.home()/"pcoin/build/bin/bitcoin-cli"
DATA=Path.home()/"pcoin-data"
BECH32="qpzry9x8gf2tvdw0s3jn54khce6mua7l"
MAX_SAT=21000000*100000000
class ReadOnlyError(Exception):pass
def need(ok,msg):
    if not ok:raise ReadOnlyError(msg)
def hash64(x):return isinstance(x,str) and re.fullmatch("[0-9a-f]{64}",x) is not None
def address_script(a):
    # Only exact lowercase PCoin witness v0/P2WPKH and v2/PQ addresses.
    need(isinstance(a,str) and re.fullmatch(r"pc1(?:q[023456789acdefghjklmnpqrstuvwxyz]{38}|z[023456789acdefghjklmnpqrstuvwxyz]{58})",a),"Enter one public pc1q or pc1z address (not a key or recovery phrase).")
    words=[BECH32.index(c) for c in a[3:]]
    chk=1
    for w in [ord(c)>>5 for c in "pc"]+[0]+[ord(c)&31 for c in "pc"]+words:
        top=chk>>25;chk=((chk&0x1ffffff)<<5)^w
        for i,g in enumerate((0x3b6a57b2,0x26508e6d,0x1ea119fa,0x3d4233dd,0x2a1462b3)):
            if (top>>i)&1:chk^=g
    version=words[0]
    need(chk==(1 if version==0 else 0x2bc830a3),"Mainnet address checksum failed.")
    acc=bits=0;out=bytearray()
    for w in words[1:-6]:
        acc=(acc<<5)|w;bits+=5
        if bits>=8:bits-=8;out.append((acc>>bits)&255)
    need(bits<5 and acc&((1<<bits)-1)==0 and len(out)==(20 if version==0 else 32),"Invalid witness program.")
    return ("0014" if version==0 else "5220")+out.hex()
def rpc(method,*args):
    # This is an independent adapter, not a caller-supplied method or chain.
    allowed=(method in {"getblockchaininfo","getnetworkinfo","getbestblockhash"} and not args
        or method=="getblockhash" and args==(0,)
        or method=="getdeploymentinfo" and len(args)==1 and hash64(args[0])
        or method=="validateaddress" and len(args)==1 and bool(address_script(args[0]))
        or method=="scantxoutset" and len(args)==2 and args[0]=="start" and isinstance(args[1],str)
            and re.fullmatch(r'\["raw\((?:0014[0-9a-f]{40}|5220[0-9a-f]{64})\)"\]',args[1]))
    need(allowed,"Mainnet RPC outside fixed read-only allowlist.")
    cmd=[str(CLI),"-chain=main","-datadir="+str(DATA),"-rpcconnect=127.0.0.1","-rpcport="+str(CHAIN["main"]["port"]),"-rpcclienttimeout=45",method,*map(str,args)]
    try:
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=50,check=True)
        s=p.stdout.strip()
        return s if method in {"getblockhash","getbestblockhash"} else json.loads(s,parse_float=Decimal)
    except (OSError, ValueError,subprocess.SubprocessError):raise ReadOnlyError("Mainnet node query failed or timed out. Check node; no payment was attempted.") from None
def info(call):
    i=call("getblockchaininfo")
    need(isinstance(i,dict) and i.get("chain")=="main","Refusing wrong network.")
    need(call("getblockhash",0)==CHAIN["main"]["genesis"],"Refusing wrong mainnet genesis.")
    need(type(i.get("blocks")) is int and i["blocks"]>=0 and hash64(i.get("bestblockhash")),"Invalid mainnet tip.")
    return i
def status(call):
    i=info(call);n=call("getnetworkinfo")
    need(isinstance(n,dict) and type(n.get("connections")) is int and n["connections"]>=0 and type(i.get("headers")) is int and i["headers"]>=i["blocks"] and type(i.get("initialblockdownload")) is bool,"Invalid mainnet network response.")
    try:pq=deployment_state("main",i,call("getdeploymentinfo",i["bestblockhash"]))
    except ReadOnlyError:pq={"state":"unknown","activation":CHAIN["main"]["activation"],"reason":"Deployment RPC unavailable."}
    need(call("getbestblockhash")==i["bestblockhash"],"Mainnet tip changed during query; refresh manually.")
    return {"chain":"main","genesis_verified":True,"height":i["blocks"],"headers":i["headers"],"ibd":i["initialblockdownload"],"peers":n["connections"],"version":str(n.get("subversion","unknown"))[:100],"bestblock":i["bestblockhash"],"pq":pq,"mainnet_spending":False}
def sat(x):
    need(type(x) in (int,float,Decimal),"Invalid node amount.")
    n=Decimal(str(x))*100000000
    need(n.is_finite() and n==n.to_integral_value() and 0<=n<=MAX_SAT,"Invalid node amount.")
    return int(n)
def watch(data,call):
    need(type(data) is dict and set(data)=={"address"},"Expected only a public address.")
    a=data["address"];script=address_script(a);i=info(call)
    need(i.get("initialblockdownload") is False and i.get("headers")==i["blocks"],"Mainnet node not synchronized; no scan started.")
    v=call("validateaddress",a)
    need(isinstance(v,dict) and v.get("isvalid") is True and v.get("scriptPubKey")==script,"Core address validation differs from local checksum/script.")
    r=call("scantxoutset","start",json.dumps(["raw("+script+")"],separators=(",",":")))
    need(isinstance(r,dict) and r.get("success") is True and r.get("bestblock")==i["bestblockhash"] and r.get("height")==i["blocks"] and isinstance(r.get("unspents"),list) and len(r["unspents"])<=10000,"Scan incomplete, too large, or tip changed; no balance reported.")
    seen=set();total=0
    for u in r["unspents"]:
        need(isinstance(u,dict) and u.get("scriptPubKey")==script and hash64(u.get("txid")) and type(u.get("vout")) is int and 0<=u["vout"]<=0xffffffff,"Invalid scanned output.")
        key=(u["txid"],u["vout"]);need(key not in seen,"Duplicate scanned output.");seen.add(key);total+=sat(u.get("amount"))
    need(total<=MAX_SAT and total==sat(r.get("total_amount")),"Scan amount mismatch.")
    need(call("getbestblockhash")==i["bestblockhash"],"Mainnet tip changed during scan; no balance reported.")
    return {"chain":"main","mainnet_spending":False,"address":a,"height":i["blocks"],"bestblock":i["bestblockhash"],"utxo_count":len(seen),"confirmed_sat":total}
def dispatch(path,data,call=None):
    call=rpc if call is None else call
    if path=="/api/mainnet-status":
        need(type(data) is dict and not data,"Expected empty query.")
        return status(call)
    if path=="/api/mainnet-watch":return watch(data,call)
    raise ReadOnlyError("Unknown mainnet read-only endpoint.")
