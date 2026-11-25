"""Фікстури для регресійних тестів «чорної скриньки» проти ізольованого стенда DVWA.
УВАГА: лише локальний стенд 127.0.0.1:8080; корисні навантаження — нешкідливі (id).
"""
import re
import pytest
import requests

BASE = "http://127.0.0.1:8080"
USER = "admin"
PASS = "password"

assert BASE in ("http://127.0.0.1:8080", "http://localhost:8080"), "дозволено лише localhost"


def _login(s: requests.Session) -> None:
    page = s.get(f"{BASE}/login.php").text
    m = re.search(r"user_token'[^>]*value='([0-9a-f]+)'", page)
    token = m.group(1) if m else ""
    s.post(
        f"{BASE}/login.php",
        data={"username": USER, "password": PASS, "Login": "Login", "user_token": token},
    )


@pytest.fixture
def session() -> requests.Session:
    s = requests.Session()
    _login(s)
    return s


def set_level(s: requests.Session, level: str) -> None:
    """Встановлює рівень безпеки DVWA через cookie `security`."""
    s.get(f"{BASE}/security.php")
    s.cookies.set("security", level, domain="127.0.0.1", path="/")


def exec_token(s: requests.Session):
    """Повертає user_token зі сторінки exec (None, якщо форма без токена — вразливий стан)."""
    page = s.get(f"{BASE}/vulnerabilities/exec/").text
    m = re.search(r"user_token'[^>]*value='([0-9a-f]+)'", page)
    return m.group(1) if m else None
