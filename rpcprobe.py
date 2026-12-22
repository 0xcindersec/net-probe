#!/usr/bin/env python3
"""Beefy Polygon scope on-chain state probe (runs on GH Actions runner with internet).
For all 243 scope addresses: code size, native balance, want(); for vaults: totalSupply, balance(), strategy(), pricePerFullShare();
for want tokens: symbol, decimals, balanceOf(addr) for every scope addr that reports that want. Outputs JSON to stdout + file.
"""
import json, sys, urllib.request, time

RPCS = ["https://polygon-bor-rpc.publicnode.com", "https://polygon.drpc.org", "https://polygon-rpc.com",
        "https://polygon.llamarpc.com", "https://1rpc.io/matic", "https://polygon.meowrpc.com",
        "https://polygon-mainnet.public.blastapi.io"]

def post(url, payload, timeout=40):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"content-type": "application/json", "user-agent": "beefy-probe/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def batch(rpc, calls):
    out = {}
    for i in range(0, len(calls), 40):
        chunk = calls[i:i+40]
        payload = [{"jsonrpc": "2.0", "id": i+j, "method": m, "params": p} for j, (m, p) in enumerate(chunk)]
        for attempt in range(3):
            try:
                res = post(rpc, payload)
                for r in res:
                    out[r["id"]] = r
                break
            except Exception as e:
                if attempt == 2:
                    for j in range(len(chunk)):
                        out[i+j] = {"error": {"message": str(e)}}
                time.sleep(1)
    return out

