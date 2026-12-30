"""Public PCoin chain constants and compatibility policy; no secrets or RPC side effects."""
import hashlib,re

CHAIN = {
    "main": {"genesis":"a95d51f0cbf25cad10c35961c6189356525d079835f02e83e2395f382fbe264a","port":9443,"activation":24000},
    "regtest":{"genesis":"8585eb65ae0d6bb5d1778aec77f0f2ecd589e15f5083430805b865a4ecbbfb3c","port":49443,"activation":1},
}
# PCoin v1.5.3 pinned source consensus.h and tx_verify.cpp:
# next-block spend height - coin height must be at least 100.
COINBASE_MATURITY = 100
MAX_SCAN_OUTPUTS = 500

def eligible_output(coinbase, confirmations):
    return (type(coinbase) is bool and type(confirmations) is int and
            confirmations >= (COINBASE_MATURITY if coinbase else 1))

# Official published disposable public-only fixtures. NEVER deposit funds here.
MAIN_XPUB="xpub6BzQhKPxtj3bu3nXmF8HinE9YpcjYqvaJxpRtMcXesrDtaXKnkmEqED19EcyDUGb3tuRih7NACR2HY1WrfkRP1dHpMZS2imgmrTrV8cVpE3"
MAIN_LEGACY=[
    ["pc1qj7lccmpqhdgg6enh503hqqyx244e49yespm8pf","pc1q0ncnjjyklxwts46h7e7jmls0l8d99lhv3wk0sm","pc1qzze3twr9c0cg0s3v2yh7797gae4ufk7zu4wux0"],
    ["pc1qel0k9nyfvgqsgkc4fv9jp9ff37gw48gnsqt2rs","pc1qszm5tcmmewdgjny34klqv3dupm6jd5939k6e20","pc1qxyzkhz58fs86rxjmm96hz58zt3j0qnx8s76tyg"]
]
PQ_PUBLIC={
 "main":(
  "0295ef4a2d9f3211936c6304c27edec3b4a39b103dbcda4e0cae9c94fe60c2f1f2",
  "b9e3e955d9bcc32fab24f27d85eaa5ee6f69abbe253afdc88a4ad8fb4a60d4c0",
  "5220f8ff5b0e3c3ee6c1223828b05fb91bbac662dc6efdf4dac479ad025ae678ccad",
  "pc1zlrl4kr3u8mnvzg3c9zc9lwgmhtrx9hrwlh6d43re45p94encejks6eh4w9"),
 "regtest":(
  "038a52fb95a12be7a23620542b18e1030932676cb59e92836bb30710c353290316",
  "8a091eaa5a8b6b2c2ed8a6f168bdbb8163ad3e488cf3fade52c51bd3d9e1558e",
  "5220b84666b0ee15ef11d5086214458edeb25df2f4881241a1d2f571e7454eadd508",
  "pcrt1zhprxdv8wzhh3r4ggvg2ytrk7kfwl9aygzfq6r5h4w8n52n4d65yqqy8mlw")
}
def pq_script(ecdsa,pq):
    if not re.fullmatch(r"(02|03)[a-f0-9]{64}",ecdsa) or not re.fullmatch(r"[a-f0-9]{64}",pq):
        raise ValueError("Invalid public key encoding.")
    tag=hashlib.sha256(b"PCoin/PQ/v2/pk").digest()
    return "5220"+hashlib.sha256(tag+tag+bytes.fromhex(ecdsa+pq)).hexdigest()

def deployment_state(chain, info, result):
    """Only evaluate the reported specific deployment at the inspected tip.
    A matching report does not prove consensus or make PQ signing available."""
    expected=CHAIN[chain]["activation"]
    if not isinstance(result,dict) or result.get("hash")!=info.get("bestblockhash") or result.get("height")!=info.get("blocks"):
        return {"state":"unknown","activation":expected,"reason":"Deployment result does not identify inspected tip."}
    deps=result.get("deployments")
    pq=deps.get("pqv2") if isinstance(deps,dict) else None
    if not isinstance(pq,dict):
        return {"state":"unknown","activation":expected,"reason":"Node did not report pqv2."}
    if type(pq.get("height")) is not int or pq["height"]!=expected or type(pq.get("active")) is not bool:
        return {"state":"mismatch","activation":expected,"reason":"Reported activation differs from published policy."}
    height=info["blocks"]
    # Avoid claiming exact tip-vs-next-block activation semantics at boundary.
    if (height<expected-1 and pq["active"]) or (height>expected and not pq["active"]):
        return {"state":"mismatch","activation":expected,"reason":"Activation flag inconsistent with inspected height."}
    if height in (expected-1,expected):
        state="boundary"
    else:
        state="active-reported" if pq["active"] else "scheduled"
    return {"state":state,"activation":expected,"reason":"Node reports expected activation height."}
