#!/bin/bash
set -u
echo "### PROBE START $(date -u +%FT%TZ)"
echo "### DNS"
for h in app.beefy.finance beefy.finance api.beefy.finance data.beefy.finance; do echo "-- $h"; getent ahosts $h | head -4; done
echo "### HEAD app.beefy.finance"
curl -sS -m 30 -D - -o /tmp/index.html https://app.beefy.finance/ | head -60
echo "### SIZE index: $(wc -c < /tmp/index.html)"
head -c 2500 /tmp/index.html; echo
echo "### version.json"
curl -sS -m 20 -D - https://app.beefy.finance/version.json | head -30; echo
echo "### _headers"
curl -sS -m 20 -o /tmp/h.txt -w "status=%{http_code} size=%{size_download}\n" https://app.beefy.finance/_headers; head -c 1200 /tmp/h.txt; echo
echo "### http->https"
curl -sS -m 20 -I http://app.beefy.finance/ | head -12
echo "### script srcs"
grep -oE 'src="[^"]+"' /tmp/index.html | head -10
echo "### fetch scripts (sizes + pattern counts, values masked)"
i=0
for s in $(grep -oE '/assets/[^"]+\.js' /tmp/index.html | sort -u | head -6); do
  i=$((i+1)); f=/tmp/s$i.js
  curl -sS -m 40 -o $f "https://app.beefy.finance$s"
  echo "-- $s size=$(wc -c < $f) sha256=$(sha256sum $f | cut -c1-16)"
  for pat in 'api\.beefy\.finance' 'tenderly' 'walletconnect' 'projectId' 'apiKey' 'alchemy' 'infura' 'VITE_' 'databarn' 'clm-api' 'merkl-api' 'cctp-relay' 'secret' '0x[0-9a-fA-F]\{40\}'; do
    c=$(grep -oE "$pat" $f | wc -l); echo "   pat $pat count=$c"
  done
  grep -oE 'https://[a-zA-Z0-9._-]+\.beefy\.[a-z]+[a-zA-Z0-9/._-]*' $f | sort -u | head -25
done
echo "### api endpoints status"
for u in https://api.beefy.finance/ https://api.beefy.finance/vaults https://data.beefy.finance/api https://clm-api.beefy.finance/ https://merkl-api.beefy.finance/ https://databarn.beefy.finance/api/v1 https://cctp-relay.beefy.com/; do
  code=$(curl -sS -m 15 -o /tmp/b -w '%{http_code}' "$u" 2>/dev/null || echo ERR); echo "$u -> $code size=$(wc -c < /tmp/b 2>/dev/null)"
done
echo "### PROBE DONE"
