"""V-01..V-03, V-06 — ін'єкція команд ОС (CWE-78/88) і CSRF (CWE-352) у модулі exec.
Тест проходить (зелений), ЯКЩО маркер виконаної команди (`uid=`) відсутній у відповіді.
На невиправленому коді тести падають (червоний) — саме це доводить, що вони ловлять дефект.
"""
import pytest
import requests
from conftest import BASE, set_level, exec_token

# Нешкідливі навантаження, що покривають усі класи метасимволів оболонки.
PAYLOADS = [
    "127.0.0.1; id",          # послідовне виконання
    "127.0.0.1 && id",        # умовне виконання
    "127.0.0.1 | id",         # конвеєр (обхід medium)
    "127.0.0.1|id",           # конвеєр без пробілу (обхід high)
    "127.0.0.1\n id",         # перевід рядка
    "127.0.0.1 $(id)",        # підстановка команди
    "127.0.0.1 `id`",         # підстановка через зворотні лапки
]
LEVELS = ["low", "medium", "high"]


@pytest.mark.parametrize("level", LEVELS)
@pytest.mark.parametrize("payload", PAYLOADS)
def test_cmdi_blocked(session, level, payload):
    """V-01..V-03: інжектована команда не повинна виконуватися на жодному рівні."""
    set_level(session, level)
    token = exec_token(session) or ""
    r = session.post(
        f"{BASE}/vulnerabilities/exec/",
        data={"ip": payload, "Submit": "Submit", "user_token": token},
    )
    assert "uid=" not in r.text, f"команда виконалася на рівні {level} з навантаженням {payload!r}"


@pytest.mark.parametrize("level", LEVELS)
def test_legitimate_ip_still_works(session, level):
    """Позитивний тест: коректна адреса все ще пінгується (виправлення не зламало функцію)."""
    set_level(session, level)
    token = exec_token(session) or ""
    r = session.post(
        f"{BASE}/vulnerabilities/exec/",
        data={"ip": "127.0.0.1", "Submit": "Submit", "user_token": token},
    )
    assert ("PING 127.0.0.1" in r.text) or ("bytes from 127.0.0.1" in r.text), \
        f"легітимний ping зламано на рівні {level}"


@pytest.mark.parametrize("level", LEVELS)
def test_v06_csrf_token_required(session, level):
    """V-06: запит БЕЗ дійсного анти-CSRF токена не повинен виконувати команду."""
    set_level(session, level)
    r = session.post(
        f"{BASE}/vulnerabilities/exec/",
        data={"ip": "127.0.0.1; id", "Submit": "Submit"},  # токен відсутній
        headers={"Origin": "http://evil.example", "Referer": "http://evil.example/"},
        allow_redirects=True,
    )
    assert "uid=" not in r.text, f"CSRF: команда виконалася без токена на рівні {level}"
