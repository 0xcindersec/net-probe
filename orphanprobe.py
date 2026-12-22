import json, urllib.request, time
RPC="https://polygon-bor-rpc.publicnode.com"
def batch(calls):
    out={}
    for i in range(0,len(calls),40):
        ch=calls[i:i+40]
        payload=[{"jsonrpc":"2.0","id":j,"method":"eth_call","params":[{"to":a,"data":d},"latest"]} for j,(a,d) in enumerate(ch)]
        for att in range(4):
            try:
                req=urllib.request.Request(RPC,data=json.dumps(payload).encode(),headers={"content-type":"application/json"})
                res=json.loads(urllib.request.urlopen(req,timeout=60).read().decode())
                for r in res: out[ch[r["id"]]]=r.get("result") if "result" in r else "ERR:"+str(r.get("error",{}).get("message",""))[:60]
                break
            except Exception as e:
                time.sleep(3)
    return out
L=json.load(open("orphan_list.json"))
ol=L["orphan"]; co=L["cur_out"]
calls=[]; meta=[]
def pad(x): return x.lower().replace("0x","").rjust(64,"0")
for o in ol+co:
    a=o["addr"].lower()
    for nm,d in [("vault()","0xfbfa77cf"),("want()","0x1f1fcd51"),("strategist()","0x1fe4a686"),("keeper()","0xaced1661"),("owner()","0x8da5cb5b"),("callFee()","0x90321e1a"),("balanceOf()","0x722713f7"),("balance()","0xb69ef8a8")]:
        meta.append((a,nm)); calls.append((a,d))
    w=o.get("want") or ""
    if not w:
        pass
res=batch(calls)
out={}
for (a,nm),v in res.items():
    out.setdefault(a,{})[nm]=v
# second pass: after want() known for cur_out, call token balanceOf(strategy)
calls2=[]; meta2=[]
for a,v in out.items():
    w=v.get("want()")
    if w and w.startswith("0x") and len(w)>=66: w="0x"+w[-40:]
    else: continue
    out[a]["want_addr"]=w
    meta2.append((a,"wantbal")); calls2.append((w,"0x70a08231"+pad(a)))
res2=batch(calls2)
for (a,nm),v in res2.items(): out[a][nm]=v
def dec(h):
    try: return int(h,16) if isinstance(h,str) and h.startswith("0x") else h
    except: return h
for o in ol:
    a=o["addr"].lower(); v=out.get(a,{})
    print("ORPH", json.dumps({"desc":o["desc"],"addr":a,"wantbal":dec(v.get("wantbal")),"balance":dec(v.get("balance()")),"balanceOf":dec(v.get("balanceOf()")),"callFee":dec(v.get("callFee()")),"strategist":v.get("strategist()"),"keeper":v.get("keeper()"),"vault":v.get("vault()")}))
for o in co:
    a=o["addr"].lower(); v=out.get(a,{})
    print("CUROUT", json.dumps({"vault":o["vault_of"],"addr":a,"wantbal":dec(v.get("wantbal")),"balance":dec(v.get("balance()")),"balanceOf":dec(v.get("balanceOf()")),"strategist":v.get("strategist()"),"vaultOfStrat":v.get("vault()")}))
