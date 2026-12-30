#!/usr/bin/env python3
"""Opt-in integration: isolated pinned PCoin Regtest only; never connects to mainnet."""
import argparse
import hashlib
import json
import socket
import subprocess
import tempfile
import time
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
import payment_journal as journal
from chain_policy import eligible_output

GENESIS = "8585eb65ae0d6bb5d1778aec77f0f2ecd589e15f5083430805b865a4ecbbfb3c"
WALLET = "pbody-disposable-regtest"
KEY = "integration-fixture"

def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)

class Node:
    APIError = RuntimeError
    @staticmethod
    def hash64(value):
        require(isinstance(value, str) and len(value) == 64 and
                all(c in "0123456789abcdef" for c in value), "Invalid hash")
        return value
    def __init__(self, args, root):
        self.args, self.root, self.process = args, root, None
        self.conf = root / "bitcoin.conf"
        self.conf.touch(mode=0o600)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.flags = ["-regtest", f"-datadir={root}", f"-conf={self.conf}",
                      f"-rpcport={self.port}"]
        self.ready = False

    def rpc(self, method, *params, plain=False, wallet=False):
        require(self.process is not None and self.process.poll() is None,
                "Disposable daemon is not running")
        require(self.ready or method in ("getblockchaininfo", "getblockhash"),
                "Regtest genesis not verified yet")
        argv = [str(self.args.cli), *self.flags, "-rpcconnect=127.0.0.1"]
        if wallet:
            argv += ["-rpcwallet=" + WALLET]
        argv += [method, *[str(x) for x in params]]
        p = subprocess.run(argv, text=True, capture_output=True,
                           timeout=self.args.timeout, check=True)
        out = p.stdout.strip()
        return out if plain else json.loads(out, parse_float=Decimal) if out else None

    def start(self):
        self.ready = False
        self.process = subprocess.Popen([
            str(self.args.daemon), *self.flags, "-server=1", "-listen=0",
            "-connect=0", "-dnsseed=0", "-discover=0", "-networkactive=0",
            "-rpcbind=127.0.0.1", "-rpcallowip=127.0.0.1",
            "-printtoconsole=0", "-daemon=0"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + self.args.timeout
        while time.monotonic() < deadline:
            require(self.process.poll() is None, "Disposable daemon exited")
            try:
                info = self.rpc("getblockchaininfo")
            except subprocess.CalledProcessError:
                time.sleep(.3)
                continue
            require(info["chain"] == "regtest" and
                    self.rpc("getblockhash", 0, plain=True) == GENESIS,
                    "Wrong chain/genesis; refusing all test actions")
            self.ready = True
            require(self.rpc("getconnectioncount") == 0, "Unexpected network peers")
            return
        raise RuntimeError("Disposable daemon startup timed out")

    def stop(self):
        if self.process is None:
            return
        try:
            if self.ready and self.process.poll() is None:
                self.rpc("stop", plain=True)
            self.process.wait(timeout=30)
        except (subprocess.SubprocessError, RuntimeError):
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=15)
        finally:
            self.ready = False
            self.process = None

    def info(self):
        return self.rpc("getblockchaininfo")

    def mine(self, count, address):
        all_blocks = []
        for start in range(0, count, 10):
            batch = min(10, count - start)
            blocks = self.rpc("generatetoaddress", batch, address)
            require(len(blocks) == batch, "Mining did not produce requested blocks")
            all_blocks.extend(blocks)
        return all_blocks

def status(node, txid):
    rows = journal.statuses(node, KEY, node.info())
    require(len(rows) == 1 and rows[0]["txid"] == txid, "Unexpected journal rows")
    return rows[0]["state"]

def record(node, txid, point):
    db = journal.db(node)
    try:
        with db:
            db.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?,?)",
                       (KEY, txid, json.dumps([point]), int(time.time()), "pending", None, None))
    finally:
        db.close()

