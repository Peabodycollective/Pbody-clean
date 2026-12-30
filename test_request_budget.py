"""Bound each request's cumulative RPC work and protect production journal state."""
import tempfile
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import pbody as c
import payment_journal as j

def reject(fn):
    try:fn()
    except c.APIError:return
    raise AssertionError("Unsafe operation accepted")

with patch.object(c.time,"monotonic",return_value=100.0),patch.object(c.subprocess,"run",return_value=SimpleNamespace(stdout='"ok"')) as run:
    c.RPC_CONTEXT.deadline=102.5
    assert c.rpc("getblockchaininfo")=="ok"
    assert run.call_args.kwargs["timeout"]==2.5
    assert "-rpcclienttimeout=2" in run.call_args.args[0]
    c.RPC_CONTEXT.deadline=100.0
    reject(lambda:c.rpc("getblockchaininfo"))
    assert run.call_count==1
    del c.RPC_CONTEXT.deadline

with tempfile.TemporaryDirectory() as tmp,patch.object(j,"DIR",Path(tmp)/"journal"):
    with patch.object(j,"REQUIRE_EXISTING",True):
        reject(lambda:j.db(c))
        assert not j.DIR.exists()
    j.initialize(c)
    reject(lambda:j.initialize(c))
    with patch.object(j,"REQUIRE_EXISTING",True):
        d=j.db(c)
        with d:d.execute("DROP TABLE change_allocations")
        d.close()
        reject(lambda:j.db(c))
        (j.DIR/"journal.sqlite3").unlink()
        reject(lambda:j.db(c))
        assert not (j.DIR/"journal.sqlite3").exists()
    reject(lambda:j.initialize(c))
with tempfile.TemporaryDirectory() as tmp,patch.object(j,"DIR",Path(tmp)/"journal"):
    j.DIR.mkdir(mode=0o700)
    old=j.DIR/"journal.sqlite3"
    import sqlite3
    d=sqlite3.connect(old);old.chmod(0o600)
    with d:
        d.execute("CREATE TABLE transactions(wallet TEXT NOT NULL, txid TEXT PRIMARY KEY, inputs TEXT NOT NULL, created INTEGER NOT NULL, state TEXT NOT NULL, height INTEGER, block TEXT)")
        d.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?,?)",("w","t","[]",1,"pending",None,None))
    d.close()
    with patch.object(j,"REQUIRE_EXISTING",True):
        d=j.db(c)
        assert d.execute("PRAGMA user_version").fetchone()==(1,)
        assert d.execute("SELECT state FROM transactions").fetchone()==("pending",)
        d.close()
print("PASS: cumulative RPC deadline and explicit journal initialization; missing production state is never silently recreated.")
