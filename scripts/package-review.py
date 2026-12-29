#!/usr/bin/env python3
"""Package only the verified candidate manifest; never include local state."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import zipfile

ROOT = Path(__file__).resolve().parent.parent
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{12,40}", args.revision):
        parser.error("revision must be a Git commit identifier")
    out = args.output.resolve()
    if out == ROOT or ROOT in out.parents:
        parser.error("output must be outside the source tree")
    manifest = ROOT / "SHA256SUMS"
    entries = {}
    for line in manifest.read_text().splitlines():
        digest, path = line.split("  ", 1)
        logical = PurePosixPath(path)
        if logical.is_absolute() or ".." in logical.parts or not logical.parts:
            raise SystemExit("Unsafe manifest path")
        name = logical.as_posix()
        local = ROOT / name
        if name in entries or name == "SHA256SUMS" or not local.is_file() or local.is_symlink() or ROOT not in local.resolve().parents:
            raise SystemExit("Unexpected manifest path: " + name)
        data = local.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit("Checksum mismatch: " + name)
        entries[name] = data
    entries["SHA256SUMS"] = manifest.read_bytes()
    out.mkdir(parents=True, exist_ok=True)
    name = f"Pbody-HTTPS-Review-Candidate-{args.revision[:12]}.zip"
    archive = out / name
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as z:
        for path, data in sorted(entries.items()):
            info = zipfile.ZipInfo(path, (2000, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if path.endswith(".sh") else 0o100644) << 16
            z.writestr(info, data)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() or set(z.namelist()) != set(entries):
            raise SystemExit("Archive verification failed")
        for path, data in entries.items():
            if z.read(path) != data:
                raise SystemExit("Packaged bytes differ: " + path)
    receipt = hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + name + "\n"
    (out / "SHA256SUMS").write_text(receipt)
    print(receipt, end="")
if __name__ == "__main__":
    main()
