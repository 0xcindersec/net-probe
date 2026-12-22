#!/bin/bash
set -u
OUT=/tmp/out; mkdir -p $OUT
echo "### PROBE3 START $(date -u +%FT%TZ)"
echo "### redirect edge cases"
for u in \
 'https://app.beefy.finance//evil.com' \
 'https://app.beefy.finance/%2F%2Fevil.com' \
 'https://app.beefy.finance/bsc/vault/0x1234' \
 'https://app.beefy.finance/foo/vault/%2F%2Fevil.com' \
 'https://app.beefy.finance/vault/https%3A%2F%2Fevil.com' \
 'https://app.beefy.finance/vault/..%2f..%2fevil' \
 'https://app.beefy.finance/bsc' \
 'https://app.beefy.finance/polygon/vault/0xabc' \
 'https://app.beefy.finance/%2f%2fevil.com/vault/0xabc' \
 'https://app.beefy.finance/\\evil.com' \
 'https://app.beefy.finance/%5C%5Cevil.com' ; do
  echo "-- $u"
  curl -sS -m 20 --path-as-is -o /tmp/b -D /tmp/h -w 'code=%{http_code} redirect=%{redirect_url} size=%{size_download}\n' "$u" || echo ERR
  grep -iE '^(location|x-frame-options|content-type|content-security-policy):' /tmp/h | tr -d '\r' | cut -c1-200
done
echo "### DoH records"
for n in reports-collect.beefy.rodeo beefy.rodeo app.beefy.finance app.beefy.com; do
  echo "-- $n A"; curl -sS -m 15 -H 'accept: application/dns-json' "https://cloudflare-dns.com/dns-query?name=$n&type=A" | head -c 500; echo
  echo "-- $n CNAME"; curl -sS -m 15 -H 'accept: application/dns-json' "https://cloudflare-dns.com/dns-query?name=$n&type=CNAME" | head -c 500; echo
  echo "-- $n NS"; curl -sS -m 15 -H 'accept: application/dns-json' "https://cloudflare-dns.com/dns-query?name=$n&type=NS" | head -400; echo
done
echo "### reports-collect http"
curl -sS -m 20 -D - -o /tmp/b https://reports-collect.beefy.rodeo/csp/app | head -20; echo "body:"; head -c 300 /tmp/b; echo
curl -sS -m 20 -D - -o /tmp/b https://reports-collect.beefy.rodeo/ | head -15; echo "body:"; head -c 300 /tmp/b; echo
echo "### sourcemaps/assets"
for p in /assets/js/entry-index-D_6AAfCY.js.map /assets/index-rI8xjnuV.css.map /assets/js/entry-index-D_6AAfCY.js /assets/index-rI8xjnuV.css /favicon.ico /manifest.json /robots.txt; do
  echo "-- $p"; curl -sS -m 20 -D /tmp/h -o /tmp/b -w 'code=%{http_code} size=%{size_download} ctype=%{content_type}\n' "https://app.beefy.finance$p"; grep -iE '^(cache-control|x-frame-options|x-content-type-options|content-security-policy|access-control-allow-origin):' /tmp/h | tr -d '\r' | cut -c1-160
done
echo "### api payload samples"
for u in https://api.beefy.finance/articles/latest https://api.beefy.finance/offchain-rewards/active; do
  echo "-- $u"; curl -sS -m 20 "$u" | head -c 1500; echo
done
echo "### OPTIONS preflight on app"
curl -sS -m 20 -X OPTIONS -D - -o /dev/null -H 'Origin: https://evil.com' -H 'Access-Control-Request-Method: GET' https://app.beefy.finance/ | head -15
echo "### PROBE3 DONE"
