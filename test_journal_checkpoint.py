"""Actual local CMS encrypted backup/restore using a disposable RSA key."""
from pathlib import Path
import subprocess,sys,tempfile,sqlite3
from unittest.mock import patch
import pbody as c
import payment_journal as j

def invoke(args,success=True):
    r=subprocess.run(args,text=True,capture_output=True,timeout=60)
    assert (r.returncode==0)==success,r.stdout+r.stderr
    return r.stdout

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);key=root/"test-key.pem";cert=root/"test-cert.pem"
    invoke(["openssl","req","-x509","-newkey","rsa:3072","-keyout",str(key),
            "-out",str(cert),"-days","1","-subj","/CN=Disposable Pbody Test","-nodes"])
    key.chmod(0o600)
    fp=invoke(["openssl","x509","-in",str(cert),"-noout","-fingerprint","-sha256"]).strip().split("=")[1].replace(":","")
    with patch.object(j,"DIR",root/"journal"):
        j.initialize(c);d=j.db(c)
        with d:
            d.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?,?)",("a","b","[]",1,"pending",None,None))
            d.execute("INSERT INTO change_allocations VALUES(?,?,?,?)",("a",4,"b",1))
        d.close()
    prefix=[sys.executable,"scripts/journal-checkpoint.py","--certificate",str(cert),"--fingerprint",fp]
    encrypted=root/"state.cms"
    backup=["backup","--journal",str(root/"journal"/"journal.sqlite3"),"--revision","a"*40,"--output",str(encrypted)]
    invoke(prefix+backup,False)
    assert not encrypted.exists()
    invoke(prefix+backup+["--service-stopped"])
    assert encrypted.stat().st_mode&0o077==0
    out=root/"drill"
    restore=["drill","--input",str(encrypted),"--output-dir",str(out),"--private-key",str(key)]
    invoke(prefix+restore)
    with sqlite3.connect(root/"journal"/"journal.sqlite3") as a,sqlite3.connect(out/"journal.sqlite3") as b:
        for table in ("transactions","change_allocations"):
            assert a.execute("SELECT * FROM "+table).fetchall()==b.execute("SELECT * FROM "+table).fetchall()
    invoke(prefix+restore,False)
    tampered=root/"tampered.cms";raw=bytearray(encrypted.read_bytes());raw[-1]^=1;tampered.write_bytes(raw)
    failed=root/"failed"
    invoke(prefix+["drill","--input",str(tampered),"--output-dir",str(failed),"--private-key",str(key)],False)
    assert not failed.exists()
    invoke([*prefix[:-1],"0"*64]+backup+["--service-stopped"],False)
print("PASS: real standard CMS authenticated encryption, isolated SQLite restore, state equality, wrong fingerprint, tamper and no overwrite.")
