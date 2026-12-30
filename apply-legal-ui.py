"""Render legal/privacy notices from the canonical text without changing JS."""
from html import escape
from pathlib import Path
p = Path("Pbody-Wallet-1.0.html")
head, script_and_tail = p.read_text().split("<script>", 1)

old = '<div class="notice warning beta-warning"><strong>Experimental · Real PCN</strong> Unaudited. Use a dedicated wallet with low-value funds and keep an offline backup.</div>'
new = '<div class="notice warning beta-warning"><strong>Experimental · Real PCN</strong> Unaudited. Use a dedicated wallet with low-value funds and keep an offline backup. Provided as-is, without warranty. <a href="#legal">Legal, privacy &amp; terms</a></div>'
assert head.count(old) == 1
head = head.replace(old, new, 1)
blocks = Path("LEGAL.md").read_text().strip().split("\n\n")
assert blocks[0] == "# Legal, privacy & terms"
parts = ['<details class="panel technical" id="legal"><summary>Legal, privacy &amp; terms</summary>']
for block in blocks[1:]:
    if block.startswith("## "):
        parts.append("<h3>" + escape(block[3:]) + "</h3>")
    else:
        parts.append("<p>" + escape(block) + "</p>")
parts.append('<p><a href="/source.zip" download>Download corresponding source and license notices</a></p></details>')
marker = '<footer class="foot">'
assert head.count(marker) == 1
head = head.replace(marker, "\n".join(parts) + "\n" + marker, 1)
old = '<span>Peabody Collective · Independent experimental wallet</span><a href="/source.zip" download>Source code</a>'
new = '<span>Peabody Collective · Independent experimental wallet</span><span><a href="#legal">Legal &amp; privacy</a> · <a href="/source.zip" download>Source code</a></span>'
assert head.count(old) == 1
head = head.replace(old, new, 1)
# Anchor targets on details are reachable without script. The panel summary can
# be expanded by the user in any state. Keep warning and source link conspicuous.
head = head.replace("</style></head><body>", """
.beta-warning a{color:inherit;font-weight:600;white-space:normal}
#legal h3{color:var(--text);font-size:15px;line-height:1.4;margin:18px 0 7px}
#legal:target{outline:2px solid var(--accent);outline-offset:3px}
</style></head><body>""",1)
p.write_text(head+"<script>"+script_and_tail)
assert p.read_text().split("<script>",1)[1] == script_and_tail
