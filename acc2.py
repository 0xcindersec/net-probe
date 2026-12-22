import json, urllib.request
RPC="https://polygon-bor-rpc.publicnode.com"
def rpc(method, params):
    req=urllib.request.Request(RPC,data=json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode(),headers={"content-type":"application/json"})
    try:
        r=json.loads(urllib.request.urlopen(req,timeout=30).read().decode()); return r
    except Exception as e: return {"exc":str(e)}
A="0x8fa291074b9e28055ffdbcd4c1c1dad67b9a130a"
D="0x000000000000000000000000000000000000dead"
R="0x1111111111111111111111111111111111111111"
def call(to,data,frm=None):
    p={"to":to,"data":data}
    if frm: p["from"]=frm
    return rpc("eth_call",[p,"latest"])
print("codesize", len(rpc("eth_getCode",[A,"latest"]).get("result","0x"))//2-1)
for name,sig in [("totalSupply","0x18160ddd"),("symbol","0x95d89b41"),("decimals","0x313ce567")]:
    print(name, call(A,sig))
print("balanceOf(dead)", call(A,"0x70a08231"+D[2:].rjust(64,"0")))
print("balanceOf(random)", call(A,"0x70a08231"+R[2:].rjust(64,"0")))
print("withdraw(1e18) from dead", call(A,"0x2e1a7d4d"+(10**18).to_bytes(32,"big").hex(),D))
print("withdraw(1e18) from random", call(A,"0x2e1a7d4d"+(10**18).to_bytes(32,"big").hex(),R))
print("withdraw(1e18) no from", call(A,"0x2e1a7d4d"+(10**18).to_bytes(32,"big").hex()))
print("withdraw(0) from dead", call(A,"0x2e1a7d4d"+"0"*64,D))
print("withdraw(1e30) from dead", call(A,"0x2e1a7d4d"+(10**30).to_bytes(32,"big").hex(),D))
print("estimateGas withdraw(1e18) dead", rpc("eth_estimateGas",[{"to":A,"data":"0x2e1a7d4d"+(10**18).to_bytes(32,"big").hex(),"from":D}]))
print("balance()", call(A,"0xb69ef8a8"))
print("getPricePerFullShare", call(A,"0x77c7b8fc"))
print("strategy", call(A,"0xa8c62e76"))
print("want", call(A,"0x1f1fcd51"))
# also the other vaults with same codesize list
