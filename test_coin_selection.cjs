const assert=require("node:assert/strict"),{selectCoins}=require("./coin-selection.js");
const c=(v,i)=>({value:BigInt(v),txid:i.toString(16).padStart(64,"0"),vout:0});
const verify=(result,send,rate)=>{
  assert(result.selected.length>=1 && result.selected.length<=20);
  assert.equal(result.total,result.selected.reduce((a,x)=>a+x.value,0n));
  assert.equal(result.total,result.send+result.fee+result.change);
  if(send!==null)assert.equal(result.send,send);
  assert(result.change===0n||result.change>=546n);
  assert.equal(result.fee,BigInt(rate)*BigInt(11+69*result.selected.length+(result.change===0n?31:62)));
  assert(result.fee<=100000n);
};
let r=selectCoins([c(100000,1),c(1222,2)],1000n,2,false);
verify(r,1000n,2);assert.equal(r.change,0n);assert.equal(r.selected.length,1);
r=selectCoins([c(100000,1),c(600,2),c(760,3)],1000n,2,false);
verify(r,1000n,2);assert.equal(r.change,0n);assert.equal(r.selected.length,2);
r=selectCoins([c(100000,1),c(2000,2)],1000n,2,false);
verify(r,1000n,2);assert.equal(r.selected[0].value,2000n);
assert.throws(()=>selectCoins([c(1250,1)],1000n,2,false),/Insufficient/);
const large=Array.from({length:500},(_,i)=>c(i<20?50000+i:5,i+1));
r=selectCoins(large,800000n,2,false);verify(r,800000n,2);
r=selectCoins(large,0n,2,true);verify(r,null,2);assert.equal(r.selected.length,20);
assert.throws(()=>selectCoins([...large,c(5,501)],1000n,2,false));
assert.throws(()=>selectCoins([c(1000,1)],1000n,11,false));
assert.throws(()=>selectCoins([c(2100000000000000n,1),c(1n,2)],1000n,2,false));
let seed=12345;
const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
for(let i=0;i<256;i++){
 const coins=Array.from({length:1+rand(9)},(_,j)=>c(140+rand(15000),j+1));
 const rate=1+rand(10),send=BigInt(546+rand(30000));
 let feasible=false;
 for(let mask=1;mask<(1<<coins.length);mask++){
   let total=0n,n=0;for(let j=0;j<coins.length;j++)if(mask&(1<<j)){total+=coins[j].value;n++;}
   const fee1=BigInt(rate*(42+69*n)), fee2=fee1+BigInt(31*rate);
   if(total-send===fee1||total-send-fee2>=546n){feasible=true;break;}
 }
 // A positive effective value subset is required; discard uneconomic inputs
 // for the reference just as the production policy does.
 const eligible=coins.filter(x=>x.value>69n*BigInt(rate));let effectiveFeasible=false;
 for(let mask=1;mask<(1<<eligible.length);mask++){
  let total=0n,n=0;for(let j=0;j<eligible.length;j++)if(mask&(1<<j)){total+=eligible[j].value;n++;}
  const fee1=BigInt(rate*(42+69*n)),fee2=fee1+BigInt(31*rate);
  if(total-send===fee1||total-send-fee2>=546n){effectiveFeasible=true;break;}
 }
 try {const result=selectCoins(coins,send,rate,false);verify(result,send,rate);assert(feasible&&effectiveFeasible);}
 catch(e){assert(!effectiveFeasible,e.message);}
}
console.log("PASS: bounded 500-output selection, exact one/two-input no-change, smaller suitable UTXO, dust/fee/amount limits, sweep and 256 brute-force feasibility comparisons.");
