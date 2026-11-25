#!/usr/bin/env bash
# Спільні функції для скриптів відтворення вразливостей DVWA.
# УВАГА: усі запити — ВИКЛЮЧНО на локальний ізольований стенд 127.0.0.1:8080.
# Команди в корисних навантаженнях — нешкідливі (id / whoami / маркер).
set -euo pipefail

BASE="http://127.0.0.1:8080"
# Перевірка, що ціль — лише localhost (захист від випадкового запуску проти чужої системи).
case "$BASE" in
  http://127.0.0.1:8080|http://localhost:8080) ;;
  *) echo "ВІДМОВА: дозволено лише 127.0.0.1:8080" >&2; exit 2;;
esac

USER="${DVWA_USER:-admin}"
PASS="${DVWA_PASS:-password}"

# login <jarfile> — логіниться й зберігає cookie у вказаний jar
login() {
  local jar="$1"
  rm -f "$jar"
  local tok
  tok=$(curl -s -c "$jar" "$BASE/login.php" | grep -oP "user_token'[^>]*value='\K[0-9a-f]+")
  curl -s -b "$jar" -c "$jar" \
    --data-urlencode "username=$USER" --data-urlencode "password=$PASS" \
    --data-urlencode "Login=Login" --data-urlencode "user_token=$tok" \
    "$BASE/login.php" -o /dev/null
}

# set_level <jarfile> <low|medium|high|impossible>
set_level() {
  local jar="$1" lvl="$2"
  # Оновлюємо cookie security у jar напряму (DVWA читає його на кожному запиті).
  curl -s -b "$jar" -c "$jar" "$BASE/security.php" -o /dev/null
  if grep -q $'\tsecurity\t' "$jar"; then
    sed -i "s/\(\tsecurity\t\).*/\1$lvl/" "$jar"
  else
    local domain=$(grep -oP '^#?HttpOnly_\K[^\t]+' "$jar" | head -1)
    printf '%s\tFALSE\t/\tFALSE\t0\tsecurity\t%s\n' "$domain" "$lvl" >> "$jar"
  fi
}

# token <jarfile> <path> — дістає user_token зі сторінки (для impossible/medium exec)
page_token() {
  local jar="$1" path="$2"
  curl -s -b "$jar" "$BASE$path" | grep -oP "user_token'[^>]*value='\K[0-9a-f]+" | head -1
}
