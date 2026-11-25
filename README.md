# РГР: аудит захищеності DVWA (варіант 23, профіль «Ін'єкції команд ОС»)

Ціль: [DVWA](https://github.com/digininja/DVWA) @ `502ac150ce37c20ca6e04cab7c5ca959f315f2d0` (вихідний код у `app/`, `.git` видалено).

## Стенд

```bash
docker-compose up -d --build     # http://127.0.0.1:8080/setup.php → Create / Reset Database
docker-compose down              # після сеансу;  down -v — повне скидання БД
```

Мережа `backend` — `internal: true` (контейнери без виходу назовні); порт 8080 опубліковано лише на 127.0.0.1.
Вхід: `admin` / `password` (дефолт DVWA).

## Структура
Див. `RGR_plan.md` §1.3.

## Інструменти

```bash
python3.11 -m venv .venv && .venv/bin/pip install semgrep==1.86.0 pytest requests beautifulsoup4
./scripts/scan.sh before     # або after; звіти → scans/<етап>/
```
Версії — `docs/tools.md`. Докази ізоляції — `evidence/isolation/`.
