"""Browser sessions, wallet request ownership and bounded admission for Pbody.
No custodied signing material. The account key signs only domain-separated API messages.
"""
import hashlib, hmac, ipaddress, re, secrets, threading, time
from http.cookies import SimpleCookie, CookieError
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, utils

DOMAIN = "https://wallet.peabodycollective.com"
LOCAL = "http://127.0.0.1:8788"
SESSION_TTL = 4 * 3600
MAX_SESSIONS = 512
MAX_NONCES = 4096
WALLET_ROUTES = frozenset(("/api/scan", "/api/history", "/api/check", "/api/broadcast",
                          "/api/pending", "/api/release-pending", "/api/pending-view", "/api/change-allocate"))
COST = {"/api/change-allocate": 4, "/api/scan": 5, "/api/pending-view": 5, "/api/history": 8,
        "/api/check": 5, "/api/broadcast": 5, "/api/pending": 4,
        "/api/release-pending": 4, "/api/chat-send": 3, "/api/chat-pull": 2}
HEX = re.compile(r"[0-9a-f]+\Z")
COOKIE = re.compile(r"[A-Za-z0-9_-]{43}\Z")
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

def proof_digest(origin, csrf, path, nonce, raw):
    return hashlib.sha256(("Pbody/API-ownership/v1\n" + origin + "\n" + csrf + "\n" +
                           path + "\n" + nonce + "\n" + hashlib.sha256(raw).hexdigest()).encode("ascii")).digest()

def verify_proof(xpub, signature, digest, validate_xpub):
    try:
        validate_xpub(xpub)
        value = 0
        for char in xpub: value = value * 58 + "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz".index(char)
        raw = value.to_bytes(82, "big")
        key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256K1(), raw[45:78])
        if not isinstance(signature, str) or len(signature) != 128 or not HEX.fullmatch(signature): return False
        r,s = int(signature[:64],16),int(signature[64:],16)
        if not (0 < r < N and 0 < s <= N//2): return False
        key.verify(utils.encode_dss_signature(r,s),digest,ec.ECDSA(utils.Prehashed(hashes.SHA256())))
        return True
    except (InvalidSignature, ValueError, TypeError, OverflowError): return False

class Boundary:
    def __init__(self, origin):
        if origin not in (LOCAL,DOMAIN): raise ValueError("Unsupported wallet origin")
        self.origin=origin
        self.public=origin==DOMAIN
        self.cookie="__Host-pbody" if self.public else "pbody_local"
        self.lock=threading.Lock()
        self.sessions={}
        self.ips={}
        self.global_bucket=[180.,time.monotonic()]
    def cookie_id(self, headers):
        h=headers.get_all("Cookie",[])
        if len(h)!=1 or len(h[0])>4096:return None
        # Reject ambiguous duplicate cookies rather than accepting attacker-supplied order.
        if len(re.findall(r"(?:^|;\s*)"+re.escape(self.cookie)+r"=",h[0]))!=1:return None
        try:
            c=SimpleCookie(h[0]);v=c[self.cookie].value
            return v if COOKIE.fullmatch(v) else None
        except (CookieError,KeyError):return None
    def cookie_header(self, sid):
        return f"{self.cookie}={sid}; Path=/; HttpOnly; SameSite=Strict; Max-Age={SESSION_TTL}" + ("; Secure" if self.public else "")
    def client_ip(self, headers, peer):
        if peer!="127.0.0.1":return None
        if not self.public:return peer
        # Caddy overwrites this header, and the upstream socket is loopback only.
        vals=headers.get_all("X-Pbody-Client-IP",[])
        if len(vals)!=1:return None
        try:return str(ipaddress.ip_address(vals[0]))
        except ValueError:return None
    def _prune(self, now):
        for sid in list(self.sessions):
            if self.sessions[sid]["expires"]<=now:del self.sessions[sid]
        for ip in list(self.ips):
            if now-self.ips[ip][1]>600:del self.ips[ip]
    @staticmethod
    def _take(bucket, now, cap, per_second, cost):
        bucket[0]=min(cap,bucket[0]+(now-bucket[1])*per_second);bucket[1]=now
        if bucket[0]<cost:return False
        bucket[0]-=cost;return True
    def admit(self, ip, cost):
        now=time.monotonic()
        with self.lock:
            self._prune(now)
            if ip not in self.ips:
                if len(self.ips)>=2048:return False
                self.ips[ip]=[100.,now]
            return self._take(self.ips[ip],now,100.,3.,cost) and self._take(self.global_bucket,now,180.,6.,cost)
    def page(self, headers, ip):
        now=time.monotonic()
        with self.lock:
            self._prune(now)
            sid=self.cookie_id(headers)
            if sid in self.sessions:return sid,self.sessions[sid]["csrf"],False
            if len(self.sessions)>=MAX_SESSIONS or sum(s["ip"]==ip for s in self.sessions.values())>=24:return None
            sid=secrets.token_urlsafe(32)
            csrf=secrets.token_urlsafe(32)
            self.sessions[sid]={"csrf":csrf,"expires":now+SESSION_TTL,"ip":ip,"nonces":set(),"bucket":[60.,now]}
            return sid,csrf,True
    def authorize(self, headers):
        now=time.monotonic()
        with self.lock:
            sid=self.cookie_id(headers)
            s=self.sessions.get(sid)
            tokens=headers.get_all("X-Pbody-Token",[])
            if not s or s["expires"]<=now or len(tokens)!=1 or not COOKIE.fullmatch(tokens[0]) or not hmac.compare_digest(tokens[0],s["csrf"]):return None
            return sid,s["csrf"]
    def consume(self, sid, nonce, cost):
        now=time.monotonic()
        with self.lock:
            s=self.sessions.get(sid)
            if not s or s["expires"]<=now:return False
            if nonce is not None and (nonce in s["nonces"] or len(s["nonces"])>=MAX_NONCES):return False
            if not self._take(s["bucket"],now,60.,2.,cost):return False
            if nonce is not None:s["nonces"].add(nonce)
            return True
