import json, urllib.request, time
RPC="https://polygon-bor-rpc.publicnode.com"
def batch(calls):
    out={}
    for i in range(0,len(calls),40):
        ch=calls[i:i+40]
        payload=[{"jsonrpc":"2.0","id":j,"method":"eth_call","params":[{"to":c[0],"data":c[1]},"latest"]} for j,c in enumerate(ch)]
        for att in range(4):
            try:
                req=urllib.request.Request(RPC,data=json.dumps(payload).encode(),headers={"content-type":"application/json"})
                res=json.loads(urllib.request.urlopen(req,timeout=60).read().decode())
                for r in res:
                    c=ch[r["id"]]; out[(c[0],c[2])]=r.get("result") if "result" in r else "ERR:"+str(r.get("error",{}).get("message",""))[:50]
                break
            except Exception as e:
                time.sleep(3)
    return out
L=json.load(open("orphan_list.json"))
ol=L["orphan"]; co=L["cur_out"]
calls=[]
def pad(x): return x.lower().replace("0x","").rjust(64,"0")
for o in ol+co:
    a=o["addr"].lower()
    for nm,d in [("vault","0xfbfa77cf"),("want","0x1f1fcd51"),("strategist","0x1fe4a686"),("keeper","0xaced1661"),("owner","0x8da5cb5b"),("callFee","0x90321e1a"),("balanceOf","0x722713f7"),("balance","0xb69ef8a8")]:
        calls.append((a,d,nm))
res=batch(calls)
out={}
for (a,nm),v in res.items(): out.setdefault(a,{})[nm]=v
calls2=[]
for a,v in out.items():
    w=v.get("want")
    if w and isinstance(w,str) and w.startswith("0x") and len(w)>=66: w="0x"+w[-40:]
    else: continue
    v["want_addr"]=w
    calls2.append((a,"0x70a08231"+pad(a),"wantbal"))  # placeholder fixed below
calls2=[]
for a,v in out.items():
    w=v.get("want_addr")
    if not w: continue
    # token is w; call token.balanceOf(a): to=w data=balanceOf(a)
    calls2.append((w,"0x70a08231"+pad(a),"@wantbal:"+a))
res2=batch(calls2)
for (w,nm),v in res2.items():
    a=nm.split(":",1)[1]; out[a]["wantbal"]=v
def dec(h):
    try: return int(h,16) if isinstance(h,str) and h.startswith("0x") and len(h)>2 else (0 if h=="0x" else h)
    except: return h
def a20(h):
    return ("0x"+h[-40:]) if isinstance(h,str) and len(h)>=66 else h
for o in ol:
    a=o["addr"].lower(); v=out.get(a,{})
    print("ORPH", json.dumps({"desc":o["desc"],"addr":a,"wantbal_wei":dec(v.get("wantbal")),"balance_wei":dec(v.get("balance")),"balanceOf_wei":dec(v.get("balanceOf")),"callFee":dec(v.get("callFee")),"strategist":a20(v.get("strategist")),"vault":a20(v.get("vault")),"err":v.get("want") if str(v.get("want","")).startswith("ERR") else None}))
for o in co:
    a=o["addr"].lower(); v=out.get(a,{})
    print("CUROUT", json.dumps({"vault":o["vault_of"],"addr":a,"wantbal_wei":dec(v.get("wantbal")),"balance_wei":dec(v.get("balance")),"balanceOf_wei":dec(v.get("balanceOf")),"strategist":a20(v.get("strategist")),"vaultOfStrat":a20(v.get("vault"))}))
