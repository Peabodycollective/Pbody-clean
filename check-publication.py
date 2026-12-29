"""Limited static publication hygiene checks; not a security audit."""
import re
from pathlib import Path
root=Path(__file__).resolve().parent
patterns={
    "extended private key":r"\b(?:xprv|tprv|zprv|yprv)[1-9A-HJ-NP-Za-km-z]{80,}",
    "PEM private key":r"-----BEGIN [^-\n]*PRIVATE KEY-----",
    "common credential token":r"\b(?:gh[pousr]_|github_pat_|AKIA|ASIA|sk-proj-|sk-live-|xox[baprs]-)[A-Za-z0-9_-]{16,}",
    "home directory with username":r"(?i)(?:/home/[a-zA-Z0-9_.-]+\b|/Users/[a-zA-Z0-9_.-]+\b|[A-Z]:\\Users\\[a-zA-Z0-9_.-]+)",
    "host identifier":r"(?i)\bvmi[0-9]{5,}\b",
    "credential assignment":r"(?im)^\s*(?:rpcpassword|password|token|api_key)\s*=\s*[A-Za-z0-9_-]{16,}\s*$",
}
# Avoid matching this script's test patterns as content.
for p in root.rglob("*"):
    if any(d in (".git", "__pycache__") for d in p.relative_to(root).parts):continue
    if not p.is_file() or p.name in (Path(__file__).name,"SHA256SUMS"):continue
    if p.suffix.lower() in (".pem",".key",".sqlite",".sqlite3",".db",".zip",".tgz",".gz",".log",".backup",".wallet") or p.name.startswith(".env"):
        raise SystemExit("Unexpected sensitive artifact type: "+p.name)
    s=p.read_text(encoding="utf-8")
    for label,pattern in patterns.items():
        if re.search(pattern,s):raise SystemExit("Review "+p.name+": "+label)
    for email in re.findall(r"(?i)\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,24}\b", s):
        if email.lower() != "support@peabodycollective.com" and not email.lower().endswith("@users.noreply.github.com"):
            raise SystemExit("Review "+p.name+": email address requires explicit publication review")
    for value in re.findall(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b",s):
        if value not in ("127.0.0.1","0.0.0.0"):
            raise SystemExit("Review "+p.name+": non-loopback IPv4 literal")
print("PASS: limited static secret/path/file-pattern checks. Public disposable fixture literals still require manual review.")
