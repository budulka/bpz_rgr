#!/usr/bin/env bash
# Однаковий прогін усіх сканерів «до» і «після» виправлень.
# Використання: ./scripts/scan.sh before|after
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="scans/${1:?before|after}"; mkdir -p "$OUT"
SEMGREP=${SEMGREP:-.venv/bin/semgrep}
IMAGE=rgr-dvwa-app:local

# SAST: загальні набори + власні правила з semgrep-rules/
RULES=(--config p/php --config p/owasp-top-ten)
compgen -G "semgrep-rules/*.yml" >/dev/null && RULES+=(--config semgrep-rules/)
"$SEMGREP" scan "${RULES[@]}" --metrics=off --json -o "$OUT/semgrep.json" app/ || true

# SCA: файли репозиторію + зібраний образ (пакети ОС і PHP) + SBOM
trivy fs --scanners vuln --format json -o "$OUT/trivy-fs.json" app/ || true
docker-compose build dvwa
trivy image --format json -o "$OUT/trivy-image.json" "$IMAGE" || true
trivy image --format cyclonedx -o "$OUT/sbom.cdx.json" "$IMAGE" || true

# Секрети
gitleaks detect --source app/ --no-git --report-format json \
  --report-path "$OUT/gitleaks.json" || true

{ "$SEMGREP" --version; trivy --version | head -1; gitleaks version; } > "$OUT/tool-versions.txt"
echo "Звіти: $OUT/"
