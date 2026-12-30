"""Disposable regression for community review issues; no node, network, or funds."""
import json,sqlite3,tempfile,time
from pathlib import Path
from email.message import Message
from unittest.mock import patch
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec,utils
import pbody as c
from public_boundary import Boundary,DOMAIN,N,MAX_UNUSED,UNUSED_TTL,IDLE_TTL,chat_digest,verify_chat_frame
key=ec.generate_private_key(ec.SECP256K1())
def frame(i,key=key,box="11"*32):
    sender=key.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.CompressedPoint).hex()
    mid=f"{i:032x}";iv="aa"*12;cipher="ab"*32
    r,s=utils.decode_dss_signature(key.sign(chat_digest(box,mid,iv,cipher,sender),ec.ECDSA(utils.Prehashed(hashes.SHA256()))))
    return dict(box=box,id=mid,iv=iv,cipher=cipher,sender=sender,signature=f"{r:064x}{min(s,N-s):064x}")
def reject(f):
    try:f()
    except c.APIError:return
    raise AssertionError("unexpected success")
with tempfile.TemporaryDirectory() as t:
    c.RELAY_DIR=Path(t)/"relay"
    c.RELAY_DIR.mkdir(mode=0o700)
    db=c.RELAY_DIR/"mailboxes.sqlite3"
    db.touch(mode=0o600)
    with sqlite3.connect(db) as d:
        d.execute("CREATE TABLE messages(seq INTEGER PRIMARY KEY AUTOINCREMENT,box TEXT NOT NULL,id TEXT NOT NULL,iv TEXT NOT NULL,cipher TEXT NOT NULL,stored INTEGER NOT NULL,UNIQUE(box,id))")
        d.execute("INSERT INTO messages(box,id,iv,cipher,stored) VALUES(?,?,?,?,?)",("11"*32,"ff"*16,"aa"*12,"ab"*32,int(time.time())))
    f=frame(1)
    assert verify_chat_frame(f)
    assert not verify_chat_frame({**f,"cipher":"ff"*32})
    assert not verify_chat_frame({**f,"signature":"00"*64})
    reject(lambda:c.relay("/api/chat-send",{"box":f["box"],"id":f["id"],"iv":f["iv"],"cipher":f["cipher"]}))
    assert c.relay("/api/chat-send",f)["accepted"]
    assert c.relay("/api/chat-send",f)["accepted"]
    got=c.relay("/api/chat-pull",{"box":f["box"],"sender":f["sender"]})["rows"]
    assert len(got)==1 and got[0]["signature"]==f["signature"]
    other=frame(2,ec.generate_private_key(ec.SECP256K1()))
    assert c.relay("/api/chat-send",other)["accepted"]
    assert len(c.relay("/api/chat-pull",{"box":f["box"],"sender":f["sender"]})["rows"])==1
    with patch.object(c,"RELAY_PER_SENDER_HOUR",1):
        reject(lambda:c.relay("/api/chat-send",frame(2,box="22"*32)))
    with patch.object(c,"RELAY_PER_SENDER",1):
        reject(lambda:c.relay("/api/chat-send",frame(3,box="22"*32)))
    with sqlite3.connect(db) as d:
        assert d.execute("SELECT COUNT(*) FROM messages WHERE sender IS NULL").fetchone()[0]==1
print("PASS: signed relay, tamper/unsigned rejection, idempotent delivery, sender quota, legacy quarantine and sender-scoped retrieval")
b=Boundary(DOMAIN);h=Message()
with patch("public_boundary.time.monotonic",return_value=1000):
    proven=b.page(h,"::1")[0];assert b.consume(proven,"abcd",1,proven=True)
    for i in range(MAX_UNUSED+30): assert b.page(h,f"2001:db8::{i+2:x}")
    assert proven in b.sessions and sum(not s["proven"] for s in b.sessions.values())<=MAX_UNUSED
    visitor=b.page(h,"::2")[0]
    assert b.consume(visitor,None,1)
assert UNUSED_TTL==10*60
# Realistic initial recovery transcription: three minutes must not invalidate the page.
with patch("public_boundary.time.monotonic",return_value=1000+3*60):
    assert b.consume(visitor,None,1)
# Unproven polling does not extend the ten-minute lifetime.
with patch("public_boundary.time.monotonic",return_value=1000+UNUSED_TTL+1):
    assert b.page(h,"::3")
    assert visitor not in b.sessions and proven in b.sessions
with patch("public_boundary.time.monotonic",return_value=1000+IDLE_TTL+1):
    assert b.page(h,"::4")
    assert proven not in b.sessions
print("PASS: unused session capacity, reclaim, unused/idle expiry and proven session preservation")
