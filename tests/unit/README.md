# Юніт-тести (PHPUnit)

Тестується `net_validate_ip()` — ядро виправлення CWE-78/CWE-88 (модуль exec).

```bash
curl -sSL -o phpunit.phar https://phar.phpunit.de/phpunit-11.phar   # PHPUnit 11 (PHP ≥ 8.2)
php phpunit.phar --no-configuration tests/unit
```

`data provider` `maliciousInputs` містить усі класи метасимволів оболонки та варіанти,
що обходили чорні списки medium/high, — усі мають відхилятися.
