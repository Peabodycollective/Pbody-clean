      function reviewPayload(d,r){return {xpub:walletPublic.xpub,raw:r.raw,txid:r.txid,recipient:d.dest,amount_sat:Number(d.send),fee_sat:Number(d.fee),change_sat:Number(d.change)};}
      $("signTx").onclick=exclusive(async()=>{
        if(!current||!draft)throw Error("Preview an exact payment first.");
        const d=draft,r=withKeys(current,keys=>signPlan(d,keys),d.selected),payload=reviewPayload(d,r);
        const out=await api("check",payload);
        if(out.submitted!==false||out.txid!==r.txid||out.fee_sat!==payload.fee_sat||out.vsize!==r.vsize)throw Error("Core preflight mismatch.");
        signed={...r,payload};$("rawTx").value=r.raw;$("signedMeta").textContent="Core preflight passed — NOT broadcast.\nRecipient "+d.dest+"\nPayment "+pcn(d.send)+" PCN · Fee "+pcn(d.fee)+" PCN · Change "+pcn(d.change)+" PCN\nTXID "+r.txid+" · "+r.vsize+" vB";
        $("signedBox").hidden=false;draft=null;$("reviewBox").hidden=true;note("Signed locally and accepted by Core preflight. Confirm to send real PCN.");
      });
      $("submitTx").onclick=exclusive(async()=>{
        if(!current||!signed)throw Error("Sign and preflight first.");const r=signed;
        if(!confirm("Broadcast the reviewed REAL MAINNET payment? This cannot be undone."))return;
        if(!navigator.locks)throw Error("This browser does not support Web Locks; use current Firefox or Chromium.");
        await navigator.locks.request("pbody-mainnet-send."+walletPublic.receive[0],async()=>{
          invalidate();$("lastTx").value=r.txid;$("txStatus").textContent="Submission unverified — check pending";$("balance").textContent="— PCN";
          const out=await api("broadcast",r.payload);
          if(out.submitted!==true||out.txid!==r.txid||out.fee_sat!==r.payload.fee_sat||out.vsize!==r.vsize)throw Error("Submission uncertain; reconcile pending transactions, never blindly retry.");
          $("txStatus").textContent="Accepted · awaiting natural confirmation";note("Submitted to PCoin Mainnet: "+out.txid);await refreshAfter();
        });
      });
      async function reconcile(){
        if(!current||!walletPublic)throw Error("Unlock first.");
        const r=await api("pending",{xpub:walletPublic.xpub});if(!Array.isArray(r.rows))throw Error("Invalid journal response.");
        const list=$("pendingList");list.replaceChildren();
        for(const row of r.rows){
          if(!/^[a-f0-9]{64}$/.test(row.txid)||!["confirmed","mempool","unknown","inputs-live"].includes(row.state)||!Number.isSafeInteger(row.confirmations)||row.confirmations<0)throw Error("Invalid pending status.");
          const d=document.createElement("div");d.className="addr";d.textContent=row.txid+" · "+row.state+(row.confirmations?" · "+row.confirmations+" confirmations":"");list.append(d);
          if(row.txid===$("lastTx").value)$("txStatus").textContent=row.state+" · "+row.confirmations+" confirmations";
          if(row.state==="inputs-live"){const b=document.createElement("button");b.textContent="Release unspent reservation";b.onclick=exclusive(async()=>{
            if(!confirm("Node does not observe the payment and sees its original inputs unspent. Release the local reservation? This does NOT cancel a signed transaction."))return;
            const x=await api("release-pending",{xpub:walletPublic.xpub,txid:row.txid});if(x.released!==true||x.txid!==row.txid)throw Error("Release uncertain.");await reconcile();await refreshAfter();
          });d.append(b);}
        }
        if(!r.rows.length)list.textContent="No unresolved submissions recorded. Confirmed history is in Activity.";
        await refreshAfter();
      }
      $("mine").onclick=exclusive(reconcile);
