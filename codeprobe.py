import json, urllib.request, time
RPC="https://polygon-bor-rpc.publicnode.com"
def rpc(method, params):
    for i in range(3):
        try:
            req=urllib.request.Request(RPC,data=json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode(),headers={"content-type":"application/json"})
            return json.loads(urllib.request.urlopen(req,timeout=40).read().decode())
        except Exception as e:
            time.sleep(2); err=str(e)
    return {"exc":err}
def batch(calls):
    out={}
    for i in range(0,len(calls),40):
        ch=calls[i:i+40]
        payload=[{"jsonrpc":"2.0","id":j,"method":"eth_getStorageAt","params":[a,s,"latest"]} for j,(a,s) in enumerate(ch)]
        for att in range(4):
            try:
                req=urllib.request.Request(RPC,data=json.dumps(payload).encode(),headers={"content-type":"application/json"})
                res=json.loads(urllib.request.urlopen(req,timeout=60).read().decode())
                for r in res: out[ch[r["id"]]]=r.get("result")
                break
            except Exception as e:
                time.sleep(3)
    return out
scope=json.load(open("scope_polygon.json"))
SLOTS={"impl":"0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc","admin":"0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103","beacon":"0xa3f0ad74e5423aebfd80d3df4346578335a9a72aeaee59ff6cb3582b33133d50"}
SLOTS["beacon"]="0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"
calls=[]
for e in scope:
    for sn,s in SLOTS.items(): calls.append((e["addr"].lower(),s))
st=batch(calls)
nz=[]
for (a,s),v in st.items():
    if v and int(v,16)!=0: nz.append({"addr":a,"slot":[k for k,vv in SLOTS.items() if vv==s][0],"val":v})
print("NONZERO_PROXY_SLOTS",len(nz))
for x in nz[:50]: print("SLOT",json.dumps(x))
REPS=["0x03f69aaf4c8512f533da46cc9efd49c4969e3cb8","0x1001844cb9bc3b89a60ce4f4773dba3b27115230","0x0ca850eefe051ed244846a2939e218ec6d44a0b2","0x4462817b53e76b722c2d174d0148ddb81452f1de","0x2b17ad11c5e9553c79a18f33df4de565ef0ad5b0","0x1d23ecc0645b07791b7d99349e253ecebe43f614","0xa5b0e0f38bc86723a9893b828a4b9595ecb22f42"]
for a in REPS:
    r=rpc("eth_getCode",[a,"latest"]); code=r.get("result","0x")
    print("CODE",a,len(code))
    print("CODEHEX",code)
# also strategy code sizes distribution
import collections
sc=collections.Counter()
