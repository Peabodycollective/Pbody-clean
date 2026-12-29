# Deploy the HTTPS candidate without changing wallet data

This is a gated real-mainnet candidate, not a simulated wallet or an
unrestricted-public release. Back up your encrypted wallet file before
changing origin: browser storage is origin-scoped, so an existing local
wallet does not automatically appear on the HTTPS domain. Import your own
encrypted backup locally in the browser and verify the receiving address
before using money. Never send seed phrases or backup files to support.

## Check deployment prerequisites

On the VPS as an authorized deployment administrator (SSH), verify current service paths, firewall, Caddy
availability, and node sync. Do not print pcoin.conf or RPC client credentials.

    sudo systemctl show pbody -p FragmentPath -p DropInPaths -p ExecStart -p WorkingDirectory -p User
    sudo systemctl is-active pcoin pbody
    sudo ufw status verbose
    sudo ss -ltnp
    command -v caddy && caddy version
    sudo -u pbody python3 -c 'import cryptography; print(cryptography.__version__)'

The candidate expects the existing pbody service account, HOME=/var/lib/pbody,
node loopback RPC on 9443, and existing journal directories. Keep SSH working.
Install python3-cryptography (and Caddy if absent) from trusted Ubuntu
repositories. Check the actual Caddy version before using its syntax.

DNS: add only wallet A -> the VPS IPv4 in your registrar. Leave apex and www
records alone. Do not create an AAAA record unless IPv6 has been separately
validated. Confirm the hostname resolves to your VPS before issuing TLS.

## Install staged files

Use SCP to transfer the new release zip from the Chromebook to your home
directory. Check its SHA-256 against the independently supplied receipt.
Extract into a fresh directory, review hashes and run the included simulated
tests before installing. Keep existing /opt/pbody and other versions intact.

    mkdir ~/pbody-public-review
    python3 -m zipfile -e ~/Pbody-HTTPS-Review-Candidate.zip ~/pbody-public-review
    cd ~/pbody-public-review
    sha256sum -c SHA256SUMS

If Node and Python cryptography are available, run bash review-check.sh.
Node is only needed to run the tests, not to host the wallet.

After review, install alongside the original and serve the same source
archive for AGPL corresponding-source access:

    sudo install -d -m 755 /opt/pbody-public-review /var/www/pbody-source
    sudo cp -a ~/pbody-public-review/. /opt/pbody-public-review/
    sudo chown -R root:root /opt/pbody-public-review
    sudo chmod -R go-w /opt/pbody-public-review
    sudo install -m 644 ~/Pbody-HTTPS-Review-Candidate.zip /var/www/pbody-source/source.zip
    (cd /opt/pbody-public-review && sha256sum -c SHA256SUMS)

Do not replace or reset /var/lib/pbody or /var/lib/pcoin. Back up current
service unit/drop-ins and server journal/relay state offline while Pbody
is stopped, using private root-only encrypted storage as appropriate.
Use a new systemd drop-in only after verifying the existing service above.
Preserve the existing sandbox options. Example drop-in:

    [Service]
    WorkingDirectory=/opt/pbody-public-review
    ExecStart=
    ExecStart=/bin/bash /opt/pbody-public-review/start.sh
    Environment=PBODY_ORIGIN=https://wallet.peabodycollective.com

For the local regression phase use PBODY_ORIGIN=http://127.0.0.1:8788 instead,
then the SSH tunnel. The HTTPS setting changes the accepted host and origin;
plain localhost curl with the default Host will correctly be rejected.
Reload systemd and restart pbody only after the drop-in is checked, then
inspect the status and logs. No need to restart PCoin.

## HTTPS proxy with temporary access gate

Caddyfile.example is a template, NOT an auto-install script. Check any
existing Caddy config and merge rather than overwrite. Use a separately
generated strong gate password, not the wallet vault password or SSH
password. Generate its hash with caddy hash-password (without specifying
plaintext on the command line; check the installed version's help).
Set basic_auth on Caddy 2.8+ or basicauth on older installations, e.g.:

    basic_auth {
        reviewer <locally-generated-password-hash>
    }

Replace the placeholder and validate the config before starting/reloading
Caddy. The gate is removed later by deleting only this directive, after
review. It is not part of the wallet session/ownership security. No email,
personal wallet account, or remote seed storage is needed. Configure Caddy
to overwrite X-Pbody-Client-IP as in the example; do not place another
proxy in front of it without revisiting that trust model. Keep access logs
off or carefully redact sensitive inputs.

After validating the proxy and DNS, allow only TCP 80 and 443 through UFW
(in addition to existing SSH), including IPv6 if configured. NEVER allow
8788 or 9443. Use Caddy certificate automation and check the certificate and
redirect from a separate device. No purchased SSL needed. Check that the
gate denies unauthorized requests and that the authorized public page
loads, source.zip matches the release, cookies have Secure/HttpOnly/
SameSite=Strict, and RPC and upstream ports are not Internet-reachable.

## Live acceptance / rollback

Use two independently created or restored test-only wallets on different
devices. Verify recovery addresses match, no cross-wallet journal state,
small send/receive both ways, pending change and incoming status, confirmation,
lock/reload and restore, messaging, and restart recovery. Record evidence
without uploading xpubs, credentials, seed words or private messages.
Run actual load and security review before removing access gate.

Rollback: remove the new drop-in (only the one you created), reload systemd,
restart the previous service, and close the new proxy route if unsafe.
Retain journal files and do not resend uncertain transactions blindly.
Keep the previous application and backup until rollback is tested.
