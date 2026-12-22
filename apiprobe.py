import json, urllib.request, hashlib
def get(u):
    req=urllib.request.Request(u, headers={"user-agent":"beefy-probe/1","accept":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=90).read().decode())
scope=json.load(open("scope_polygon.json"))
addrs=set()
for e in scope:
    a=(e.get("addr") or e.get("address") or "").lower()
    if a: addrs.add(a)
v=get("https://api.beefy.finance/vaults")
p=get("https://api.beefy.finance/prices")
print("VAULTS_N",len(v),"PRICES_N",len(p))
fields=set()
for x in v: fields|=set(x.keys())
print("VAULT_FIELDS",sorted(fields))
print("PRICES_KEYS_SAMPLE",json.dumps(list(p.items())[:15]))
keys_lower={k.lower():k for k in p}
m=[x for x in v if str(x.get("earnContractAddress","")).lower() in addrs]
print("MATCHED",len(m))
out=[]
for x in m:
    ta=str(x.get("tokenAddress","")).lower()
    price=p.get(ta) or p.get(keys_lower.get(ta,""))
    out.append({k:x.get(k) for k in ("id","name","status","platformId","token","tokenAddress","earnContractAddress","earnedTokenAddress","strategy","tvl","apy","oracle","oracleId","chain","isGovVault","createdAt","lastHarvest","risks") if k in x} | {"price_by_tokenAddress":price})
print("API_MATCH_JSON_BEGIN")
print(json.dumps(out))
print("API_MATCH_JSON_END")
# also: tvl presence
print("HAS_TVL",sum(1 for x in v if "tvl" in x), "HAS_APY", sum(1 for x in v if "apy" in x))
# scope addrs found in api by any address field
alladdr={}
for x in v:
    for f in ("earnContractAddress","earnedTokenAddress","tokenAddress","strategy"):
        if x.get(f): alladdr.setdefault(str(x[f]).lower(),[]).append(x.get("id"))
print("SCOPE_IN_API", sum(1 for a in addrs if a in alladdr), "of", len(addrs))
print("SCOPE_NOT_IN_API", [a for a in addrs if a not in alladdr][:40])
# sample prices for first 10 scope matched tokens
for o in out[:5]: print("ROW", json.dumps({k:o[k] for k in o if k not in ("risks",)}))
