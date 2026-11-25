# Інструменти та версії

| Інструмент | Версія | Примітка |
|---|---|---|
| Docker | 27.2.1 | |
| Docker Compose (standalone `docker-compose`) | 2.29.7 | плагіна `docker compose` немає — використовується `docker-compose` |
| Git | 2.56.0 | |
| Python (venv) | 3.11.14 | 3.14 системний не збирає залежності semgrep 1.86 |
| Semgrep | 1.86.0 | `.venv/bin/semgrep` |
| pytest | 9.2.0 | регресійні e2e-тести |
| PHPUnit | 11.5.58 | phpunit.phar (phar.phpunit.de), юніт-тести валідації |
| PHP CLI | 8.5.11 | хост |
| PHP у контейнері | 8.6.0 | образ `php:8-apache` |
| MariaDB | 10.11.10 | образ |
| nginx | 1.27.3-alpine | образ |
| Trivy | 0.76.2 | SCA образу та файлів, SBOM; бінарник у ~/.local/bin |
| gitleaks | 8.21.2 | сканер секретів; бінарник у ~/.local/bin |
| curl / jq | 8.22.0 / 1.8.2 | відтворювані запити, обробка JSON |
| Burp Suite / ZAP | — | для ручного тріажу; у цій роботі докази зібрано через curl + сирі HTTP-трейси |
