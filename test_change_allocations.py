"""Offline change allocation persistence, concurrency, exhaustion and binding."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import payment_journal as j
import pbody as c

class Core:
    APIError=c.APIError
    RANGE_END=c.RANGE_END
    exact=staticmethod(c.exact)
    account_xpub=staticmethod(lambda k:k)
    address=staticmethod(lambda k:k)
    witness_script=staticmethod(lambda k:k)
    public_range=staticmethod(lambda k:([],{f"0014{i:040x}":(1,i) for i in range(1000)}))

core=Core()
def alloc(w,recipient="external"):
    return j.allocate_change(core,{"xpub":w,"recipient":recipient})["index"]
def reject(fn):
    try:fn()
    except c.APIError:return
    raise AssertionError("Unsafe allocation accepted")

with TemporaryDirectory() as tmp,patch.object(j,"DIR",Path(tmp)/"journal"):
    assert alloc("A")==1
    # Concurrent devices (separate connections) cannot allocate the same index.
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sorted(pool.map(lambda _:alloc("A"),range(12)))==list(range(2,14))
    assert alloc("B")==1
    # Reopening SQLite and a new Core adapter preserve the high-water mark.
    core=Core()
    assert alloc("A")==14
    w=j.wallet(core,"A");other=j.wallet(core,"B")
    tx="1"*64
    d=j.db(core)
    try:
        with d:
            d.execute("BEGIN IMMEDIATE")
            reject(lambda:j.change_binding(core,d,w,14,tx,True))
            j.change_binding(core,d,w,14,tx,False)
            j.change_binding(core,d,w,14,tx,True)
            reject(lambda:j.change_binding(core,d,w,14,"2"*64,False))
            reject(lambda:j.change_binding(core,d,other,14,tx,True))
            reject(lambda:j.change_binding(core,d,w,0,tx,False))
    finally:d.close()
    # Existing observed funds retire their indices; a recipient matching the
    # next local change address is skipped. Unbound observed indices retired.
    j.note_change_seen(core,"A",[21,13])
    assert alloc("A","0014"+f"{22:040x}")==23
    d=j.db(core)
    try:
        assert d.execute("SELECT txid FROM change_allocations WHERE wallet=? AND idx=13",(w,)).fetchone()==("observed",)
    finally:d.close()
    j.note_change_seen(core,"A",[999])
    reject(lambda:alloc("A"))
    assert alloc("B")==2
print("PASS: atomic per-account change allocations, concurrent devices, persistent high-water, binding, observed outputs, recipient collision and exhaustion.")
