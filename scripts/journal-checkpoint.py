#!/usr/bin/env python3
"""Encrypted payment-state checkpoint and isolated restore drill. Never deploys."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import tempfile
import zipfile

LIMIT=128*1024*1024
DB="journal.sqlite3"
META="manifest.json"

def require(condition,message):
    if not condition:raise RuntimeError(message)

def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def inspect(path):
    require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=LIMIT,"Invalid journal file.")
    d=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        require(d.execute("PRAGMA quick_check").fetchall()==[("ok",)],"SQLite integrity check failed.")
        names={r[0] for r in d.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        require("transactions" in names,"Missing transaction journal.")
        require([r[1] for r in d.execute("PRAGMA table_info(transactions)")]==["wallet","txid","inputs","created","state","height","block"],"Unrecognized transaction journal schema.")
        counts={"transactions":d.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]}
        if "change_allocations" in names:
            require([r[1] for r in d.execute("PRAGMA table_info(change_allocations)")]==["wallet","idx","txid","created"],"Unrecognized allocation schema.")
            counts["change_allocations"]=d.execute("SELECT COUNT(*) FROM change_allocations").fetchone()[0]
        return counts
    finally:d.close()

def openssl(*command):
    return subprocess.run(["openssl",*command],check=True,timeout=180)

def verify_certificate(args):
    require(args.certificate.is_file() and not args.certificate.is_symlink(),"Recipient certificate missing or not a regular file.")
    require(re.fullmatch(r"[0-9A-Fa-f]{64}",args.fingerprint),"Specify complete independently verified SHA256 certificate fingerprint.")
    result=subprocess.run(["openssl","x509","-in",str(args.certificate),"-noout","-fingerprint","-sha256"],
                          text=True,capture_output=True,check=True,timeout=15)
    actual=result.stdout.strip().split("=",1)[-1].replace(":","").lower()
    require(actual==args.fingerprint.lower(),"Recipient certificate fingerprint mismatch.")

def private_output(path):
    # O_EXCL reserves a new private file, avoiding overwrites and symlinks.
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    os.close(fd)

def checkpoint(args):
    src=args.journal
    st=src.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_mode&0o077==0,"Journal must be a private regular file.")
    verify_certificate(args)
    require(re.fullmatch(r"[0-9a-f]{40}",args.revision),"Specify exact source commit.")
    require(args.service_stopped,"Stop the wallet service before preparing a cutover/rollback checkpoint.")
    require(src.stat().st_size<=LIMIT,"Journal exceeds checkpoint limit.")
    require(not args.output.exists() and not args.output.is_symlink(),"Output already exists.")
    with tempfile.TemporaryDirectory(prefix="pbody-checkpoint-") as tmp:
        root=Path(tmp);copy=root/DB;archive=root/"state.zip";encrypted=root/"state.cms"
        private_output(copy)
        original=sqlite3.connect(src.resolve().as_uri()+"?mode=ro",uri=True)
        destination=sqlite3.connect(copy)
        try:original.backup(destination)
        finally:destination.close();original.close()
        counts=inspect(copy)
        metadata={"format":1,"revision":args.revision,"created_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  "sha256":digest(copy),"counts":counts}
        with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
            z.write(copy,DB);z.writestr(META,json.dumps(metadata,sort_keys=True))
        # Standard CMS authenticated encryption; no custom cryptography.
        # Trust comes from the separately verified recipient certificate.
        openssl("cms","-encrypt","-binary","-aes-256-gcm","-in",str(archive),
                "-out",str(encrypted),"-outform","DER","-recip",str(args.certificate),
                "-keyopt","rsa_padding_mode:oaep","-keyopt","rsa_oaep_md:sha256")
        require(0<encrypted.stat().st_size<=LIMIT,"Invalid encrypted checkpoint size.")
        private_output(args.output)
        try:
            with args.output.open("wb") as dest,encrypted.open("rb") as source:
                while chunk:=source.read(1024*1024):dest.write(chunk)
                dest.flush();os.fsync(dest.fileno())
        except BaseException:
            args.output.unlink()
            raise
    print("ENCRYPTED checkpoint created; transfer it off-host. SHA256:",digest(args.output))

def drill(args):
    verify_certificate(args)
    st=args.private_key.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_mode&0o077==0,"Use an offline private key file with owner-only permissions.")
    require(args.input.is_file() and not args.input.is_symlink() and 0<args.input.stat().st_size<=LIMIT,"Invalid encrypted input.")
    # Only a new, isolated sandbox path is accepted. Never restore in place.
    require(not args.output_dir.exists() and not args.output_dir.is_symlink(),"Restore drill output already exists.")
    with tempfile.TemporaryDirectory(prefix="pbody-restore-") as tmp:
        root=Path(tmp);archive=root/"state.zip";copy=root/DB
        openssl("cms","-decrypt","-binary","-inform","DER","-in",str(args.input),
                "-recip",str(args.certificate),"-inkey",str(args.private_key),"-out",str(archive))
        require(archive.stat().st_size<=LIMIT,"Decrypted checkpoint exceeds limit.")
        with zipfile.ZipFile(archive) as z:
            require(sorted(z.namelist())==sorted([DB,META]),"Unexpected checkpoint entries.")
            require(0<z.getinfo(DB).file_size<=LIMIT and 0<z.getinfo(META).file_size<=8192,"Invalid checkpoint entry sizes.")
            metadata=json.loads(z.read(META))
            require(metadata.get("format")==1 and re.fullmatch(r"[0-9a-f]{40}",metadata.get("revision","")),"Unknown checkpoint format.")
            private_output(copy)
            with z.open(DB) as source,copy.open("wb") as dest:
                while chunk:=source.read(1024*1024):dest.write(chunk)
        require(digest(copy)==metadata.get("sha256"),"Checkpoint content digest mismatch.")
        require(inspect(copy)==metadata.get("counts"),"Checkpoint state mismatch.")
        require(not args.output_dir.exists(),"Restore destination appeared.")
        args.output_dir.mkdir(mode=0o700)
        out=args.output_dir/DB
        private_output(out)
        with copy.open("rb") as source,out.open("wb") as dest:
            while chunk:=source.read(1024*1024):dest.write(chunk)
            dest.flush();os.fsync(dest.fileno())
        require(digest(out)==metadata["sha256"] and inspect(out)==metadata["counts"],"Restored file mismatch.")
    print("PASS: isolated checkpoint restored and verified. Revision:",metadata["revision"])
    print("Do not replace live state; reconcile against chain and newer submissions first.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--certificate",type=Path,required=True,help="Verified offline recipient public RSA certificate")
    p.add_argument("--fingerprint",required=True,help="SHA256 fingerprint without colons")
    sub=p.add_subparsers(dest="action",required=True)
    b=sub.add_parser("backup");b.add_argument("--journal",type=Path,required=True)
    b.add_argument("--revision",required=True)
    b.add_argument("--output",type=Path,required=True);b.add_argument("--service-stopped",action="store_true")
    r=sub.add_parser("drill");r.add_argument("--input",type=Path,required=True)
    r.add_argument("--output-dir",type=Path,required=True)
    r.add_argument("--private-key",type=Path,required=True)
    a=p.parse_args()
    if a.action=="backup":checkpoint(a)
    else:drill(a)

if __name__=="__main__":main()
