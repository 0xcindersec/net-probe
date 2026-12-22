#!/bin/bash
set -u
OUT=/tmp/out; mkdir -p $OUT/js
echo "### PROBE2 START $(date -u +%FT%TZ)"
curl -sS -m 30 -D $OUT/index.headers -o $OUT/index.html https://app.beefy.finance/
curl -sS -m 20 -D $OUT/version.headers -o $OUT/version.json https://app.beefy.finance/version.json
echo "index $(wc -c < $OUT/index.html) version: $(cat $OUT/version.json)"
ENTRY=$(grep -oE '/assets/js/[^"]+\.js' $OUT/index.html | head -1)
echo "entry=$ENTRY"
curl -sS -m 60 -o $OUT/js/entry.js "https://app.beefy.finance$ENTRY"
echo "entry size $(wc -c < $OUT/js/entry.js)"
echo "### chunk refs"
grep -oE '"[A-Za-z0-9_.-]+-[A-Za-z0-9_-]{8}\.js"|/assets/js/[A-Za-z0-9_.-]+\.js|assets/js/[A-Za-z0-9_.-]+\.js' $OUT/js/entry.js | tr -d '"' | sed 's#^/##; s#^assets#assets#' | sort -u > $OUT/chunks.txt
wc -l $OUT/chunks.txt; head -20 $OUT/chunks.txt
n=0
while read c; do
  case "$c" in assets/js/*) u="https://app.beefy.finance/$c";; *) u="https://app.beefy.finance/assets/js/$c";; esac
  n=$((n+1)); [ $n -gt 80 ] && break
  f=$OUT/js/$(basename $c)
  curl -sS -m 30 -o "$f" "$u" || rm -f "$f"
done < $OUT/chunks.txt
echo "### downloaded js: $(ls $OUT/js | wc -l) files, total $(du -sb $OUT/js | cut -f1) bytes"
echo "### asset manifest / other refs"
grep -oE '/assets/[A-Za-z0-9_./-]+\.(json|wasm|png|svg|css|js)' $OUT/index.html $OUT/js/entry.js | cut -d: -f2 | sort -u | head -40 > $OUT/assets.txt
cat $OUT/assets.txt | head -40
echo "### api endpoints"
for u in https://api.beefy.finance/ https://api.beefy.finance/vaults https://api.beefy.finance/prices https://api.beefy.finance/apy https://api.beefy.finance/offchain-rewards/active https://api.beefy.finance/articles/latest https://data.beefy.finance/api/v1 https://clm-api.beefy.finance/ https://merkl-api.beefy.finance/ https://databarn.beefy.finance/api/v1 https://cctp-relay.beefy.com/; do
  code=$(curl -sS -m 15 -D /tmp/h -o /tmp/b -w '%{http_code}' "$u" 2>/dev/null || echo ERR)
  echo "$u -> $code size=$(wc -c < /tmp/b 2>/dev/null) acao=$(grep -i '^access-control-allow-origin' /tmp/h | tr -d '\r' | head -1)"
done
echo "### suspicious paths"
for u in https://app.beefy.finance/_headers https://app.beefy.finance/_redirects https://app.beefy.finance/.env https://app.beefy.finance/config.json https://app.beefy.finance/assets/ https://app.beefy.finance/robots.txt; do
  code=$(curl -sS -m 15 -o /tmp/b -w '%{http_code}' "$u"); echo "$u -> $code ctype=$(file -b --mime-type /tmp/b) size=$(wc -c < /tmp/b) head=$(head -c 80 /tmp/b | tr '\n' ' ')"
done
tar czf /tmp/probe-out.tgz -C /tmp out
ls -la /tmp/probe-out.tgz
echo "### PROBE2 DONE"
