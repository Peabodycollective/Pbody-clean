"""Offline regression: a chain reorganization must not silently unreserve funds."""
import json,tempfile
from pathlib import Path
from unittest.mock import patch
import payment_journal as j
import pbody as c

W='wallet-a'; OTHER='wallet-b'; TX='1'*64; INPUT='2'*64
ORIGINAL='a'*64; NEW='b'*64; HEAD='c'*64
class Core:
    APIError=c.APIError
    hash64=staticmethod(c.hash64)
    def __init__(self):
        self.height=100;self.tip=HEAD;self.blocks={**{h:f'{h+1000:064x}' for h in range(99)},99:ORIGINAL,100:HEAD};self.pool=[]
        self.inputs_live=True;self.confirmed_out=False
        self.unstable=False
    def info(self):return {'blocks':self.height,'bestblockhash':self.tip}
    def rpc(self,m,*a,**kw):
        if m=='getbestblockhash':return 'f'*64 if self.unstable else self.tip
        if m=='getblockhash':return self.blocks[a[0]]
        if m=='getrawmempool':return self.pool[:]
        if m=='gettxout':
            if (a[0],a[1])==(TX,0) and self.confirmed_out:
                return {'bestblock':self.tip,'confirmations':1}
            if (a[0],a[1])==(INPUT,0) and self.inputs_live:
                return {'bestblock':self.tip,'confirmations':2}
            return None
        if m=='getblock':
            h=next(k for k,v in self.blocks.items() if v==a[0])
            return {'hash':a[0],'height':h,'tx':[],'previousblockhash':self.blocks.get(h-1,'e'*64)}
        raise AssertionError(m)

def put(core,w,t,point,height,block):
    d=j.db(core)
    try:
        with d:d.execute('INSERT INTO transactions VALUES(?,?,?,?,?,?,?)',
            (w,t,json.dumps([point]),1,'confirmed',height,block))
    finally:d.close()

def reject(f):
    try:f()
    except c.APIError:return
    raise AssertionError('Incoherent chain accepted')

with tempfile.TemporaryDirectory() as tmp,patch.object(j,'DIR',Path(tmp)/'journal'):
    core=Core()
    put(core,W,TX,[INPUT,0],99,ORIGINAL)
    put(core,OTHER,'3'*64,['4'*64,0],99,ORIGINAL)
    assert j.statuses(core,W,core.info())==[], 'Active-chain history must not appear as pending.'
    assert j.reserved(core,W,core.info())==set()
    core.blocks[99]=NEW;core.blocks[100]='d'*64;core.tip=core.blocks[100];core.pool=[TX]
    assert j.reserved(core,W,core.info())=={(INPUT,0)}, 'Scan/review must reserve orphaned inputs even before status refresh.'
    with patch.object(j,'wallet',return_value=W),patch.object(j,'migrate_beta'):
        r={'bestblock':core.tip,'height':100,'unspents':[{'txid':INPUT,'vout':0},{'txid':'9'*64,'vout':0}]}
        filtered=j.filter_scan(core,{'xpub':'test'},r,core.info())
        assert filtered['reserved_count']==1 and len(filtered['unspents'])==1
        reject(lambda:j.filter_scan(core,{'xpub':'test'},{**r,'bestblock':HEAD},core.info()))
    assert j.entries(core,W)[0][3]=='confirmed', 'Read-only accounting must not mutate journal.'
    core.unstable=True
    reject(lambda:j.reserved(core,W,core.info()))
    reject(lambda:j.statuses(core,W,core.info()))
    assert j.entries(core,W)[0][3]=='confirmed', 'Unstable chain mutated journal.'
    core.unstable=False
    rows=j.statuses(core,W,core.info())
    assert rows and rows[0]['state']=='mempool', 'Orphaned confirmed transaction was ignored after reorg.'
    assert j.entries(core,W)[0][3]=='pending'
    # If evicted, live inputs remain reserved until an explicit review/release.
    core.pool=[]
    rows=j.statuses(core,W,core.info())
    assert rows[0]['state']=='inputs-live' and j.reserved(core,W,core.info())=={(INPUT,0)}
    # Reconfirmation in the new active chain clears the reservation.
    core.confirmed_out=True
    rows=j.statuses(core,W,core.info())
    assert rows[0]['state']=='confirmed'
    assert j.entries(core,W)[0][3:] == ('confirmed',100,core.tip)
    assert j.reserved(core,W,core.info())==set()
    # A rollback below the recorded height also invalidates the confirmation.
    core.confirmed_out=False;core.height=98;core.tip=core.blocks[98]
    assert j.reserved(core,W,core.info())=={(INPUT,0)}
    rows=j.statuses(core,W,core.info())
    assert rows[0]['state']=='inputs-live' and j.entries(core,W)[0][3]=='pending'
    assert j.entries(core,OTHER)[0][3]=='confirmed', 'Another wallet journal was mutated.'
print('PASS: stable confirmations, read-only holds after reorg, changing-tip denial, eviction, reconfirmation, height rollback and wallet isolation.')
