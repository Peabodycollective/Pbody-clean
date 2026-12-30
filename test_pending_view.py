"""Mocked Core regression tests for Stage 2A; never broadcasts."""
from types import SimpleNamespace
from unittest.mock import patch
import pending_view as view
import payment_journal as journal
import pbody as c
T='a'*64; X='1'*64; Y='2'*64; A='3'*64; B='4'*64
S='0014'+'a'*40; C='0014'+'b'*40; OTHER='0014'+'c'*40
height=22925
info={"blocks":height,"bestblockhash":T}
def u(tx,n,s,v,coin=False,h=height):
    return {"txid":tx,"vout":n,"amount":v,"scriptPubKey":s,"coinbase":coin,"height":h}
def tx(t,ins,outs):
    return {"txid":t,"vin":[{"txid":p,"vout":n} for p,n in ins],
        "vout":[{"n":n,"value":v,"scriptPubKey":{"hex":s}} for n,(s,v) in enumerate(outs)]}
class Core:
    APIError=c.APIError
    exact=staticmethod(c.exact);hash64=staticmethod(c.hash64);satoshis=staticmethod(c.satoshis)
    def account_xpub(self,k):return k
    def public_range(self,k):return [],{S:(0,0),C:(1,0)}
    def __init__(self):
        self.coins=[u(X,0,S,10),u(Y,0,S,0.01)]
        self.pool={};self.seq=10;self.last_seq=None;self.tip=T;self.held=set()
    def rpc(self,m,*a,**kw):
        if m=="getmempoolinfo":return {"loaded":True}
        if m=="getrawmempool":
            if self.last_seq is not None:
                seq=self.last_seq;self.last_seq=None
            else:seq=self.seq
            return {"txids":list(self.pool),"mempool_sequence":seq}
        if m=="getrawtransaction":return self.pool[a[0]]
        if m=="scantxoutset":return {"success":True,"height":height,"bestblock":T,"unspents":self.coins}
        if m=="getbestblockhash":return self.tip
        raise AssertionError(m)
    def read(self):
        with patch.object(journal,"wallet",return_value="test"),patch.object(journal,"reserved",return_value=self.held):
            return view.snapshot(self,{"xpub":"test"},info)
def check(c,avail,receipt,change,total,reserved=0,mining=0):
    r=c.read()
    assert [r[k] for k in ("available_sat","receipt_sat","change_sat","total_sat","reserved_sat","mining_sat")]==[round(n*1e8) for n in (avail,receipt,change,total,reserved,mining)],r
    return r
def reject(core):
    try:core.read()
    except c.APIError:return
    raise AssertionError("Incoherent or oversized snapshot accepted")
core=Core();check(core,10.01,0,0,10.01)
core.pool[A]=tx(A,[(X,0)],[(OTHER,2),(C,7.99999)])
core.held={(X,0)}
r=check(core,.01,0,7.99999,8.00999)
assert r["rows"]==[{"txid":A,"received_sat":799999000,"spent_sat":1000000000,"net_sat":-200001000,"fee_sat":1000}]
# Parent's change is consumed by a child: only child output remains in balance.
core.pool[B]=tx(B,[(A,1)],[(OTHER,1),(C,6.99998)])
check(core,.01,0,6.99998,7.00998)
# Drop both: reserved input still not spendable until explicit reconciliation.
core.pool={};check(core,.01,0,0,10.01,reserved=10)
# Independent incoming transaction detected without relying on submission journal.
core.pool[B]=tx(B,[('5'*64,0)],[(S,5),(OTHER,2)])
check(core,.01,5,0,15.01,reserved=10)
assert core.read()["rows"][0]["fee_sat"] is None
# Confirm original payment and incoming receipt; previously pending change is confirmed.
core.coins=[u(A,1,C,7.99999),u(Y,0,S,.01),u(B,0,S,5)]
core.pool={};check(core,13.00999,0,0,13.00999)
# Coinbase displayed separately, never spendable here.
core.coins.append(u('6'*64,0,S,2,True,height-98));check(core,13.00999,0,0,15.00999,mining=2)
core.coins[-1]=u('6'*64,0,S,2,True,height-99);check(core,15.00999,0,0,15.00999)
# Reorganization back below maturity must immediately exclude reward.
core.coins[-1]=u('6'*64,0,S,2,True,height-98);check(core,13.00999,0,0,15.00999,mining=2)
core.tip='b'*64;reject(core);core.tip=T
core.last_seq=9;reject(core)
core.pool={f'{i:064x}':None for i in range(view.MAX_POOL+1)};reject(core)
core.pool={A:tx(A,[(X,0)],[(C,1)]),B:tx(B,[(X,0)],[(C,1)])};reject(core)
print("PASS: confirmed and pending accounting; outgoing change, fees, chained mempool outputs, incoming, dropped/held inputs, confirmation, coinbase maturity boundary and rollback, tip/sequence changes and bounded snapshots.")
