#!/usr/bin/env bash
# scripts/e2e_smoke.sh — End-to-end smoke test for PACS++ stack
# Usage: ./scripts/e2e_smoke.sh [BASE_URL]
# Example: ./scripts/e2e_smoke.sh http://localhost:8000

set -euo pipefail

BASE="${1:-http://localhost:8000}"
USER="${SMOKE_USER:-dr.nam}"
PASS="${SMOKE_PASS:-doctor123}"

fail() { echo "FAIL: $1"; exit 1; }
ok() { echo "OK: $1"; }

echo "=== PACS++ E2E Smoke ==="
echo "BASE=$BASE"

# 1. Health
HEALTH=$(curl -sf "$BASE/health" || fail "health unreachable")
echo "$HEALTH" | grep -q '"status"' || fail "health bad body"
ok "health"

# 2. Login
LOGIN=$(curl -sf -X POST "$BASE/api/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"$USER\",\"password\":\"$PASS\"}" || fail "login")
TOKEN=$(echo "$LOGIN" | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null || true)
[ -n "$TOKEN" ] || fail "no access_token"
ok "login ($USER)"

# 3. Worklist
curl -sf -H "Authorization: Bearer $TOKEN" "$BASE/api/worklist?page_size=5" >/dev/null \
  || fail "worklist"
ok "worklist"

# 4. Ask — semantic search
ASK=$(curl -sf -X POST "$BASE/api/ask" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"tổn thương phổi dạng nốt"}' || fail "ask semantic")
echo "$ASK" | python3 -c "
import sys, json
d = json.load(sys.stdin)
assert d.get('intent') == 'SEMANTIC', d
assert len(d.get('rag_results', [])) >= 1, 'no rag_results'
" || fail "ask semantic body"
ok "ask semantic (rag_results>=1)"

# 5. Ask — refusal
REF=$(curl -sf -X POST "$BASE/api/ask" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"có phải ung thư không"}' || fail "ask refusal")
echo "$REF" | python3 -c "
import sys, json
d = json.load(sys.stdin)
assert d.get('refused') is True, d
" || fail "ask refusal body"
ok "ask refusal"

# 6. Stats
curl -sf -H "Authorization: Bearer $TOKEN" "$BASE/api/stats" >/dev/null \
  || fail "stats"
ok "stats"

echo "=== ALL PASSED ==="