def pick_rpc():
    for u in RPCS:
        try:
            r = post(u, {"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []}, timeout=15)
            if "result" in r:
                print(f"RPC_OK {u} block={int(r['result'],16)}", flush=True)
                return u
        except Exception as e:
            print(f"RPC_FAIL {u} {str(e)[:100]}", flush=True)
    return None

def pad(addr):
    return addr.lower().replace("0x", "").rjust(64, "0")

def call(to, data):
    return ("eth_call", [{"to": to, "data": data}, "latest"])

def val(r):
    if not isinstance(r, dict): return None
    if "result" in r and isinstance(r["result"], str) and r["result"] not in ("0x", ""):
        return int(r["result"], 16) if r["result"].startswith("0x") else None
    return None

def hexstr(r):
    if isinstance(r, dict) and isinstance(r.get("result"), str):
        b = bytes.fromhex(r["result"][2:])
        if len(b) >= 64:  # dynamic string
            try:
                off = int.from_bytes(b[:32], "big"); ln = int.from_bytes(b[off:off+32], "big")
                return b[off+32:off+32+ln].decode("utf-8", "ignore")
            except Exception:
                pass
        return b.rstrip(b"\x00").decode("utf-8", "ignore")
    return None

SEL = {"want": "0x1f1fcd51", "totalSupply": "0x18160ddd", "balance": "0xb69ef8a8", "strategy": "0xa8c62e76",
       "ppfs": "0x77c7b8fc", "symbol": "0x95d89b41", "decimals": "0x313ce567"}

def main():
    scope = json.load(open("scope_polygon.json"))
    addrs = [x["addr"] for x in scope]
    rpc = pick_rpc()
    if not rpc:
        print("NO_RPC"); sys.exit(2)
    calls = []
    meta = {}
    for a in addrs:
        meta[len(calls)] = (a, "code"); calls.append(("eth_getCode", [a, "latest"]))
        meta[len(calls)] = (a, "native"); calls.append(("eth_getBalance", [a, "latest"]))
        meta[len(calls)] = (a, "want"); calls.append(call(a, SEL["want"]))
        meta[len(calls)] = (a, "totalSupply"); calls.append(call(a, SEL["totalSupply"]))
        meta[len(calls)] = (a, "balance"); calls.append(call(a, SEL["balance"]))
        meta[len(calls)] = (a, "strategy"); calls.append(call(a, SEL["strategy"]))
        meta[len(calls)] = (a, "ppfs"); calls.append(call(a, SEL["ppfs"]))
    print(f"phase1 calls={len(calls)}", flush=True)
    res = batch(rpc, calls)
    rec = {a: {"addr": a, "desc": next(x["desc"] for x in scope if x["addr"] == a)} for a in addrs}
    for i, r in res.items():
        a, k = meta[i]
        if k == "code":
            rec[a]["code"] = (len(r.get("result", "0x")) - 2) // 2 if isinstance(r, dict) else -1
        elif k == "native":
            rec[a]["native"] = val(r)
        elif k == "want":
            v = r.get("result") if isinstance(r, dict) else None
            if isinstance(v, str) and len(v) >= 66:
                rec[a]["want"] = "0x" + v[-40:]
        elif k == "strategy":
            v = r.get("result") if isinstance(r, dict) else None
            if isinstance(v, str) and len(v) >= 66:
                rec[a]["strategy"] = "0x" + v[-40:]
        else:
            rec[a][k] = val(r)
    # phase 2: want token info + balances
    wants = sorted({v["want"].lower() for v in rec.values() if v.get("want")})
    print(f"wants={len(wants)}", flush=True)
    calls2 = []; meta2 = {}
    # map want -> vault addrs + their strategy addrs (only these need balanceOf)
    waddrs = {}
    for a, v in rec.items():
        w = (v.get("want") or "").lower()
        if w:
            waddrs.setdefault(w, set()).add(a)
            if v.get("strategy"): waddrs[w].add(v["strategy"].lower())
    for w in wants:
        w = w.lower()
        meta2[len(calls2)] = (w, "symbol"); calls2.append(call(w, SEL["symbol"]))
        meta2[len(calls2)] = (w, "decimals"); calls2.append(call(w, SEL["decimals"]))
        for a in sorted(waddrs.get(w, set())):
            meta2[len(calls2)] = (w, "bal:" + a); calls2.append(call(w, "0x70a08231" + pad(a)))
    res2 = batch(rpc, calls2)
    tok = {w: {} for w in wants}
    for i, r in res2.items():
        w, k = meta2[i]
        if k == "symbol": tok[w]["symbol"] = hexstr(r)
        elif k == "decimals": tok[w]["decimals"] = val(r)
        else: tok[w].setdefault("bal", {})[k.split(":", 1)[1]] = val(r)
    api = {}
    try:
        req = urllib.request.Request("https://api.beefy.finance/vaults", headers={"user-agent":"beefy-probe/1"})
        vj = json.loads(urllib.request.urlopen(req, timeout=60).read().decode())
        req = urllib.request.Request("https://api.beefy.finance/prices", headers={"user-agent":"beefy-probe/1"})
        pj = json.loads(urllib.request.urlopen(req, timeout=60).read().decode())
        api = {"vaults_type": type(vj).__name__, "vaults_len": len(vj) if hasattr(vj,"__len__") else None,
               "vaults_sample": (list(vj.items())[:1] if isinstance(vj, dict) else vj[:1]),
               "prices_sample": dict(list(pj.items())[:5]) if isinstance(pj, dict) else None}
        open("beefy_api_vaults.json","w").write(json.dumps(vj))
        open("beefy_api_prices.json","w").write(json.dumps(pj))
    except Exception as e:
        api = {"error": str(e)}
    out = {"t":"rpcprobe","rec":rec,"tokens":tok,"api_meta":api}
    s = json.dumps(out, separators=(",", ":"), sort_keys=True)
    open("rpc_out.json", "w").write(s)
    print("RPC_PROBE_JSON_BEGIN")
    print(s)
    print("RPC_PROBE_JSON_END")
    # short human summary
    nz = [(v["addr"], v["desc"], v.get("want"), v.get("balance") or 0, v.get("totalSupply") or 0,
           tok.get((v.get("want") or "").lower(), {}).get("symbol"), tok.get((v.get("want") or "").lower(), {}).get("bal", {}).get(v["addr"], 0))
          for v in rec.values() if (v.get("balance") or 0) > 0 or (v.get("totalSupply") or 0) > 0]
    print("VAULTS_WITH_SUPPLY_OR_BALANCE", len(nz))
    for row in sorted(nz, key=lambda x: -(x[6] or 0))[:60]:
        print("NZ", json.dumps(row))

if __name__ == "__main__":
    main()
