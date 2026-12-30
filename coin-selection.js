// Bounded P2WPKH effective-value selection. Existing local signer and Core
// preflight remain authoritative. This is not Bitcoin Core's wallet solver.
function selectCoins(coins, requested, rate, sweep) {
  const maxSat=2100000000000000n, dust=546n, maxInputs=20, maxCoins=500;
  if (!Array.isArray(coins)||coins.length>maxCoins||!Number.isInteger(rate)||rate<1||rate>10||
      typeof requested!=="bigint"||requested<0n||requested>maxSat||(!sweep&&requested<dust)) throw Error("Invalid coin selection request.");
  const perInput=69n*BigInt(rate), base=42n*BigInt(rate), changeCost=31n*BigInt(rate);
  const totalValue=coins.reduce((sum,c)=>{
    if(typeof c.value!=="bigint"||c.value<=0n||c.value>maxSat)throw Error("Invalid coin value.");
    return sum+c.value;
  },0n);
  if(totalValue>maxSat)throw Error("Invalid wallet input total.");
  const order=(a,b)=>a.value>b.value?-1:a.value<b.value?1:a.txid<b.txid?-1:a.txid>b.txid?1:a.vout-b.vout;
  const candidates=coins.filter(c=>c.value>perInput).sort(order);
  let best=null;
  function consider(selected,total){
    if(!selected.length||selected.length>maxInputs||total>maxSat)return;
    const oneFee=base+perInput*BigInt(selected.length);
    let fee,change,send=requested;
    if(sweep){fee=oneFee;change=0n;send=total-fee;if(send<dust)return;}
    else if(total===send+oneFee){fee=oneFee;change=0n;}
    else{fee=oneFee+changeCost;change=total-send-fee;if(change<dust)return;}
    if(fee>100000n)return;
    // Long-term proxy: immediate fee plus cost of later spending change.
    const score=fee+(change?perInput:0n);
    const result={selected:selected.slice(),total,send,fee,change,score};
    if(!best||score<best.score||(score===best.score&&(change<best.change||(change===best.change&&selected.length<best.selected.length))))best=result;
  }
  if(sweep){
    const selected=candidates.slice(0,maxInputs);
    consider(selected,selected.reduce((n,c)=>n+c.value,0n));
  }else{
    // Always try every singleton, largest-first prefix (safe fallback), and
    // a smaller-first prefix. For fixed n, largest-first maximizes funding.
    for(const coin of candidates)consider([coin],coin.value);
    for(const list of [candidates,candidates.slice().reverse()]){
      let set=[],sum=0n;
      for(const c of list.slice(0,maxInputs)){set.push(c);sum+=c.value;consider(set,sum);}
    }
    // Bounded exact no-change search in effective-value space. No hidden
    // added fee, no dust output; a feasible fallback survives search expiry.
    const target=requested+base, values=candidates.map(c=>c.value-perInput);
    let visits=0;
    function walk(i,selected,eff,total){
      if(++visits>30000)return;
      if(eff===target){consider(selected,total);return;}
      if(eff>target||i>=values.length||selected.length>=maxInputs)return;
      let upper=eff;
      for(let j=i;j<Math.min(values.length,i+maxInputs-selected.length);j++)upper+=values[j];
      if(upper<target)return;
      if(eff+values[i]<=target){
        selected.push(candidates[i]);walk(i+1,selected,eff+values[i],total+candidates[i].value);selected.pop();
      }
      // Equal-valued inputs are interchangeable for this exact-value search.
      let j=i+1;while(j<values.length&&values[j]===values[i])j++;
      if(visits<=30000)walk(j,selected,eff,total);
    }
    walk(0,[],0n,0n);
  }
  if(!best)throw Error("Insufficient eligible funds within the 20-input and fee/dust limits.");
  const {score,...result}=best;return result;
}
if(typeof module!=="undefined"&&module.exports)module.exports={selectCoins};
