import json, urllib.request, time, sys
from Crypto.Hash import keccak
def sel(sig):
    k=keccak.new(digest_bits=256); k.update(sig.encode()); return '0x'+k.hexdigest()[:8]
RPCS=["https://polygon-bor-rpc.publicnode.com","https://polygon-rpc.com","https://1rpc.io/matic","https://polygon.drpc.org"]
def post(url,payload,timeout=40):
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={"content-type":"application/json","user-agent":"beefy-probe/1"})
    with urllib.request.urlopen(req,timeout=timeout) as r: return json.loads(r.read().decode())
def pick():
    for u in RPCS:
        try:
            r=post(u,{"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]},timeout=15)
            if r.get("result"): return u, int(r["result"],16)
        except Exception as e: pass
    return None,None
rpc,blk=pick()
print("RPC_OK",rpc,"block",blk,flush=True)
if not rpc: sys.exit(1)
DEAD="0x000000000000000000000000000000000000dead"
PAD=lambda a:a.lower().replace("0x","").rjust(64,"0")
U256=lambda n:hex(n)[2:].rjust(64,"0")
STRAT=[("harvest()",sel("harvest()")),("deposit()",sel("deposit()")),("withdraw(uint256)1e18",sel("withdraw(uint256)")+U256(10**18)),("withdraw(0)",sel("withdraw(uint256)")+U256(0)),("withdrawAll()",sel("withdrawAll()")),("withdrawToVault()",sel("withdrawToVault()")),("panic()",sel("panic()")),("pause()",sel("pause()")),("unpause()",sel("unpause()")),("setStrategist(dead)",sel("setStrategist(address)")+PAD(DEAD)),("setHarvestOnDeposit(false)",sel("setHarvestOnDeposit(bool)")+U256(0)),("setCallFee(0)",sel("setCallFee(uint256)")+U256(0)),("setKeeper(dead)",sel("setKeeper(address)")+PAD(DEAD)),("setVault(dead)",sel("setVault(address)")+PAD(DEAD)),("setWant(dead)",sel("setWant(address)")+PAD(DEAD)),("setOnlyEOA(true)",sel("setOnlyEOA(bool)")+U256(1)),("inCaseTokensGetStuck(dead)",sel("inCaseTokensGetStuck(address)")+PAD(DEAD)),("inCaseCollateralNotBacked()",sel("inCaseCollateralNotBacked()")),("migrate(dead)",sel("migrate(address)")+PAD(DEAD)),("upgradeTo(dead)",sel("upgradeTo(address)")+PAD(DEAD)),("upgradeToAndCall(dead,0x)",sel("upgradeToAndCall(address,bytes)")+PAD(DEAD)+U256(64)+U256(0))]
VAULT=[("earn()",sel("earn()")),("withdraw(0)",sel("withdraw(uint256)")+U256(0)),("withdraw(1e18)",sel("withdraw(uint256)")+U256(10**18)),("withdrawAll()",sel("withdrawAll()")),("setStrategy(dead)",sel("setStrategy(address)")+PAD(DEAD)),("setWithdrawFee(0)",sel("setWithdrawFee(uint256)")+U256(0)),("setFeeRecipient(dead)",sel("setFeeRecipient(address)")+PAD(DEAD)),("setMinimizer(dead)",sel("setMinimizer(address)")+PAD(DEAD)),("setStrategist(dead)",sel("setStrategist(address)")+PAD(DEAD)),("inCaseTokensGetStuck(dead)",sel("inCaseTokensGetStuck(address)")+PAD(DEAD)),("upgradeTo(dead)",sel("upgradeTo(address)")+PAD(DEAD)),("upgradeToAndCall(dead,0x)",sel("upgradeToAndCall(address,bytes)")+PAD(DEAD)+U256(64)+U256(0))]
ZAP=[("inCaseTokensGetStuck(dead)",sel("inCaseTokensGetStuck(address)")+PAD(DEAD)),("transferOwnership(dead)",sel("transferOwnership(address)")+PAD(DEAD)),("upgradeTo(dead)",sel("upgradeTo(address)")+PAD(DEAD))]
scope=json.load(open("scope_polygon.json"))
probes=[]; meta=[]
for e in scope:
    a=e["addr"].lower(); d=(e.get("desc") or "").lower()
    lst = VAULT if d.endswith("vault") else STRAT if d.endswith("strategy") else ZAP
    for name,data in lst:
        meta.append((a,e.get("desc"),name)); probes.append({"to":a,"data":data,"from":DEAD})
    for slotname,slot in (("impl","0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"),("admin","0xb53127684a568b3173ae13b9f8a6016e0190000000000000000000000000000000")):
        pass
print("CALLS",len(probes),flush=True)
res={}
CH=40
for i in range(0,len(probes),CH):
    chunk=probes[i:i+CH]
    for attempt in range(4):
        try:
            payload=[]
            for j,p in enumerate(chunk):
                payload.append({"jsonrpc":"2.0","id":j,"method":"eth_call","params":[p,"latest"]})
            out=post(rpc,payload,timeout=60)
            for r in out:
                j=r["id"]; key=(probes[i+j]["to"], meta[i+j][2])
                if "error" in r:
                    res[key]=("revert", str(r["error"].get("message",r["error"]))[:160])
                else:
                    res[key]=("ok", str(r.get("result"))[:80])
            break
        except Exception as e:
            print("batch retry",i,attempt,str(e)[:100],flush=True); time.sleep(2)
    else:
        for j,p in enumerate(chunk): res[(p["to"],meta[i+j][2])]=("neterr","")
print("DONE")
ok=[]; rev=0; neterr=0
from collections import defaultdict
bykind=defaultdict(lambda: defaultdict(int))
for (a,name),(st,msg) in res.items():
    if st=="ok": ok.append((a,name,msg))
    elif st=="revert": rev+=1
    else: neterr+=1
print("OK_COUNT",len(ok),"REVERT_COUNT",rev,"NETERR",neterr)
for a,name,msg in ok:
    desc=next((m[1] for m in meta if m[0]==a),None)
    print("OKCALL",json.dumps({"addr":a,"desc":desc,"probe":name,"ret":msg[:40]}))
# per-probe stats
agg=defaultdict(lambda: [0,0])
for (a,name),(st,msg) in res.items():
    agg[name][0 if st=="ok" else 1]+=1
for k,v in sorted(agg.items()): print("AGG",json.dumps({"probe":k,"ok":v[0],"revert":v[1]}))