def run(node):
    node.start()
    require(node.info()["blocks"] == 0, "Not a fresh chain")
    node.rpc("createwallet", WALLET)
    source = node.rpc("getnewaddress", "", "bech32", plain=True, wallet=True)
    other = node.rpc("getnewaddress", "", "bech32", plain=True, wallet=True)
    script = node.rpc("getaddressinfo", source, wallet=True)["scriptPubKey"]
    block = node.rpc("getblock", node.mine(1, source)[0], 2)
    coinbase = block["tx"][0]
    owned = [v for v in coinbase["vout"] if v["scriptPubKey"]["hex"] == script]
    require(len(owned) == 1, "Unexpected coinbase output")
    point = (coinbase["txid"], owned[0]["n"])
    value = Decimal(owned[0]["value"]) - Decimal("0.00010000")
    require(value > 0, "Coinbase reward too small")

    def signed(destination):
        inputs = json.dumps([{"txid": point[0], "vout": point[1], "sequence": 4294967295}])
        outputs = '{"' + destination + '":' + format(value, "f") + '}'
        raw = node.rpc("createrawtransaction", inputs, outputs, 0, "false", plain=True)
        result = node.rpc("signrawtransactionwithwallet", raw, wallet=True)
        require(result["complete"], "Wallet signing failed")
        return result["hex"], node.rpc("decoderawtransaction", result["hex"])["txid"]

    node.mine(98, other)
    live = node.rpc("gettxout", *point)
    require(live["coinbase"] and live["confirmations"] == 99 and
            not eligible_output(True, 99), "99-confirmation boundary mismatch")
    raw, txid = signed(other)
    rejection = node.rpc("testmempoolaccept", json.dumps([raw]))[0]
    require(rejection["allowed"] is False and
            "premature" in rejection.get("reject-reason", "").lower(),
            "Expected consensus immature-coinbase rejection")
    maturity_block = node.mine(1, other)[0]
    live = node.rpc("gettxout", *point)
    require(live["confirmations"] == 100 and eligible_output(True, 100),
            "100-confirmation boundary mismatch")
    require(node.rpc("testmempoolaccept", json.dumps([raw]))[0]["allowed"] is True,
            "Core rejected mature reward")
    print("PASS: real Core coinbase maturity 99/100", flush=True)
    record(node, txid, point)
    require(node.rpc("sendrawtransaction", raw, plain=True) == txid, "Regtest send mismatch")
    require(status(node, txid) == "mempool", "Pending transaction not observed")
    confirmed = node.mine(1, other)[0]
    require(status(node, txid) == "confirmed", "Confirmation not observed")
    require(journal.reserved(node, KEY, node.info()) == set(), "Confirmed hold remains")
    node.stop()
    node.start()
    require(node.info()["bestblockhash"] == confirmed, "Chain failed to survive restart")
    require(journal.entries(node, KEY)[0][3] == "confirmed", "Journal lost on restart")
    node.rpc("invalidateblock", confirmed)
    require(journal.reserved(node, KEY, node.info()) == {point}, "Orphan not held before refresh")
    require(status(node, txid) == "mempool", "Reorg did not restore pending status")
    node.rpc("invalidateblock", maturity_block)
    require(node.rpc("gettxout", *point)["confirmations"] == 99, "Maturity rollback failed")
    require(txid not in node.rpc("getrawmempool"), "Immature spend still in mempool")
    require(status(node, txid) in ("inputs-live", "unknown"), "Unexpected rollback status")
    require(journal.reserved(node, KEY, node.info()) == {point}, "Reservation lost")
    node.rpc("reconsiderblock", maturity_block)
    node.rpc("reconsiderblock", confirmed)
    require(node.info()["bestblockhash"] == confirmed, "Reconsider did not restore chain")
    require(status(node, txid) == "confirmed", "Reconfirmation not observed")
    require(journal.reserved(node, KEY, node.info()) == set(), "Reconfirmed hold remains")
    print("PASS: real Core confirmation, restart, reorg, maturity rollback and reconfirmation", flush=True)
    # Remove the original confirmation and its maturity block, then spend
    # the now-mature input in a different transaction on an alternate tip.
    node.rpc("invalidateblock", confirmed)
    node.rpc("invalidateblock", maturity_block)
    require(status(node, txid) in ("inputs-live", "unknown"), "Rollback status mismatch")
    alternate = node.mine(1, source)[0]
    require(alternate != maturity_block, "Alternate block did not diverge")
    conflicting_raw, conflicting_id = signed(source)
    require(conflicting_id != txid, "Conflicting spend did not differ")
    require(node.rpc("testmempoolaccept", json.dumps([conflicting_raw]))[0]["allowed"] is True,
            "Alternate spend rejected")
    node.rpc("sendrawtransaction", conflicting_raw, plain=True)
    node.mine(1, source)
    require(status(node, txid) == "unknown", "Conflicted spend incorrectly classified")
    require(journal.reserved(node, KEY, node.info()) == {point}, "Conflicting spend released hold")
    node.stop()
    node.start()
    require(status(node, txid) == "unknown" and
            journal.reserved(node, KEY, node.info()) == {point}, "Conflict hold lost on restart")
    print("PASS: alternate-chain conflicting spend, reservation, restart", flush=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--daemon", type=Path, required=True)
    p.add_argument("--cli", type=Path, required=True)
    p.add_argument("--timeout", type=int, default=240, help="Maximum seconds per RPC")
    args = p.parse_args()
    for label in ("daemon", "cli"):
        path = getattr(args, label).expanduser().resolve(strict=True)
        require(path.is_file(), f"Invalid {label} binary")
        setattr(args, label, path)
        with path.open("rb") as f:
            print(f"{label} SHA256: {hashlib.file_digest(f, 'sha256').hexdigest()}")
    require(10 <= args.timeout <= 1800, "Timeout outside 10–1800 seconds")
    with tempfile.TemporaryDirectory(prefix="pbody-isolated-regtest-") as tmp:
        root = Path(tmp)
        node = Node(args, root)
        try:
            with patch.object(journal, "DIR", root / "pbody-journal"):
                run(node)
        finally:
            node.stop()
    print("PASS: disposable Regtest integration; no production files used")

if __name__ == "__main__":
    main()
