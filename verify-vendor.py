#!/usr/bin/env python3
"""Rebuild vendor sections offline from pinned archives. No wallet or node needed.

This executes the pinned Linux x86-64 esbuild compiler, not the bundled JS.
Use an isolated development environment with no live wallet material.
"""
import argparse
import base64
import hashlib
import io
import json
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / "VENDOR-LOCK.json").read_text())
def digest(b):
    return hashlib.sha256(b).hexdigest()

def require(condition, detail):
    if not condition:
        raise SystemExit("FAIL: " + detail)

def evidence_member(archive, filename):
    with tarfile.open(archive, "r:gz") as t:
        matches = [m for m in t.getmembers() if PurePosixPath(m.name).name == filename]
        require(len(matches) == 1 and matches[0].isfile() and matches[0].size < 20_000_000,
                "missing, duplicate or oversized evidence: " + filename)
        return t.extractfile(matches[0]).read()

def pinned(archive, row):
    b = evidence_member(archive, row["filename"])
    require(digest(b) == row["sha256"], "SHA-256 mismatch: " + row["filename"])
    integrity = "sha512-" + base64.b64encode(hashlib.sha512(b).digest()).decode()
    require(integrity == row["registry_integrity"], "SHA-512 mismatch: " + row["filename"])
    return b

def extract_package(raw, destination, row):
    destination.mkdir(parents=True, exist_ok=False)
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
        total = 0
        for m in t.getmembers():
            p = PurePosixPath(m.name)
            require(not p.is_absolute() and ".." not in p.parts and p.parts[0] == "package",
                    "unexpected package member path")
            if m.isdir():
                continue
            require(m.isfile() and len(p.parts) > 1, "unexpected package member type")
            total += m.size
            require(total < 30_000_000, "package exceeds extraction limit")
            target = destination.joinpath(*p.parts[1:])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(t.extractfile(m).read())
    j = json.loads((destination / "package.json").read_text())
    require((j["name"], j["version"]) == (row["name"], row["version"]), "package identity mismatch")

def split_html(text):
    script = text.split("<script>", 1)[1]
    qr, rest = script.split("var PbodySigner =", 1)
    signer, rest = rest.split("\n(() => {", 1)
    prefix, rest = rest.split("  // vault.js", 1)
    init = rest.split("      init_ripemd160();", 1)[0] + "      init_ripemd160();"
    footer = rest.split("/*! Bundled license information:", 1)[1].split("</script>", 1)[0].rstrip()
    return qr.strip(), "var PbodySigner =" + signer.rstrip() + "\n", "(() => {" + prefix, init, footer

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vendor_evidence", type=Path)
    parser.add_argument("build_evidence", type=Path)
    args = parser.parse_args()
    sources = split_html((ROOT / "source-0.26.html").read_text())
    wallet = split_html((ROOT / "Pbody-Wallet-1.0.html").read_text())
    require(sources == wallet, "generated wallet differs from historical vendor sections/init/notices")
    with tempfile.TemporaryDirectory(prefix="pbody-bundle-verify-") as tmp:
        d = Path(tmp)
        rows = {(r["name"], r["version"]): r for r in LOCK["packages"]}
        raw = {key: pinned(args.vendor_evidence, r) for key, r in rows.items()}
        print("PASS: all ten vendor package hashes")
        tool = LOCK["build_tool"]
        extract_package(pinned(args.build_evidence, tool), d/"tool", tool)
        binary = d/"tool/bin/esbuild"
        require(digest(binary.read_bytes()) == tool["binary_sha256"], "esbuild binary digest")
        binary.chmod(0o700)
        require(subprocess.check_output([str(binary), "--version"], text=True).strip() == tool["version"], "esbuild version")
        print("PASS: pinned compiler version and archive/binary hashes")
        qr = rows[("qrcode-generator", "1.4.4")]
        extract_package(raw[(qr["name"], qr["version"])], d/"qr", qr)
        require((d/"qr/qrcode.js").read_bytes().strip() == sources[0].encode(), "QR source differs")
        for tree, packages in LOCK["trees"].items():
            base = d/tree
            for name, version in packages.items():
                row = rows[(name, version)]
                extract_package(raw[(name, version)], base/"node_modules"/name, row)
            entry = base/(tree+".js")
            entry.write_text((ROOT/"vendor-rebuild"/(tree+".js")).read_text())
            cmd = [str(binary), entry.name, "--bundle", "--format=iife", "--target=es2020", "--legal-comments=eof", "--outfile=rebuilt.js"]
            if tree == "signer":
                cmd.append("--global-name=PbodySigner")
            else:
                (base/"package.json").write_text('{"type":"commonjs"}\n')
            subprocess.run(cmd, cwd=base, check=True, timeout=30)
            rebuilt = (base/"rebuilt.js").read_text()
            if tree == "signer":
                require(rebuilt == sources[1], "signer bundle differs")
                print("PASS: complete transaction signer byte-for-byte", digest(rebuilt.encode()))
            else:
                prefix, rest = rebuilt.split("  // vault.js", 1)
                init = rest.split("      init_ripemd160();",1)[0] + "      init_ripemd160();"
                footer = rest.split("/*! Bundled license information:", 1)[1].rstrip()
                require((prefix, init, footer) == sources[2:], "vault vendor prefix/init/license footer differs")
                print("PASS: vault vendor prefix, initialization and license footer byte-for-byte", digest(prefix.encode()))
    print("PASS: reproduced dependencies in historical source AND generated wallet; not a complete wallet security audit.")

if __name__ == "__main__":
    main()
