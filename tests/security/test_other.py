"""V-04 (upload, CWE-434), V-05 (file inclusion, CWE-98/22), V-07 (SQLi, CWE-89).
Зелений = експлойт заблоковано. На невиправленому коді — червоний.
"""
import re
import pytest
from conftest import BASE, set_level

MARKER = "V04REGMARKER"


def test_v04_php_upload_not_executed(session):
    """V-04: завантажений PHP не має виконуватися сервером (прийматися мають лише зображення)."""
    set_level(session, "low")
    shell = f'<?php echo "{MARKER}:"; echo shell_exec("id"); ?>'
    files = {"uploaded": ("v04reg.php", shell, "image/png")}
    up = session.post(f"{BASE}/vulnerabilities/upload/", data={"Upload": "Upload"}, files=files)

    # Шлях, за яким файл потрапив би за вразливої реалізації:
    r = session.get(f"{BASE}/hackable/uploads/v04reg.php")
    assert f"{MARKER}:uid=" not in r.text, "завантажений PHP було виконано сервером"
    # Додатково: вразливе повідомлення про успіх із оригінальним ім'ям не повинно з'являтися
    assert "v04reg.php succesfully uploaded" not in up.text


def test_v05_fi_lfi_blocked(session):
    """V-05: включення довільного локального файлу має бути заблоковане білим списком."""
    set_level(session, "low")
    r = session.get(f"{BASE}/vulnerabilities/fi/", params={"page": "/etc/passwd"})
    assert "root:x:0:0" not in r.text, "LFI: прочитано /etc/passwd"


def test_v07_sqli_blocked(session):
    """V-07: SQL-ін'єкція UNION не повинна повертати хеші паролів із таблиці users."""
    set_level(session, "low")
    r = session.get(
        f"{BASE}/vulnerabilities/sqli/",
        params={"id": "' UNION SELECT user, password FROM users-- -", "Submit": "Submit"},
    )
    assert not re.search(r"Surname: [0-9a-f]{32}", r.text), "SQLi: витягнуто MD5-хеші паролів"


def test_v07_sqli_legitimate_lookup_works(session):
    """Позитивний тест: звичайний запит id=1 все ще повертає користувача."""
    set_level(session, "low")
    r = session.get(
        f"{BASE}/vulnerabilities/sqli/",
        params={"id": "1", "Submit": "Submit"},
    )
    assert "First name:" in r.text, "легітимний запит SQLi-форми зламано"
