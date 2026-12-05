# РГР: аудит захищеності DVWA (варіант 23, профіль «Ін'єкції команд ОС», CWE-78)

Ціль: [DVWA](https://github.com/digininja/DVWA) @ `502ac150ce37c20ca6e04cab7c5ca959f315f2d0`
(вихідний код у `app/`, `.git` видалено; виправлення — теж у `app/`).

## Стенд (ізольований)

```bash
docker-compose up -d --build     # http://127.0.0.1:8080/setup.php → Create / Reset Database
docker-compose down              # після сеансу; down -v — повне скидання БД
```
Мережа `backend` — `internal: true` (без виходу назовні); порт 8080 лише на 127.0.0.1.
Вхід: `admin` / `password`. Докази ізоляції — `evidence/isolation/`.

## Інструменти

```bash
python3.11 -m venv .venv && .venv/bin/pip install semgrep==1.86.0 pytest requests beautifulsoup4 python-docx matplotlib
# trivy 0.76.2, gitleaks 8.21.2 — бінарники у ~/.local/bin; PHPUnit — phpunit.phar (phar.phpunit.de)
```
Версії — `docs/tools.md`.

## Сканування «до / після»

```bash
./scripts/scan.sh before    # базова лінія (scans/before/)
# ... виправлення ...
./scripts/scan.sh after     # scans/after/
```
Власне правило CWE-78: `semgrep-rules/php-os-command-injection.yml` (+ `--test` фікстура).

## Відтворення вразливостей (лише 127.0.0.1)

```bash
for v in 01 02 03 04 05 06 07; do ./scripts/reproduce/v$v.sh; done   # нешкідливі команди (id)
```

## Тести (регресія «червоний → зелений»)

```bash
.venv/bin/pytest tests/security -q                          # e2e, 31 тест
php phpunit.phar --no-configuration tests/unit              # юніт, 20 тестів
```

## Звіт

```bash
cd report && ../.venv/bin/python build_report.py toc.json   # report.docx
../.venv/bin/python make_toc.py                             # номери сторінок змісту → toc.json (повторити збірку)
libreoffice --headless --convert-to pdf report.docx         # report.pdf (41 с.: 22 с. основна частина + додатки А–Д)
```
Рисунки — `report/figures/` (DFD, дерево атак, діаграма «до/після»).

## Результати

| Метрика | До | Після |
|---|---|---|
| Власне правило Semgrep (CWE-78) | 6 | 0 |
| Усього Semgrep | 64 | 44 |
| Підтверджені експлойти (V-01…V-07) | 7 | 0 |
| Регресійні тести | 14 падінь | 31/31 + 20/20 |
| CI-gate (блок на HIGH) | червоний (exit 1) | зелений (exit 0) |

CI: `.github/workflows/security-gate.yml`. Фінальний тег: `rgr-final`.

Репозиторій: https://github.com/budulka/bpz_rgr · виконав: Хорошун Павло, ІП-33.
