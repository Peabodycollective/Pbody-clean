#!/usr/bin/env python3
"""Pbody mainnet-only local wallet API. Python standard library; no private wallet keys."""
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
import threading
from public_boundary import Boundary, DOMAIN, LOCAL, WALLET_ROUTES, COST, HEX, proof_digest, verify_proof, verify_chat_frame
from pathlib import Path
from decimal import Decimal
import mainnet_readonly
import json, re, secrets, subprocess, sys, socket, sqlite3, os, stat, time, hashlib
from functools import lru_cache
from chain_policy import CHAIN, deployment_state, MAX_SCAN_OUTPUTS, eligible_output

HOST, PORT = "127.0.0.1", 8788
ORIGIN = os.environ.get("PBODY_ORIGIN", LOCAL)
BOUNDARY = Boundary(ORIGIN)
HOST_HEADER = ORIGIN.split("://",1)[1]
WORK = threading.Lock()
# Whole-request RPC budget; individual calls cannot each consume 50 seconds.
# A recorded broadcast whose RPC times out remains reserved for reconciliation.
RPC_BUDGET_SECONDS = 45
RPC_CONTEXT = threading.local()

def rpc_remaining():
    deadline=getattr(RPC_CONTEXT,"deadline",None)
    if deadline is None:return 50.0
    remaining=deadline-time.monotonic()
    if remaining<=0:raise APIError("Node work deadline reached; refresh, reconcile payments before retrying.")
    return min(50.0,remaining)
CLI = Path.home() / "pcoin/build/bin/bitcoin-cli"
DATA = Path.home() / "pcoin-data"
PAGE = Path(__file__).with_name("Pbody-Wallet-1.0.html")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
ADDR = re.compile(r"pc1q[023456789acdefghjklmnpqrstuvwxyz]{38}\Z")

class APIError(Exception): pass

def unique_object(pairs):
    out={}
    for key,value in pairs:
        if key in out: raise ValueError("Duplicate JSON field")
        out[key]=value
    return out

def reject_constant(value):
    raise ValueError("Non-finite JSON number")

def strict_json(raw):
    return json.loads(raw,object_pairs_hook=unique_object,parse_constant=reject_constant)

def satoshis(value):
    if type(value) not in (int,float,Decimal):
        raise APIError("Invalid node amount.")
    n=Decimal(str(value))*100000000
    if not n.is_finite() or n!=n.to_integral_value() or n<0 or n>21000000*100000000:
        raise APIError("Invalid node amount.")
    return int(n)


def rpc(method, *args, plain=False):
    if method not in {"getblockchaininfo","getblockhash","getnetworkinfo","getdeploymentinfo","getbestblockhash","validateaddress","getdescriptorinfo","deriveaddresses","scantxoutset","gettxout","getblock","getrawmempool","getmempoolinfo","getrawtransaction","decoderawtransaction","testmempoolaccept","sendrawtransaction"}:
        raise APIError("RPC outside mainnet wallet allowlist.")
    remaining=rpc_remaining()
    command = [str(CLI), "-chain=main", "-datadir="+str(DATA), "-rpcconnect=127.0.0.1", "-rpcport=9443", "-rpcclienttimeout="+str(max(1,min(45,int(remaining))))]
    command += [method, *map(str,args)]
    try:
        p = subprocess.run(command, capture_output=True, text=True, timeout=remaining, check=True)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"RPC {method} failed: {type(e).__name__}", flush=True)
        raise APIError(f"Node call {method} failed; check the mainnet node. Do not automatically retry a payment.") from None
    s = p.stdout.strip()
    if plain: return s
    try: return strict_json(s) if s else None
    except ValueError: raise APIError("Unexpected node response.") from None

def check_chain():
    data = rpc("getblockchaininfo")
    if not isinstance(data,dict) or data.get("chain") != "main":
        raise APIError("Refusing non-PCoin-mainnet node.")
    if rpc("getblockhash",0,plain=True)!=CHAIN["main"]["genesis"]:
        raise APIError("Refusing unknown mainnet genesis; verify installed PCoin node.")
    if data.get("initialblockdownload") is not False or type(data.get("blocks")) is not int or data.get("headers")!=data["blocks"]:
        raise APIError("Mainnet node is not synchronized.")
    return data

def exact(data, keys):
    if not isinstance(data, dict) or set(data) != set(keys):
        raise APIError("Unexpected request fields.")
def hash64(s):
    if not isinstance(s,str) or not HEX64.fullmatch(s): raise APIError("Invalid transaction or block hash.")
    return s
def address(a):
    if not isinstance(a,str) or not ADDR.fullmatch(a): raise APIError("Only mainnet pc1q addresses are accepted.")
    v = rpc("validateaddress",a)
    if v.get("isvalid") is not True or v.get("scriptPubKey")!=witness_script(a):
        raise APIError("Invalid PCoin mainnet P2WPKH address.")
    return a

# Only account-level mainnet public extended keys; never private keys or arbitrary descriptors.
RANGE_END=999
BASE58="123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
BECH32="qpzry9x8gf2tvdw0s3jn54khce6mua7l"
def account_xpub(key):
    if not isinstance(key,str) or not re.fullmatch(r"xpub[1-9A-HJ-NP-Za-km-z]{107}",key):
        raise APIError("Expected a mainnet account public key.")
    value=0
    for c in key: value=value*58+BASE58.index(c)
    raw=value.to_bytes((value.bit_length()+7)//8,"big")
    if len(raw)!=82 or hashlib.sha256(hashlib.sha256(raw[:-4]).digest()).digest()[:4]!=raw[-4:]:
        raise APIError("Invalid extended public key checksum.")
    if raw[:4]!=bytes.fromhex("0488b21e") or raw[4]!=3 or raw[9:13]!=bytes.fromhex("80000000") or raw[45] not in (2,3):
        raise APIError("Expected a mainnet account-0 public key at depth three.")
    return key

def witness_script(addr):
    if not isinstance(addr,str) or not ADDR.fullmatch(addr):
        raise APIError("Node returned invalid mainnet address.")
    words=[BECH32.index(c) for c in addr[3:]]
    # Bitcoin/PCoin witness-v0 uses Bech32 (not Bech32m).
    chk=1
    for w in [ord(c)>>5 for c in "pc"]+[0]+[ord(c)&31 for c in "pc"]+words:
        top=chk>>25;chk=((chk&0x1ffffff)<<5)^w
        for i,g in enumerate((0x3b6a57b2,0x26508e6d,0x1ea119fa,0x3d4233dd,0x2a1462b3)):
            if (top>>i)&1:chk^=g
    if chk!=1 or words[0]!=0:raise APIError("Invalid node address checksum.")
    acc=bits=0;out=bytearray()
    for w in words[1:-6]:
        acc=(acc<<5)|w;bits+=5
        if bits>=8:bits-=8;out.append((acc>>bits)&255)
    if len(out)!=20 or bits!=0:raise APIError("Invalid witness program.")
    return "0014"+out.hex()

@lru_cache(maxsize=4)
def public_range(xpub):
    # Only public keys/metadata are cached, in RAM for up to four accounts.
    descriptors=[]; paths={}
    for branch in (0,1):
        body=f"wpkh({xpub}/{branch}/*)"
        info=rpc("getdescriptorinfo",body)
        desc=info.get("descriptor","") if isinstance(info,dict) else ""
        if (not isinstance(desc,str) or not desc.startswith(body+"#") or len(desc)!=len(body)+9 or
            info.get("isrange") is not True or info.get("hasprivatekeys") is not False):
            raise APIError("Node did not recognize expected public ranged descriptor.")
        adds=rpc("deriveaddresses",desc,json.dumps([0,RANGE_END]))
        if not isinstance(adds,list) or len(adds)!=RANGE_END+1:
            raise APIError("Node returned incomplete recovery range.")
        for index,addr in enumerate(adds):
            script=witness_script(addr)
            if script in paths:raise APIError("Duplicate script in derived recovery range.")
            paths[script]=(branch,index)
        descriptors.append({"desc":desc,"range":[0,RANGE_END]})
    return descriptors,paths

def mempool_sequence():
    r=rpc("getrawmempool","false","true")
    if not isinstance(r,dict) or type(r.get("mempool_sequence")) is not int or r["mempool_sequence"]<0 or not isinstance(r.get("txids"),list):
        raise APIError("Node lacks coherent mempool sequence; refresh.")
    return r["mempool_sequence"]

def scan(data):
    exact(data,["xpub"])
    descriptors,paths=public_range(account_xpub(data["xpub"]))
    sequence=mempool_sequence()
    result=rpc("scantxoutset","start",json.dumps(descriptors,separators=(",",":")))
    if not isinstance(result,dict) or result.get("success") is not True or not isinstance(result.get("unspents"),list) or len(result["unspents"])>MAX_SCAN_OUTPUTS:
        raise APIError("Scan failed or exceeds the 500-output operational limit.")
    tip=hash64(result.get("bestblock"));height=result.get("height")
    if type(height) is not int or height<1:raise APIError("Invalid scan height.")
    unspents=[];seen=set();change_seen=set();total=0
    for u in result["unspents"]:
        if not isinstance(u,dict):raise APIError("Invalid scan output.")
        n=u.get("vout");h=u.get("height");coinbase=u.get("coinbase")
        t=hash64(u.get("txid"))
        if type(n) is not int or not 0<=n<=0xffffffff or type(h) is not int or not 1<=h<=height or type(coinbase) is not bool or (t,n) in seen:
            raise APIError("Invalid or duplicate node output.")
        seen.add((t,n))
        path=paths.get(u.get("scriptPubKey"))
        if path is None:raise APIError("Scan returned script outside recovery range.")
        if path[0]==1:change_seen.add(path[1])
        value=satoshis(u.get("amount"));total+=value
        if value<=0 or total>2100000000000000:raise APIError("Invalid scan value.")
        # Check actual node UTXO and mempool status before exposing an input.
        live=rpc("gettxout",t,n,"true")
        if live is None:continue
        if not isinstance(live,dict) or live.get("bestblock")!=tip:raise APIError("Chain tip changed; refresh the balance.")
        conf=live.get("confirmations")
        if type(conf) is not int or conf!=height-h+1 or type(live.get("coinbase")) is not bool or live.get("coinbase")!=coinbase or live.get("scriptPubKey",{}).get("hex")!=u.get("scriptPubKey") or satoshis(live.get("value"))!=value:
            raise APIError("UTXO scan disagrees with the live node.")
        if not eligible_output(coinbase,conf):continue
        unspents.append({**{k:u[k] for k in ("txid","vout","scriptPubKey","amount","coinbase","height")},"branch":path[0],"index":path[1]})
    if rpc("getbestblockhash",plain=True)!=tip or mempool_sequence()!=sequence or rpc("getbestblockhash",plain=True)!=tip:raise APIError("Chain or mempool changed; refresh the balance.")
    payment_journal.note_change_seen(sys.modules[__name__],data["xpub"],change_seen)
    return {"success":True,"height":height,"bestblock":tip,"range_end":RANGE_END,"unspents":unspents}

def history(data, info):
    exact(data,["xpub","before","anchor"])
    _,scripts=public_range(account_xpub(data["xpub"]))
    return history_scripts(scripts,data,info)

def history_scripts(scripts,data,info):
    tip=hash64(info["bestblockhash"])
    before=data["before"]
    if before is None:
        if data["anchor"] is not None: raise APIError("Invalid history anchor.")
        start=info["blocks"]
    else:
        if type(before) is not int or not 0<=before<info["blocks"] or data["anchor"]!=tip:
            raise APIError("Chain changed or invalid page. Refresh recent history.")
        start=before
    h=hash64(rpc("getblockhash",start,plain=True))
    stop=max(0,start-19)
    rows=[]
    def value(x):
        n=Decimal(str(x))*100000000
        if not n.is_finite() or n!=n.to_integral_value() or n<0 or n>21000000*100000000:
            raise APIError("Invalid transaction amount from node.")
        return int(n)
    for height in range(start,stop-1,-1):
        block=rpc("getblock",h,3)
        if block.get("hash")!=h or block.get("height")!=height or block.get("confirmations",0)<1:
            raise APIError("Chain changed during history scan.")
        for tx in reversed(block["tx"]):
            received=spent=0
            for v in tx["vout"]:
                if v.get("scriptPubKey",{}).get("hex") in scripts: received+=value(v["value"])
            for v in tx["vin"]:
                if "coinbase" in v: continue
                prev=v.get("prevout")
                if not isinstance(prev,dict): raise APIError("Node lacks input history data for this page.")
                if prev.get("scriptPubKey",{}).get("hex") in scripts: spent+=value(prev["value"])
            if received or spent:
                rows.append({"txid":hash64(tx["txid"]),"height":height,"time":block["time"],
                             "received_sat":str(received),"spent_sat":str(spent),"net_sat":str(received-spent),
                             "confirmations":info["blocks"]-height+1})
                if len(rows)>200: raise APIError("History page exceeds lab limit.")
        if height>stop: h=hash64(block["previousblockhash"])
    if rpc("getbestblockhash",plain=True)!=tip: raise APIError("Chain changed during history scan. Refresh.")
    return {"anchor":tip,"from_height":stop,"to_height":start,"next_before":stop-1 if stop>0 else None,"items":rows}

# Opaque directional mailbox relay. No private keys or plaintext accepted.
# Capability IDs are revealed to this trusted local relay; metadata not hidden.
RELAY_DIR = Path.home() / ".local/share/pbody-mainnet-relay"
RELAY_TTL = 7*86400
RELAY_PER_BOX = 100
RELAY_MAX = 2000
RELAY_PER_SENDER = 100
RELAY_PER_SENDER_HOUR = 30

def relay_hex(x,n=None,maxlen=None):
    if not isinstance(x,str) or (n is not None and len(x)!=n) or (maxlen is not None and not 32<=len(x)<=maxlen) or len(x)%2 or not re.fullmatch(r"[0-9a-f]+",x):
        raise APIError("Invalid mailbox frame.")
    return x

def relay(path,data):
    if path=="/api/chat-send":
        if not verify_chat_frame(data):raise APIError("Signed message frame required.")
        box,mid,iv,cipher,sender,sig=(data[k] for k in ("box","id","iv","cipher","sender","signature"))
    else:
        exact(data,["box","sender"]); box=relay_hex(data["box"],64)
        sender=relay_hex(data["sender"],66)
        if sender[:2] not in ("02","03"):raise APIError("Invalid messaging identity.")
    RELAY_DIR.mkdir(mode=0o700,parents=True,exist_ok=True)
    if RELAY_DIR.is_symlink() or RELAY_DIR.stat().st_uid!=os.getuid() or RELAY_DIR.stat().st_mode&0o077:
        raise APIError("Relay directory must be private and owned by the service user.")
    db=RELAY_DIR/"mailboxes.sqlite3"
    try: fd=os.open(db,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    except OSError: raise APIError("Cannot open private relay database safely.") from None
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077: raise APIError("Unsafe relay database permissions.")
    finally: os.close(fd)
    now=int(time.time())
    conn=sqlite3.connect(db,timeout=5)
    try:
        with conn:
            conn.execute("CREATE TABLE IF NOT EXISTS messages(seq INTEGER PRIMARY KEY AUTOINCREMENT,box TEXT NOT NULL,id TEXT NOT NULL,iv TEXT NOT NULL,cipher TEXT NOT NULL,stored INTEGER NOT NULL,UNIQUE(box,id))")
            cols={r[1] for r in conn.execute("PRAGMA table_info(messages)")}
            if "sender" not in cols:conn.execute("ALTER TABLE messages ADD COLUMN sender TEXT")
            if "signature" not in cols:conn.execute("ALTER TABLE messages ADD COLUMN signature TEXT")
            conn.execute("CREATE INDEX IF NOT EXISTS messages_box ON messages(box,seq)")
            conn.execute("CREATE INDEX IF NOT EXISTS messages_stored ON messages(stored)")
            conn.execute("CREATE INDEX IF NOT EXISTS messages_sender ON messages(sender,stored)")
            conn.execute("DELETE FROM messages WHERE stored<=?",(now-RELAY_TTL,))
            if path=="/api/chat-send":
                previous=conn.execute("SELECT iv,cipher,sender,signature FROM messages WHERE box=? AND id=?",(box,mid)).fetchone()
                if previous:
                    if previous!=(iv,cipher,sender,sig): raise APIError("Message ID conflict.")
                    return {"accepted":True,"id":mid}
                # Legacy unsigned frames are retained until expiry but never returned as signed.
                # Only the authenticated sender can affect their own quota; no mailbox eviction
                # by a different sender. Reject on limits rather than delete someone else's data.
                if conn.execute("SELECT COUNT(*) FROM messages WHERE sender=? AND stored>?",(sender,now-3600)).fetchone()[0]>=RELAY_PER_SENDER_HOUR:
                    raise APIError("Messaging identity hourly limit reached.")
                if conn.execute("SELECT COUNT(*) FROM messages WHERE sender=?",(sender,)).fetchone()[0]>=RELAY_PER_SENDER:
                    raise APIError("Messaging identity storage limit reached; wait for expiry.")
                if conn.execute("SELECT COUNT(*) FROM messages WHERE box=? AND sender=?",(box,sender)).fetchone()[0]>=RELAY_PER_BOX:
                    raise APIError("Mailbox capacity reached; wait for expiry.")
                if conn.execute("SELECT COUNT(*) FROM messages WHERE sender IS NOT NULL AND signature IS NOT NULL").fetchone()[0]>=RELAY_MAX:
                    raise APIError("Relay full; retry after older messages expire.")
                conn.execute("INSERT INTO messages(box,id,iv,cipher,stored,sender,signature) VALUES(?,?,?,?,?,?,?)",(box,mid,iv,cipher,now,sender,sig))
                return {"accepted":True,"id":mid}
            rows=conn.execute("SELECT seq,id,iv,cipher,stored,sender,signature FROM messages WHERE box=? AND sender=? AND signature IS NOT NULL ORDER BY seq DESC LIMIT ?",(box,sender,RELAY_PER_BOX)).fetchall()
            return {"rows":[dict(zip(("seq","id","iv","cipher","stored","sender","signature"),r)) for r in reversed(rows)]}
    finally: conn.close()


import payment_journal
import pending_view

def dispatch(path,data):
    info=check_chain()
    if path in {"/api/chat-send","/api/chat-pull"}:return relay(path,data)
    if path=="/api/status":
        exact(data,[])
        try:pq=deployment_state("main",info,rpc("getdeploymentinfo",hash64(info["bestblockhash"])))
        except APIError:pq={"state":"unknown","activation":24000,"reason":"Deployment RPC unavailable."}
        return {"chain":"main","height":info["blocks"],"genesis_verified":True,"pq":pq,"mainnet_spending":True,"pq_spending":False}
    if path=="/api/pending-view":return pending_view.snapshot(sys.modules[__name__],data,info)
    if path=="/api/scan":return payment_journal.filter_scan(sys.modules[__name__],data,scan(data),info)
    if path=="/api/history":return history(data,info)
    if path in {"/api/check","/api/broadcast","/api/pending","/api/release-pending","/api/change-allocate"}:
        return payment_journal.dispatch(sys.modules[__name__],path,data,info)
    raise APIError("Unknown endpoint.")

ROUTES={"/api/change-allocate","/api/pending-view","/api/status","/api/scan","/api/history","/api/check","/api/broadcast","/api/pending","/api/release-pending","/api/chat-send","/api/chat-pull"}

assert ROUTES == WALLET_ROUTES | {"/api/status","/api/chat-send","/api/chat-pull"}, "Classify every public route before use"

class BoundedServer(ThreadingMixIn, HTTPServer):
    daemon_threads=True
    request_queue_size=32
    slots=threading.BoundedSemaphore(12)
    def process_request(self, request, client_address):
        if not self.slots.acquire(False):
            self.shutdown_request(request)
            return
        try:super().process_request(request,client_address)
        except BaseException:
            self.slots.release();raise
    def process_request_thread(self, request, client_address):
        try:super().process_request_thread(request,client_address)
        finally:self.slots.release()

class Handler(BaseHTTPRequestHandler):
    server_version="PbodyMainnet/1.1-preview"
    sys_version=""
    def setup(self):
        super().setup(); self.connection.settimeout(15)
    def log_message(self, fmt, *args):
        # Do not log request bodies, addresses, tokens, or arbitrary paths.
        pass
    def reply(self,status,body,typ="application/json; charset=utf-8",cookie=None):
        if isinstance(body,dict): body=json.dumps(body,separators=(",",":")).encode()
        self.send_response(status)
        for k,v in [("Content-Type",typ),("Content-Length",str(len(body))),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff"),("X-Frame-Options","DENY"),("Referrer-Policy","no-referrer"),("Cross-Origin-Resource-Policy","same-origin"),("Connection","close")]:
            self.send_header(k,v)
        if cookie:self.send_header("Set-Cookie",cookie)
        if status in (429,503):self.send_header("Retry-After","5")
        self.end_headers()
        self.wfile.write(body)
    def valid_host(self):
        return self.headers.get_all("Host")==[HOST_HEADER] and BOUNDARY.client_ip(self.headers,self.client_address[0]) is not None
    def do_GET(self):
        if not self.valid_host(): return self.reply(403,{"error":"Forbidden host."})
        if self.path!="/": return self.reply(404,{"error":"Not found."})
        ip=BOUNDARY.client_ip(self.headers,self.client_address[0])
        if not BOUNDARY.admit(ip,1):return self.reply(429,{"error":"Request limit reached."})
        session=BOUNDARY.page(self.headers,ip)
        if session is None:return self.reply(429,{"error":"Session capacity reached."})
        sid,csrf,new=session
        page=PAGE.read_text(encoding="utf-8").replace("__PBODY_SESSION_TOKEN__",csrf)
        self.reply(200,page.encode(),"text/html; charset=utf-8",BOUNDARY.cookie_header(sid) if new else None)
    def do_POST(self):
        if (not self.valid_host() or self.headers.get_all("Origin")!=[ORIGIN] or
            self.headers.get_all("Sec-Fetch-Site",["same-origin"])!=["same-origin"]):
            return self.reply(403,{"error":"Forbidden origin."})
        session=BOUNDARY.authorize(self.headers)
        if session is None:return self.reply(403,{"error":"Session expired or invalid; reload the wallet."})
        sid,csrf=session
        if self.path not in ROUTES:return self.reply(404,{"error":"Not found."})
        cost=COST.get(self.path,1)
        if not BOUNDARY.admit(BOUNDARY.client_ip(self.headers,self.client_address[0]),cost):
            return self.reply(429,{"error":"Request limit reached; wait and refresh."})
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:
                raise APIError("JSON requests only.")
            lens=self.headers.get_all("Content-Length")
            if not lens or len(lens)!=1 or not re.fullmatch(r"[0-9]{1,6}",lens[0]): raise APIError("Invalid request length.")
            n=int(lens[0])
            if not 1<=n<=20000: raise APIError("Request too large.")
            raw=self.rfile.read(n)
            if len(raw)!=n: raise APIError("Truncated request.")
            data=strict_json(raw.decode("utf-8"))
            nonce=None
            if self.path in WALLET_ROUTES:
                nonces=self.headers.get_all("X-Pbody-Nonce",[])
                signatures=self.headers.get_all("X-Pbody-Proof",[])
                if (not isinstance(data,dict) or len(nonces)!=1 or len(nonces[0])!=32 or
                    not HEX.fullmatch(nonces[0]) or len(signatures)!=1):
                    return self.reply(403,{"error":"Wallet ownership proof required."})
                nonce=nonces[0]
                try:valid=verify_proof(data.get("xpub"),signatures[0],proof_digest(ORIGIN,csrf,self.path,nonce,raw),account_xpub)
                except APIError:valid=False
                if not valid:return self.reply(403,{"error":"Wallet ownership proof rejected."})
            if self.path=="/api/chat-send":
                if not verify_chat_frame(data):return self.reply(403,{"error":"Signed message frame required."})
                if not BOUNDARY.admit_chat(BOUNDARY.client_ip(self.headers,self.client_address[0])):
                    return self.reply(429,{"error":"Messaging rate limit; wait and retry unchanged message."})
            if not BOUNDARY.consume(sid,nonce,cost,proven=self.path in WALLET_ROUTES or self.path=="/api/chat-send"):
                return self.reply(429,{"error":"Replay or session request limit; refresh if needed."})
            if not WORK.acquire(False):
                return self.reply(503,{"error":"Node busy. Refresh before retrying; reconcile payments first."})
            try:
                RPC_CONTEXT.deadline=time.monotonic()+RPC_BUDGET_SECONDS
                result=dispatch(self.path,data)
            finally:
                del RPC_CONTEXT.deadline
                WORK.release()
            self.reply(200,result)
        except APIError as e: self.reply(400,{"error":str(e)})
        except (ValueError,UnicodeError,RecursionError): self.reply(400,{"error":"Malformed JSON."})
        except (TimeoutError, BrokenPipeError, ConnectionResetError): pass
        except Exception as e:
            print("Request failed:",type(e).__name__,flush=True)
            self.reply(500,{"error":"Wallet API failure; check server and node, do not retry a payment blindly."})

def main():
    if sys.argv[1:]==["--initialize-journal"]:
        payment_journal.initialize(sys.modules[__name__])
        print("Initialized new private payment journal. Never use this command to replace missing previous state.",flush=True)
        return
    if sys.argv[1:]:sys.exit("Unknown command line option.")
    if not CLI.is_file() or not DATA.is_dir() or not PAGE.is_file():
        sys.exit("Missing PCoin binary, Mainnet data directory or companion HTML.")
    try:
        payment_journal.REQUIRE_EXISTING=True
        d=payment_journal.db(sys.modules[__name__])
        try:
            if d.execute("PRAGMA quick_check").fetchone()!=("ok",):raise APIError("Payment journal integrity check failed.")
        finally:d.close()
        info=check_chain()
        server=BoundedServer((HOST,PORT),Handler)
    except (APIError,OSError,sqlite3.Error) as e: sys.exit(str(e))
    print(f"Pbody 1.1 Preview | Mainnet height {info['blocks']} | {ORIGIN}/",flush=True)
    print("Loopback upstream only; independent sessions and account proofs enabled. No RPC exposed.",flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nPbody API stopped.",flush=True)
    finally: server.server_close()
if __name__=="__main__": main()
