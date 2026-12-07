#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор звіту РГР (варіант 23) у форматі .docx за ДСТУ 3008:2015.
Запуск: python build_report.py [toc.json]
Два проходи: 1) без номерів сторінок у змісті; 2) з реальними номерами (toc.json).
"""
import sys, json, os
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
SERIF = "Times New Roman"   # LibreOffice підставляє Liberation Serif (метричний клон)
MONO = "Liberation Mono"
toc_pages = {}
if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
    toc_pages = json.load(open(sys.argv[1]))

doc = Document()

# ---------- базовий стиль ----------
st = doc.styles["Normal"]
st.font.name = SERIF
st.font.size = Pt(14)
st._element.rPr.rFonts.set(qn("w:eastAsia"), SERIF)
pf = st.paragraph_format
pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
pf.space_after = Pt(0); pf.space_before = Pt(0)

# ---------- сторінка A4 + поля 25/10/20/20 ----------
sec = doc.sections[0]
sec.page_height = Mm(297); sec.page_width = Mm(210)
sec.left_margin = Mm(25); sec.right_margin = Mm(10)
sec.top_margin = Mm(20); sec.bottom_margin = Mm(20)

def _set_run(r, size=14, bold=False, italic=False, mono=False, color=None):
    r.font.name = MONO if mono else SERIF
    r._element.rPr.rFonts.set(qn("w:eastAsia"), MONO if mono else SERIF)
    r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
    if color: r.font.color.rgb = RGBColor(*color)

def para(text="", align="just", size=14, bold=False, italic=False, first_indent=True,
         space_after=0, space_before=0):
    p = doc.add_paragraph()
    al = {"just": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER,
          "left": WD_ALIGN_PARAGRAPH.LEFT, "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    p.alignment = al
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    if first_indent and align == "just":
        p.paragraph_format.first_line_indent = Mm(10)
    if text:
        r = p.add_run(text); _set_run(r, size, bold, italic)
    return p

HEADINGS = []  # (level, number, title, bookmark)
_bk = [0]
def heading(title, level=1, number=None, pagebreak=False, toc=True):
    if pagebreak:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(6)
    full = (f"{number} {title}" if number else title)
    if level == 1:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if not number else WD_ALIGN_PARAGRAPH.LEFT
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Mm(10)
    r = p.add_run((full if number else title).upper() if level == 1 and not number else full)
    _set_run(r, 14, bold=True)
    if toc:
        HEADINGS.append((level, number, title))
    return p

def bullet(text, size=14):
    p = doc.add_paragraph(style=None)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.left_indent = Mm(10)
    p.paragraph_format.first_line_indent = Mm(-5)
    r = p.add_run("– " + text); _set_run(r, size)
    return p

def code_block(text, size=9):
    for line in text.split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        p.paragraph_format.left_indent = Mm(5)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(line if line else " "); _set_run(r, size, mono=True)

_tabnum = {}
def table_caption(num, text):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_before = Pt(6)
    r = p.add_run(f"Таблиця {num} — {text}"); _set_run(r, 14)

def add_table(rows, header=True, widths=None, size=11, fixed=False):
    t = doc.add_table(rows=0, cols=len(rows[0]))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    if fixed and widths:   # жорстка сітка колонок (LibreOffice ігнорує лише ширини клітинок)
        t.autofit = False
        for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(int(Mm(w).twips)))
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, val in enumerate(row):
            cells[j].text = ""
            pr = cells[j].paragraphs[0]
            pr.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
            rr = pr.add_run(str(val)); _set_run(rr, size, bold=(header and i == 0))
            if widths and j < len(widths):
                cells[j].width = Mm(widths[j])
    return t

_fignum = {}
def figure(path, num, caption, width_mm=160):
    from docx.shared import Mm as _Mm
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = True   # підпис не відривається від рисунка
    p.add_run().add_picture(path, width=_Mm(width_mm))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(6)
    r = c.add_run(f"Рисунок {num} — {caption}"); _set_run(r, 14)

def page_number_footer():
    for s in doc.sections:
        fp = s.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = fp.add_run()
        fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = "PAGE"
        fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "end")
        run._r.append(fld1); run._r.append(instr); run._r.append(fld2)
        _set_run(run, 12)

# ===================== ТИТУЛЬНИЙ АРКУШ =====================
def title_page():
    for t, sz, sp in [("МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ",12,0),
                      ("НАЦІОНАЛЬНИЙ ТЕХНІЧНИЙ УНІВЕРСИТЕТ УКРАЇНИ",12,0),
                      ("«КИЇВСЬКИЙ ПОЛІТЕХНІЧНИЙ ІНСТИТУТ ІМЕНІ ІГОРЯ СІКОРСЬКОГО»",12,6)]:
        p = para(t, align="center", size=sz, bold=True, first_indent=False, space_after=sp)
    para("Кафедра інформатики та програмної інженерії", align="center", first_indent=False, space_after=0)
    para("Дисципліна «Безпека програмного забезпечення»", align="center", first_indent=False)
    for _ in range(4): para("", first_indent=False)
    para("РОЗРАХУНКОВО-ГРАФІЧНА РОБОТА", align="center", size=16, bold=True, first_indent=False, space_before=12)
    para("на тему:", align="center", first_indent=False)
    para("«Аудит захищеності програмного застосунку»", align="center", size=16, bold=True, first_indent=False)
    para("Варіант 23: DVWA · PHP · профіль «Ін'єкції команд ОС» (CWE-78)",
         align="center", size=14, italic=True, first_indent=False, space_after=6)
    for _ in range(5): para("", first_indent=False)
    para("Виконав: студент групи ІП-33", align="right", first_indent=False)
    para("Хорошун Павло", align="right", first_indent=False)
    para("Перевірив: ________________________", align="right", first_indent=False, space_before=6)
    for _ in range(4): para("", first_indent=False)
    para("Київ — 2026", align="center", first_indent=False)

title_page()

# ===================== ЗМІСТ =====================
doc.add_page_break()
hp = doc.add_paragraph(); hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = hp.add_run("ЗМІСТ"); _set_run(r, 14, bold=True)
TOC_ITEMS = [
    (1, None, "ВСТУП"),
    (1, "1", "ОПИС СИСТЕМИ ТА МОДЕЛЬ ЗАГРОЗ"),
    (2, "1.1", "Опис системи, активи та актори"),
    (2, "1.2", "Діаграма потоків даних (DFD)"),
    (2, "1.3", "Аналіз загроз за STRIDE"),
    (2, "1.4", "Оцінювання ризиків (CVSS v3.1) та реєстр ризиків"),
    (2, "1.5", "Дерево атак"),
    (1, "2", "АВТОМАТИЗОВАНИЙ АНАЛІЗ І ТРІАЖ"),
    (2, "2.1", "Власне правило Semgrep (CWE-78)"),
    (2, "2.2", "Конфігурація сканування; SCA та секрети"),
    (2, "2.3", "Зведені результати та методика тріажу"),
    (1, "3", "РУЧНЕ ПІДТВЕРДЖЕННЯ ВРАЗЛИВОСТЕЙ"),
    (1, "4", "УСУНЕННЯ ТА РЕГРЕСІЙНІ ТЕСТИ"),
    (2, "4.1", "Підхід до усунення ін'єкцій команд"),
    (2, "4.2", "Усунення інших вразливостей"),
    (2, "4.3", "Регресійні тести (червоний → зелений)"),
    (2, "4.4", "Повторний прогін сканерів і CI-gate"),
    (1, "5", "РЕКОМЕНДАЦІЇ ТА ПЛАН УСУНЕННЯ"),
    (1, None, "ВИСНОВКИ"),
    (1, None, "ПЕРЕЛІК ПОСИЛАНЬ"),
    (1, None, "ДОДАТКИ"),
    (2, "А", "Модель загроз: STRIDE і реєстр ризиків"),
    (2, "Б", "Конфігурації інструментів і середовища"),
    (2, "В", "Зведення звітів сканування, тріаж і докази"),
    (2, "Г", "Лістинги виправлень"),
    (2, "Д", "Лістинги регресійних тестів"),
]
APPX = ("А", "Б", "В", "Г", "Д")
for lvl, num, title in TOC_ITEMS:
    key = (num or title)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    if lvl == 2: p.paragraph_format.left_indent = Mm(8)
    label = (f"Додаток {num}. {title}" if num in APPX else f"{num} {title}" if num else title)
    tab = p.paragraph_format
    r = p.add_run(label); _set_run(r, 14, bold=(lvl == 1))
    pg = toc_pages.get(key, "")
    r2 = p.add_run(f"\t{pg}"); _set_run(r2, 14)
    # right tab with dots
    from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
    p.paragraph_format.tab_stops.add_tab_stop(Mm(170), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

page_number_footer()

# ===================== ВСТУП =====================
heading("Вступ", level=1, pagebreak=True)
para("Мета роботи — провести аудит захищеності веб-застосунку DVWA (Damn Vulnerable "
     "Web Application) за профілем варіанта 23 «Ін'єкції команд ОС» (CWE-78), а саме: "
     "побудувати модель загроз, виконати автоматизований аналіз із власним правилом SAST, "
     "вручну підтвердити вразливості з доказом експлуатованості, усунути їх із регресійними "
     "тестами та повторним прогоном інструментів, і сформулювати рекомендації щодо захисту в глибину.")
para("Об'єкт аудиту — DVWA, зафіксований коміт репозиторію "
     "502ac150ce37c20ca6e04cab7c5ca959f315f2d0; технологічний стек — PHP (образ php:8-apache, "
     "PHP 8.6 у контейнері), веб-сервер Apache з mod_php, СУБД MariaDB 10.11.10, зворотний "
     "проксі nginx 1.27.3. Головний модуль у фокусі — vulnerabilities/exec/ (сторінка «Command "
     "Injection»), де користувацький ввід конкатенується у рядок команди ping і передається "
     "оболонці через shell_exec().")
para("Обсяг і межі (scope). У фокусі: модуль exec (усі рівні безпеки low/medium/high та "
     "еталонний impossible), а також суміжні шляхи до виконання коду/команд на сервері — "
     "upload (CWE-434) і fi (CWE-98/22), ланцюжок CSRF→CMDi (CWE-352), SQL-ін'єкція (CWE-89) "
     "та ядро застосунку (вхід, сесії, конфігурація, phpinfo.php). Поза scope з обґрунтуванням "
     "залишено суто клієнтські модулі (xss_d, csp, javascript) та CAPTCHA (залежить від "
     "зовнішнього сервісу, недоступного в ізоляції). Рівень безпеки, на якому проводився аудит "
     "кожного модуля, зафіксовано у відповідних розділах.")
para("Ізольоване середовище. Стенд піднято у Docker Compose: сервіс застосунку та БД під'єднані "
     "до внутрішньої мережі backend з прапорцем internal: true (немає маршруту назовні), доступ "
     "лише через проксі, опублікований на 127.0.0.1:8080. Ізоляція критична саме для цього "
     "профілю: успішна ін'єкція команд означає виконання довільних команд у контейнері, тож "
     "відсутність вихідного маршруту унеможливлює зворотні з'єднання. Усі корисні навантаження — "
     "нешкідливі (id, whoami), усі дані на доказах — синтетичні, усі запити — лише на 127.0.0.1 "
     "(ст. 361–363-1 ККУ дотримано).")
para("Методологія: моделювання загроз за STRIDE та деревами атак; оцінювання ризиків за CVSS "
     "v3.1; класифікація за CWE та OWASP Top 10 2021 (A03:2021 Injection); SAST (Semgrep із "
     "власним taint-правилом), SCA (Trivy: файли та Docker-образ, SBOM CycloneDX), сканування "
     "секретів (gitleaks); регресійне тестування (PHPUnit — юніт-тести валідації, pytest — "
     "«чорна скринька» проти стенда) за схемою «червоний → зелений»; quality gate у CI з "
     "блокуванням складання за наявності знахідок рівня HIGH.")
table_caption("1", "Інструменти та версії")
add_table([
    ["Інструмент","Версія","Призначення"],
    ["Docker / docker-compose","27.2.1 / 2.29.7","ізольований стенд"],
    ["Semgrep","1.86.0","SAST + власне правило CWE-78"],
    ["Trivy","0.76.2","SCA образу та файлів, SBOM"],
    ["gitleaks","8.21.2","сканування секретів"],
    ["PHP CLI / контейнер","8.5.11 / 8.6.0","php -l, виконання застосунку"],
    ["PHPUnit","11.5.58","юніт-тести валідації"],
    ["pytest / requests","9.2.0 / 2.34","регресійні e2e-тести"],
    ["curl, jq","8.22.0, 1.8.2","відтворювані запити, обробка JSON"],
], widths=[55,30,75])
para("Структура репозиторію містить: app/ — код DVWA з виправленнями; semgrep-rules/ — власне "
     "правило; scans/{before,after}/ — сирі звіти сканерів; triage/findings.csv — зведений "
     "тріаж; threat-model/ — модель загроз; evidence/ — докази; tests/ — юніт- і e2e-тести; "
     "scripts/ — scan.sh і скрипти відтворення; .github/workflows/ — CI-gate. Репозиторій: "
     "https://github.com/budulka/bpz_rgr, тег rgr-final (див. висновки).")

# ===================== РОЗДІЛ 1 =====================
heading("Опис системи та модель загроз", level=1, number="1", pagebreak=True)
heading("Опис системи, активи та актори", level=2, number="1.1")
para("DVWA — навчальний застосунок із навмисними вразливостями. Кожен вразливий модуль має "
     "чотири реалізації: low (без захисту), medium і high («захист» чорними списками, що "
     "обходяться), impossible (еталонна безпечна реалізація). Активну реалізацію визначає рівень "
     "безпеки, збережений у cookie security — тобто вибір рівня захисту фактично перебуває під "
     "контролем клієнта (окрема загроза T-11). Автентифікація — форма входу (дефолт admin/"
     "password); паролі в таблиці users зберігаються як MD5 без солі.")
para("Механізм профілю. У модулі exec рядок команди формується конкатенацією: "
     "shell_exec('ping -c 4 ' . $target), де $target = $_REQUEST['ip']. Оскільки викликається "
     "оболонка /bin/sh, метасимволи (;, |, ||, &, $(), зворотні лапки, %0a) інтерпретуються як "
     "керівні, що й дає ін'єкцію команд. Ключова межа довіри — між рядком у PHP і кодом, що "
     "виконується оболонкою.")
table_caption("1.1", "Активи")
add_table([
    ["ID","Актив","Розташування","C/I/A"],
    ["A-01","Можливість виконувати команди ОС","контейнер dvwa (www-data)","C,I,A"],
    ["A-02","Облікові дані користувачів (MD5)","MariaDB, dvwa.users","C"],
    ["A-03","Сесії (PHPSESSID)","файли сесій PHP","C,I"],
    ["A-04","Секрети конфігурації (пароль БД)","config/config.inc.php","C"],
    ["A-05","Файлова система застосунку","контейнер, hackable/uploads","I"],
    ["A-06","Доступність сервісу","—","A"],
    ["A-07","Внутрішня мережа стенда","мережа backend","C,I"],
], widths=[14,56,60,20])
para("Актори: анонімний відвідувач; автентифікований користувач із низькими правами; сторонній "
     "сайт (для CSRF); зловмисник, що вже виконує команди в контейнері (бічне переміщення до БД).",
     space_before=4)

heading("Діаграма потоків даних (DFD)", level=2, number="1.2")
para("На рисунку 1.1 наведено DFD рівня 1. Зовнішні сутності: E1 браузер користувача, E2 "
     "сторонній сайт. Процеси: P1 nginx-проксі, P2 PHP-застосунок DVWA, P3 оболонка /bin/sh→ping "
     "(окремий процес). Сховища: DS1 MariaDB, DS2 файли сесій, DS3 hackable/uploads, DS4 "
     "config.inc.php. Виділено ключовий потік P2→P3 (рядок команди з даними користувача) та "
     "межу довіри TB-3 «PHP | оболонка ОС», яку перетинають недовірені дані.")
figure(os.path.join(FIG,"dfd.png"), "1.1", "Діаграма потоків даних рівня 1 (межа TB-3 — PHP | оболонка ОС)")

heading("Аналіз загроз за STRIDE", level=2, number="1.3")
para("Застосовано STRIDE до кожного елемента DFD. Нижче (таблиця 1.2) — ключові загрози "
     "профілю; повний перелік T-01…T-24 наведено у Додатку А.")
table_caption("1.2", "Ключові загрози за STRIDE (витяг)")
add_table([
    ["ID","Елемент","STRIDE","Загроза","CWE"],
    ["T-01","DF P2→P3","T","Метасимволи у ip змінюють структуру команди оболонки","CWE-78"],
    ["T-02","P3","E","Виконання довільних команд ОС від www-data (підтв. uid=33)","CWE-78"],
    ["T-03","P3","I","Читання config.inc.php / /etc/passwd через інжекцію","CWE-78→200"],
    ["T-05","P2 exec","T","Інжекція аргументів ping (опції замість адреси)","CWE-88"],
    ["T-07","E2→P2","S","CSRF: сторонній сайт надсилає форму exec з ін'єкцією","CWE-352"],
    ["T-08","DS3+P2","E","Завантажений PHP-файл виконується сервером (webshell)","CWE-434"],
    ["T-09","P2 fi","E/I","Включення довільного файлу (LFI/RFI)","CWE-98/22"],
    ["T-17","P2 medium","T","Неповний денілист (видаляє лише && і ;)","CWE-184"],
    ["T-18","P2 high","T","Денілист видаляє '| ' але не голий '|'","CWE-184"],
    ["T-20","P2 sqli","I/T","SQL-ін'єкція: читання users/guestbook","CWE-89"],
], widths=[14,22,16,76,22], size=10)

heading("Оцінювання ризиків (CVSS v3.1) та реєстр ризиків", level=2, number="1.4")
para("Для ін'єкції команд після автентифікації вектор обґрунтовано так: AV:N (доступ мережею), "
     "AC:L (тривіально), PR:L (потрібен вхід до DVWA, але обліковий запис низькопривілейований), "
     "UI:N, S:C (вплив виходить за межі компонента PHP — на ОС контейнера й далі на БД), "
     "C:H/I:H/A:H. Підсумок CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H = 9.9 (Critical). Для "
     "ланцюжка CSRF→CMDi PR:N/UI:R дає 9.6; для SQLi S:U/A:N — 8.1. Повний реєстр R-01…R-18 — "
     "у Додатку А; витяг — у таблиці 1.3.")
table_caption("1.3", "Реєстр ризиків (витяг)")
add_table([
    ["ID","Ризик","CVSS","Рівень","Рішення","→"],
    ["R-01","CMDi exec/low (CWE-78)","9.9","Critical","mitigate","V-01"],
    ["R-02","Обхід денілиста medium","9.9","Critical","mitigate","V-02"],
    ["R-03","Обхід денілиста high","9.9","Critical","mitigate","V-03"],
    ["R-04","Webshell upload (CWE-434)","9.9","Critical","mitigate","V-04"],
    ["R-05","File inclusion (CWE-98/22)","9.9","Critical","mitigate","V-05"],
    ["R-06","CSRF→CMDi (CWE-352)","9.6","Critical","mitigate","V-06"],
    ["R-07","SQLi (CWE-89)","8.1","High","mitigate","V-07"],
    ["R-08","MD5 без солі (CWE-916)","6.5","Medium","mitigate","V-07/Р.5"],
    ["R-10","Рівень з cookie (CWE-807)","4.3","Medium","accept","Р.5"],
    ["R-16","Бічне переміщення до БД","9.9","Critical","mitigate","V-01/Р.5"],
], widths=[14,66,16,24,26,16], size=10)

heading("Дерево атак", level=2, number="1.5")
para("Ціль дерева атак (рисунок 1.2) — «виконати довільну команду на сервері DVWA». Кореневий "
     "вузол OR об'єднує чотири шляхи: пряма CMDi у модулі exec, завантаження webshell, "
     "включення файлу, CSRF→CMDi. Для прямої CMDi вузол AND вимагає: автентифікації + рівня "
     "безпеки ≤ high + відповідного обходу фільтра. За реалізації impossible усі гілки стають "
     "недосяжними (валідація октетів).")
figure(os.path.join(FIG,"attack_tree.png"), "1.2", "Дерево атак для цілі «виконати команду на сервері»", width_mm=150)
para("Висновок розділу: топ-ризики (R-01…R-07, R-16) безпосередньо перевіряються на етапах 3–4 "
     "як вразливості V-01…V-07.", space_before=4)

# ===================== РОЗДІЛ 2 =====================
heading("Автоматизований аналіз і тріаж", level=1, number="2", pagebreak=True)
heading("Власне правило Semgrep (CWE-78)", level=2, number="2.1")
para("Розроблено власне taint-правило semgrep-rules/php-os-command-injection.yml. Джерела "
     "(sources) — елементи $_GET/$_POST/$_REQUEST/$_COOKIE; стоки (sinks) — shell_exec, exec, "
     "system, passthru, popen, рядковий proc_open та оператор зворотних лапок; санітайзери — "
     "escapeshellarg(), filter_var(..., FILTER_VALIDATE_IP), власна функція net_validate_ip() "
     "(впроваджена на етапі 4) та ідіом реконструкції адреси з чотирьох октетів (як в "
     "impossible.php). Серйозність ERROR відповідає рівню HIGH для quality gate.")
code_block(
"rules:\n"
"  - id: php-os-command-injection\n"
"    mode: taint\n"
"    languages: [php]\n"
"    severity: ERROR            # HIGH для CI-gate\n"
"    pattern-sources:\n"
"      - pattern: $_GET[...]\n"
"      - pattern: $_POST[...]\n"
"      - pattern: $_REQUEST[...]\n"
"      - pattern: $_COOKIE[...]\n"
"    pattern-sanitizers:\n"
"      - pattern: escapeshellarg(...)\n"
"      - pattern: filter_var(..., FILTER_VALIDATE_IP, ...)\n"
"      - pattern: net_validate_ip(...)\n"
"      - pattern: $O[0] . \".\" . $O[1] . \".\" . $O[2] . \".\" . $O[3]\n"
"    pattern-sinks:\n"
"      - pattern: shell_exec(...)\n"
"      - pattern: system(...)\n"
"      - pattern: proc_open($CMD, ...)\n"
"      - pattern: \"`...`\"\n"
"    metadata: { cwe: CWE-78, owasp: 'A03:2021 - Injection' }")
para("Правило перевірено юніт-тестами semgrep --test (анотації ruleid:/ok: у фікстурі "
     "semgrep-rules/tests/) — усі тести проходять. Верифікація на модулі exec (таблиця 2.1).",
     space_before=4)
table_caption("2.1", "Поведінка власного правила на файлах модуля exec")
add_table([
    ["Файл","Спрацьовує (до)","TP/FP","Пояснення"],
    ["low.php","Так","TP","Пряма конкатенація $_REQUEST у shell_exec"],
    ["medium.php","Так","TP","Денілист не є санітайзером (CWE-184)"],
    ["high.php","Так","TP","Той самий потік; дефект денілиста"],
    ["impossible.php","Ні*","— ","*Початково давав FP; усунено додаванням ідіому октетів у санітайзери"],
], widths=[30,30,16,84], size=10)

heading("Конфігурація сканування; SCA та секрети", level=2, number="2.2")
para("Скрипт scripts/scan.sh <before|after> однаково запускає всі сканери до і після "
     "виправлень: Semgrep (набори p/php, p/owasp-top-ten + власне правило), Trivy (fs для "
     "файлів репозиторію та image для зібраного образу з генерацією SBOM у форматі CycloneDX), "
     "gitleaks. База вразливостей Trivy завантажується до роботи в ізоляції; сам сканер працює "
     "на хості.")
para("SCA на рівні файлів (trivy fs) дав 0 знахідок — DVWA майже не має сторонніх бібліотек у "
     "репозиторії, тож значущий SCA — на рівні образу. Trivy image виявив у пакетах базового "
     "образу php:8-apache: CRITICAL — 2 (libxml2, openssh-client), HIGH — 109, MEDIUM — 491, "
     "LOW — 948. gitleaks дав 1 знахідку (generic-api-key у vulnerabilities/csrf/help/help.php) "
     "— при тріажі визнано хибнопозитивом (приклад у файлі довідки, не використовується як "
     "секрет).")

heading("Зведені результати та методика тріажу", level=2, number="2.3")
para("Методика тріажу для кожної знахідки: 1) досяжність коду з веб-інтерфейсу; 2) чи "
     "контролює вхід користувач; 3) чи є санітизація на шляху source→sink; 4) для SCA — чи "
     "використовується вразливий компонент застосунком; 5) для секретів — справжній чи "
     "шаблонний. Навмисні вразливості у source/{low,medium,high}.php — TP за визначенням (але з "
     "обґрунтуванням шляху); знахідки в impossible.php — типові FP (інструмент не розпізнає "
     "валідацію). Сотні CVE образу тріажовано: усі CRITICAL/HIGH поштучно, решту — групами за "
     "пакетом. Повна зведена таблиця — triage/findings.csv (Додаток В); витяг — таблиця 2.2.")
table_caption("2.2", "Зведений тріаж (витяг)")
add_table([
    ["ID","Інструмент","CWE","Серйозн.","Вердикт","Зв'язок"],
    ["F-001","semgrep (власне)","CWE-78","HIGH","TP","T-01→V-01"],
    ["F-002","semgrep (власне)","CWE-78","HIGH","TP","T-17→V-02"],
    ["F-003","semgrep (власне)","CWE-78","HIGH","TP","T-18→V-03"],
    ["F-004","semgrep (власне)","CWE-78","HIGH","FP","impossible.php"],
    ["F-005","semgrep tainted-sql","CWE-89","HIGH","TP","V-07"],
    ["F-006","semgrep tainted-file","CWE-98","MED","TP","V-05"],
    ["F-010","gitleaks","CWE-798","—","FP","приклад у довідці"],
    ["F-011","trivy image","—","CRIT","TP (низ. пріор.)","Розділ 5"],
    ["F-015","ручний/модель","CWE-434","HIGH","TP","T-08→V-04"],
    ["F-016","ручний/модель","CWE-352","MED","TP","T-07→V-06"],
], widths=[14,38,22,22,30,30], size=10)
para("Статистика Semgrep на базовій лінії: усього 64 знахідки, з них 31 рівня ERROR (HIGH); "
     "власне правило CWE-78 дало 6 знахідок (low/medium/high ×2 виклики shell_exec).", space_before=4)

# ===================== РОЗДІЛ 3 =====================
heading("Ручне підтвердження вразливостей", level=1, number="3", pagebreak=True)
para("Підтверджено сім вразливостей. Для кожної наведено місце, CWE/CVSS, джерело (знахідка/"
     "загроза/ризик), передумови, причину, відтворення та доказ. Усі навантаження — нешкідливі "
     "(id), усі запити — на 127.0.0.1:8080; сирі HTTP-трейси й відповіді — у каталозі evidence/, "
     "скрипти відтворення — scripts/reproduce/vNN.sh.")

def vuln_card(vid, title, place, cwe, cvss, src, pre, cause, repro, proof):
    heading(f"V-{vid}. {title}", level=2, number=None, toc=False)
    add_table([["Поле","Значення"],
               ["Місце", place],["CWE / OWASP", cwe],["CVSS v3.1", cvss],
               ["Джерело", src],["Передумови", pre]], widths=[30,130], size=10)
    para("Причина. " + cause, space_before=4)
    para("Відтворення. " + repro)
    para("Доказ. " + proof)

vuln_card("01","Ін'єкція команд ОС (рівень low)",
    "POST /vulnerabilities/exec/, параметр ip; vulnerabilities/exec/source/low.php",
    "CWE-78 / A03:2021 Injection","CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H = 9.9 (Critical)",
    "Semgrep (власне правило) F-001, TP; загрози T-01, T-02; ризик R-01",
    "автентифікований користувач; рівень безпеки low",
    "Ввід $_REQUEST['ip'] конкатенується у рядок shell_exec('ping -c 4 ' . $target); оболонка "
    "/bin/sh інтерпретує метасимволи. Жодної фільтрації немає.",
    "Через форму / curl надіслано ip=«127.0.0.1; id». Крапка з комою розділяє команди.",
    "У відповіді після виводу ping з'являється uid=33(www-data) gid=33(www-data) — команда id "
    "виконана (рисунок 3.1). evidence/V-01/ (http-trace.txt, response.html), scripts/reproduce/v01.sh.")
figure(os.path.join(FIG,"v01_before.png"), "3.1",
       "Відповідь стенда до виправлення на ip=«127.0.0.1; id» (рівень low): після виводу ping — "
       "результат команди id", width_mm=140)

vuln_card("02","Обхід чорного списку (рівень medium)",
    "POST /vulnerabilities/exec/; vulnerabilities/exec/source/medium.php",
    "CWE-78 (+ CWE-184) / A03:2021","CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H = 9.9 (Critical)",
    "Semgrep F-002, TP; загроза T-17; ризик R-02",
    "автентифікований користувач; рівень medium",
    "Денілист str_replace видаляє лише '&&' і ';', але не є санітайзером (CWE-184). "
    "Метасимвол конвеєра '|' у списку відсутній.",
    "Надіслано ip=«127.0.0.1 | id» — конвеєр передає вивід ping команді id.",
    "У відповіді присутній uid=33(www-data): денілист medium обійдено. evidence/V-02/, v02.sh.")

vuln_card("03","Обхід чорного списку (рівень high)",
    "POST /vulnerabilities/exec/; vulnerabilities/exec/source/high.php",
    "CWE-78 (+ CWE-184) / A03:2021","CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H = 9.9 (Critical)",
    "Semgrep F-003, TP; загроза T-18; ризик R-03",
    "автентифікований користувач; рівень high",
    "Денілист видаляє '|| & ; \\'| \\' - $ ( ) `', зокрема послідовність '| ' (конвеєр із "
    "пробілом), але НЕ голий символ '|'. Це дефект самого чорного списку.",
    "Надіслано ip=«127.0.0.1|id» (конвеєр без пробілу) — проходить повз денілист.",
    "У відповіді присутній uid=33(www-data): денілист high обійдено (рисунок 3.2). evidence/V-03/, v03.sh. "
    "V-02/V-03 — найсильніший аргумент тези «фільтрація маскує, а не усуває причину».")
figure(os.path.join(FIG,"v03_before.png"), "3.2",
       "Відповідь стенда до виправлення на ip=«127.0.0.1|id» (рівень high): чорний список обійдено",
       width_mm=140)

vuln_card("04","Завантаження файлу з виконанням коду (upload)",
    "POST /vulnerabilities/upload/; vulnerabilities/upload/source/low.php",
    "CWE-434 / A03:2021","CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H = 9.9 (Critical)",
    "Ручний аналіз/модель F-015; загроза T-08; ризик R-04",
    "автентифікований користувач; рівень low",
    "move_uploaded_file зберігає файл за ім'ям від користувача без перевірки типу; .php у "
    "hackable/uploads/ виконується Apache.",
    "Завантажено v04shell.php з нешкідливим вмістом (друкує маркер і вивід id), потім відкрито "
    "/hackable/uploads/v04shell.php.",
    "Відповідь містить V04MARKER:uid=33(www-data) — завантажений PHP виконано сервером "
    "(рисунок 3.3). evidence/V-04/, v04.sh.")
figure(os.path.join(FIG,"v04_before.png"), "3.3",
       "Браузер відкриває завантажений v04shell.php: сервер виконав PHP і повернув uid=33(www-data)",
       width_mm=140)

vuln_card("05","Включення локального файлу (fi)",
    "GET /vulnerabilities/fi/?page=...; vulnerabilities/fi/source/low.php",
    "CWE-98 / CWE-22","CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H = 9.9 (Critical)",
    "Semgrep F-006, TP; загроза T-09; ризик R-05",
    "автентифікований користувач; рівень low",
    "Параметр page передається напряму в include($file) без перевірки — довільний локальний "
    "шлях читається/виконується.",
    "Надіслано ?page=/etc/passwd.",
    "У відповіді присутні рядки root:x:0:0:... і www-data:... — вміст /etc/passwd контейнера "
    "прочитано (рисунок 3.4). RFI відтворювалося б лише з хоста всередині стенда. evidence/V-05/, v05.sh.")
figure(os.path.join(FIG,"v05_before.png"), "3.4",
       "Відповідь на ?page=/etc/passwd: вміст системного файлу /etc/passwd виведено на сторінці",
       width_mm=140)

vuln_card("06","CSRF у формі Command Injection",
    "POST /vulnerabilities/exec/ без user_token; модуль exec (low/medium/high)",
    "CWE-352 (+ CWE-78)","CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:H/I:H/A:H = 9.6 (Critical)",
    "Ручний аналіз/модель F-016; загроза T-07; ризик R-06",
    "залогінена жертва; відсутній анти-CSRF токен у формі exec",
    "Форма exec (крім impossible) не містить і не перевіряє user_token; немає перевірки Origin/"
    "Referer. Сторонній сайт може автовідправити форму в сесії жертви.",
    "Запит без user_token із підробленими Origin/Referer на evil.example; демо-сторінка "
    "evidence/V-06/attacker.html автоматично відправляє форму.",
    "Запит без токена виконує команду (uid=33): ланцюжок CSRF→CMDi підтверджено (рисунок 3.5). "
    "evidence/V-06/.")
figure(os.path.join(FIG,"v06_before.png"), "3.5",
       "Відповідь на POST без user_token із чужим Origin (evil.example): команду виконано "
       "(uid=33), тобто форма не захищена від CSRF", width_mm=140)

vuln_card("07","SQL-ін'єкція → витяг хешів паролів",
    "GET /vulnerabilities/sqli/?id=...; vulnerabilities/sqli/source/low.php",
    "CWE-89 (+ CWE-916)","CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:N = 8.1 (High)",
    "Semgrep F-005, TP; загрози T-20, T-10; ризики R-07, R-08",
    "автентифікований користувач; рівень low",
    "Ввід id конкатенується у текст SQL: \"...WHERE user_id = '$id'\". UNION SELECT дозволяє "
    "дочитати довільні стовпці.",
    "Надіслано id=«' UNION SELECT user, password FROM users-- -».",
    "У відповіді повернуто логіни та MD5-хеші паролів (admin → 5f4dcc3b5aa765d61d8327deb882cf99 "
    "тощо) — демонструє також CWE-916 (MD5 без солі). Результат показано на рисунку 3.6. "
    "evidence/V-07/, v07.sh.")
figure(os.path.join(FIG,"v07_before.png"), "3.6",
       "Відповідь на ' UNION SELECT user, password FROM users-- -: виведено логіни та MD5-хеші "
       "паролів усіх користувачів", width_mm=140)

# ===================== РОЗДІЛ 4 =====================
heading("Усунення та регресійні тести", level=1, number="4", pagebreak=True)
heading("Підхід до усунення ін'єкцій команд", level=2, number="4.1")
para("Принцип виправлення — дані ніколи не стають кодом оболонки. Валідацію й безпечний виклик "
     "винесено в окремий модуль app/dvwa/includes/net_validate.php (щоб юніт-тестувати та "
     "додати як санітайзер у Semgrep). Функція net_validate_ip() приймає ЛИШЕ коректну IPv4 "
     "(filter_var з FILTER_FLAG_IPV4) — білий список, а не «видалення поганих символів»; це "
     "водночас гарантує, що ввід не починається з '-' (захист від інжекції аргументів CWE-88). "
     "Функція net_safe_ping() виконує ping БЕЗ оболонки через proc_open() з масивом аргументів "
     "(execvp напряму), тож метасимволи втрачають значення; '--' відокремлює опції.")
code_block(
"function net_validate_ip($ip) {\n"
"    $ip = trim((string)$ip);\n"
"    $v = filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4);\n"
"    return ($v === false) ? false : $v;        // білий список\n"
"}\n"
"function net_safe_ping($ip) {\n"
"    $cmd = ['ping','-c','4','--',$ip];          // МАСИВ → без /bin/sh\n"
"    $d = [0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']];\n"
"    $p = proc_open($cmd, $d, $pipes); ...        // метасимволи безсилі\n"
"}")
para("У low.php/medium.php/high.php тепер: перевірка checkToken() (анти-CSRF, закриває V-06), "
     "net_validate_ip() і — у разі успіху — net_safe_ping(); інакше повертається «ERROR: You "
     "have entered an invalid IP». Форма exec/index.php тепер рендерить user_token для всіх "
     "рівнів. Виправлення зроблено саме у вразливих файлах, а не перемиканням на impossible. "
     "Відповідь виправленого стенда на навантаження V-01 наведено на рисунку 4.1; для V-02 і V-03 "
     "відповідь та сама (evidence/V-0N/response-after.html).",
     space_before=4)
figure(os.path.join(FIG,"v01_after.png"), "4.1",
       "Відповідь стенда після виправлення на те саме навантаження ip=«127.0.0.1; id»: адресу "
       "відхилено, команду не виконано", width_mm=140)
para("Порівняння з authorським impossible.php. impossible валідує чотири октети через "
     "is_numeric і збирає адресу заново, але все одно викликає shell_exec. Наше рішення "
     "строгіше (filter_var відкидає '999.1.1.1', від'ємні, з пробілами) і принципово не "
     "викликає оболонку взагалі (proc_open з масивом), а також додає захист від CWE-88. "
     "Джерело impossible.php — репозиторій DVWA (digininja/DVWA), використано для порівняння.")

heading("Усунення інших вразливостей", level=2, number="4.2")
table_caption("4.1", "Виправлення вразливостей V-04…V-07")
add_table([
    ["V","Неправильно (маскування)","Правильно (усунення причини)"],
    ["V-04 (CWE-434)","перевірка розширення/Content-Type","тип за вмістом (getimagesize), білий список MIME, випадкове ім'я + безпечне розширення"],
    ["V-05 (CWE-98/22)","вирізання ../ , http://","білий список сторінок (in_array), ніякого шляху від користувача"],
    ["V-06 (CWE-352)","перевірка Referer","синхронізований анти-CSRF токен (checkToken) для всіх рівнів"],
    ["V-07 (CWE-89)","екранування/денілист","підготовлені запити (mysqli prepared statements)"],
    ["R-08 (CWE-916)","«посолити» MD5","password_hash (bcrypt/Argon2) — рекомендація, Розділ 5"],
], widths=[26,54,80], size=10)

heading("Регресійні тести (червоний → зелений)", level=2, number="4.3")
para("Реалізовано два рівні тестів. (а) PHPUnit — юніт-тести net_validate_ip() "
     "(tests/unit/NetValidateTest.php): data provider приймає коректні IPv4 і відхиляє кожен "
     "клас метасимволів оболонки, рядок, що починається з '-', '999.1.1.1', задовгий рядок — "
     "усього 20 тестів, усі проходять. (б) pytest — «чорна скринька» проти стенда "
     "(tests/security/): параметризовано по рівнях low/medium/high і по набору навантажень; "
     "перевіряється відсутність маркера uid= у відповіді, а також позитивні тести (легітимний "
     "127.0.0.1 усе ще пінгується; id=1 у sqli повертає користувача) — усього 31 тест.")
para("За схемою «червоний → зелений»: на невиправленому коді 14 тестів падають "
     "(evidence/tests-red.txt) — це доводить, що тести реально ловлять дефект; після виправлень "
     "усі 31 проходять (evidence/tests-green.txt), PHPUnit — 20/20 (evidence/phpunit-green.txt).")

heading("Повторний прогін сканерів і CI-gate", level=2, number="4.4")
para("Після виправлень виконано ./scripts/scan.sh after. Власне правило CWE-78 більше не "
     "спрацьовує на жодному файлі модуля exec (0 знахідок проти 6 до); загальна кількість "
     "знахідок Semgrep знизилася з 64 до 44, ERROR-рівня — з 31 до 17 (решта стосуються "
     "невиправлених навчальних модулів поза scope). Усі сім експлойтів більше не відтворюються "
     "(evidence/VNN/repro-after.txt). Динаміку «до/після» показано на рисунку 4.2.")
figure(os.path.join(FIG,"before_after.png"), "4.2", "Кількість знахідок та експлойтів до і після виправлень")
table_caption("4.2", "Результати «до / після»")
add_table([
    ["Вразливість","Знахідка до","після","Експлойт до","після","Тести"],
    ["V-01 CMDi low","F-001 (ERROR)","зникла","uid=33","Invalid IP","так"],
    ["V-02 CMDi medium","F-002 (ERROR)","зникла","обхід '|'","відмова","так"],
    ["V-03 CMDi high","F-003 (ERROR)","зникла","обхід '|'","відмова","так"],
    ["V-04 upload","F-015","зникла","webshell","відхилено","так"],
    ["V-05 fi","F-006","зникла","/etc/passwd","blocked","так"],
    ["V-06 CSRF","F-016","зникла","без токена","403/redirect","так"],
    ["V-07 sqli","F-005","зникла","MD5-хеші","порожньо","так"],
], widths=[32,30,18,28,28,14], size=10)
para("Quality gate (синергія з ЛР6, варіант 23). У .github/workflows/security-gate.yml "
     "налаштовано конвеєр: власне правило Semgrep (--error --severity ERROR), юніт-тести "
     "semgrep --test, PHPUnit і регресійні e2e. Складання блокується за наявності знахідок HIGH "
     "власного правила. Демонстрація: на базовій лінії gate повертає код виходу 1 (6 знахідок — "
     "червоний), після виправлень — 0 (зелений). Докази — evidence/ci-gate/.")
para("Знахідки, що лишилися у виправлених файлах: їх немає — net_validate_ip додано як санітайзер, "
     "а ідіом октетів усунув колишній FP на impossible.php. Це приклад ітеративного "
     "налаштування taint-правила.", space_before=2)

# ===================== РОЗДІЛ 5 =====================
heading("Рекомендації та план усунення", level=1, number="5", pagebreak=True)
para("Залишкові ризики та захист у глибину (пріоритизовано):")
bullet("CVE базового образу (R, F-011…F-013): оновити/мінімізувати образ php:8-apache; "
       "видалити невикористовувані утиліти (git, 7zip); регулярний trivy image у CI.")
bullet("Рівень безпеки, що задається клієнтом (R-10, CWE-807): навчальна механіка DVWA — "
       "прийнятий ризик; для реального застосунку рішення про політику безпеки має ухвалюватися "
       "на сервері, не з cookie.")
bullet("MD5 без солі (R-08, CWE-916): міграція на password_hash() (bcrypt/Argon2) + "
       "password_verify(); поетапна міграція хешів під час входу.")
bullet("phpinfo.php / setup.php (R-09, R-14): прибрати або обмежити доступ лише мережею "
       "керування/адміністратором (CWE-200, CWE-306).")
bullet("Захист у глибину для контейнера проти наслідків CMDi: запуск від непривілейованого "
       "користувача (USER), read-only кореневу ФС, cap_drop: [ALL], no-new-privileges:true, "
       "мережа internal (вже є), disable_functions для невикористовуваних функцій виконання "
       "команд, обмеження ресурсів (проти DoS, R-12).")
bullet("Заборона виконання PHP у hackable/uploads/ засобами Apache (php_admin_flag engine off "
       "/ окремий VirtualHost), зберігання завантажень поза web-root — додатковий рубіж для "
       "V-04.")
bullet("Журналювання дій і спроб ін'єкції (R-13, CWE-778 — Repudiation): аудит-лог для "
       "можливості розслідування.")
bullet("Керування сесіями та заголовки (R-17, R-18): регенерація ID після входу, cookie "
       "HttpOnly/SameSite/Secure, TLS і захисні заголовки у продакшн-топології.")
bullet("Процес: quality gate із блокуванням на HIGH у CI не дасть дефекту CWE-78 повернутися "
       "(регресійний бар'єр).")

# ===================== ВИСНОВКИ =====================
heading("Висновки", level=1, pagebreak=True)
para("У роботі проведено повний аудит захищеності DVWA за профілем варіанта 23 «Ін'єкції "
     "команд ОС». Побудовано модель загроз (24 загрози STRIDE, 18 ризиків із векторами CVSS "
     "v3.1, дерево атак, DFD із виділеною межею «PHP | оболонка ОС»). Розроблено власне "
     "taint-правило Semgrep для CWE-78 з юніт-тестами (semgrep --test) і поєднано його з Trivy "
     "(SCA образу + SBOM) та gitleaks; проведено тріаж із розмежуванням TP/FP (зокрема "
     "показовий FP на impossible.php).")
para("Вручну підтверджено сім вразливостей із доказом експлуатованості (V-01…V-07: CWE-78, "
     "CWE-184, CWE-434, CWE-98/22, CWE-352, CWE-89/916), усі — нешкідливими командами в "
     "ізольованому стенді. Ключовий результат профілю — демонстрація того, що «захист» "
     "чорними списками на рівнях medium/high обходиться (V-02 через '|', V-03 через голий '|'), "
     "що обґрунтовує принципово інше виправлення.")
para("Усі вразливості усунено за принципом «дані не стають кодом»: сувора валідація за білим "
     "списком (net_validate_ip) і виконання без оболонки (proc_open з масивом) для CMDi; "
     "анти-CSRF токен; перевірка типу за вмістом для upload; білий список для fi; підготовлені "
     "запити для SQLi. Виправлення супроводжено регресійними тестами (PHPUnit 20/20, pytest "
     "31/31) за схемою «червоний → зелений» (14 падінь до → 0 після) і повторним прогоном "
     "сканерів: власне правило CWE-78 — 6 знахідок до, 0 після; загалом Semgrep 64 → 44; усі "
     "сім експлойтів більше не відтворюються. Налаштовано CI-gate із блокуванням на HIGH "
     "(червоний на базовій лінії → зелений після). Обмеження роботи: аудит навчального "
     "застосунку в ізоляції; низка навмисних механік DVWA (рівень через cookie) лишається як "
     "прийнятий ризик із рекомендаціями для продакшн-топології.")
para("Репозиторій (стенд, виправлення, тести, сканери, CI): https://github.com/budulka/bpz_rgr. "
     "Зданій роботі відповідає коміт, позначений тегом rgr-final "
     "(https://github.com/budulka/bpz_rgr/tree/rgr-final); повний хеш цього коміту вказано "
     "в поданні роботи в Google Classroom.")

# ===================== ПЕРЕЛІК ПОСИЛАНЬ =====================
heading("Перелік посилань", level=1, pagebreak=True)
refs = [
 "OWASP Top 10 2021. A03:2021 – Injection. URL: https://owasp.org/Top10/A03_2021-Injection/",
 "CWE-78: Improper Neutralization of Special Elements used in an OS Command. MITRE. URL: https://cwe.mitre.org/data/definitions/78.html",
 "CWE-88: Argument Injection. MITRE. URL: https://cwe.mitre.org/data/definitions/88.html",
 "CWE-184: Incomplete List of Disallowed Inputs. MITRE. URL: https://cwe.mitre.org/data/definitions/184.html",
 "CWE-434: Unrestricted Upload of File with Dangerous Type. URL: https://cwe.mitre.org/data/definitions/434.html",
 "CWE-98/CWE-22: PHP Remote/Local File Inclusion; Path Traversal. MITRE.",
 "CWE-352: Cross-Site Request Forgery (CSRF). URL: https://cwe.mitre.org/data/definitions/352.html",
 "CWE-89: SQL Injection; CWE-916: Use of Password Hash With Insufficient Computational Effort. MITRE.",
 "OWASP OS Command Injection Defense Cheat Sheet. URL: https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html",
 "CVSS v3.1 Specification. FIRST. URL: https://www.first.org/cvss/v3.1/specification-document",
 "Shostack A. Threat Modeling: Designing for Security. Wiley, 2014 (STRIDE).",
 "PHP Manual: proc_open, escapeshellarg, filter_var. URL: https://www.php.net/manual/",
 "Semgrep Documentation: Taint mode. URL: https://semgrep.dev/docs/writing-rules/data-flow/taint-mode",
 "DVWA — Damn Vulnerable Web Application (digininja/DVWA), у т.ч. impossible.php. URL: https://github.com/digininja/DVWA",
 "Aqua Security Trivy; gitleaks. Документація інструментів.",
 "ДСТУ 3008:2015. Звіти у сфері науки і техніки. Структура та правила оформлювання.",
 "ДСТУ 8302:2015. Бібліографічне посилання. Загальні положення та правила складання.",
]
for i, r in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.left_indent = Mm(8); p.paragraph_format.first_line_indent = Mm(-8)
    rr = p.add_run(f"{i}. {r}"); _set_run(rr, 12)

# ===================== ДОДАТКИ =====================
import csv, re, subprocess
ROOT = os.path.dirname(HERE)

def _rd(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read().rstrip("\n")

def _md_clean(s):
    s = s.replace("`` ` ``", "\x00")          # літерал зворотної лапки в markdown
    return re.sub(r"[*`]", "", s).replace("\x00", "`").replace("\\|", "|").strip()

def appendix(letter, title):
    doc.add_page_break()
    for txt in (f"ДОДАТОК {letter}", title):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        r = p.add_run(txt); _set_run(r, 14, bold=True)
    doc.paragraphs[-1].paragraph_format.space_after = Pt(6)

def listing(num, caption, rel, size=8):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.keep_with_next = True
    r = p.add_run(f"Лістинг {num} — {caption} ({rel})"); _set_run(r, 14)
    code_block(_rd(rel), size=size)

def _semgrep_by_rule(stage):
    data = json.load(open(os.path.join(ROOT, "scans", stage, "semgrep.json")))
    cnt = {}
    for r in data["results"]:
        k = (r["check_id"].split(".")[-1], r["extra"]["severity"])
        cnt[k] = cnt.get(k, 0) + 1
    return cnt

def _trivy_sev(stage):
    data = json.load(open(os.path.join(ROOT, "scans", stage, "trivy-image.json")))
    cnt = {}
    for res in data.get("Results", []):
        for v in res.get("Vulnerabilities") or []:
            cnt[v["Severity"]] = cnt.get(v["Severity"], 0) + 1
    return cnt

def _len(stage, name, key=None):
    data = json.load(open(os.path.join(ROOT, "scans", stage, name)))
    return len(data[key] if key else data)

heading("Додатки", level=1, pagebreak=True)
para("До звіту додано такі додатки:")
bullet("Додаток А — повна таблиця STRIDE і реєстр ризиків;")
bullet("Додаток Б — конфігурації інструментів і середовища розгортання;")
bullet("Додаток В — зведення звітів сканування «до/після», тріаж, докази ізоляції та CI-gate;")
bullet("Додаток Г — лістинги виправлень;")
bullet("Додаток Д — лістинги регресійних тестів.")
para("Повні машиночитані звіти сканерів (semgrep.json, trivy-fs.json, trivy-image.json, "
     "sbom.cdx.json, gitleaks.json) через обсяг (тисячі записів) наведено в репозиторії в каталогах "
     "scans/before/ і scans/after/; у додатку В подано їх зведення, обчислене безпосередньо з цих файлів.")

# ---------- А ----------
appendix("А", "Модель загроз: повна таблиця STRIDE і реєстр ризиків")
table_caption("А.1", "Загрози за STRIDE (T-01…T-24)")
rows = [["ID", "Елемент", "STRIDE", "Загроза", "CWE"]]
for line in _rd("threat-model/threat_model.md").splitlines():
    if line.startswith("| T-"):
        cells = [_md_clean(c) for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        rows.append(cells[:5])
add_table(rows, widths=[13, 30, 18, 87, 27], size=9, fixed=True)

table_caption("А.2", "Реєстр ризиків (R-01…R-18)")
with open(os.path.join(ROOT, "threat-model/risk_register.csv"), encoding="utf-8") as f:
    rr = list(csv.DictReader(f, delimiter=";"))
rows = [["ID", "Загроза", "STRIDE", "Вектор CVSS v3.1", "Бал", "Рівень", "Рішення"]]
for r in rr:
    rows.append([r["ID"], r["Загроза"], r["STRIDE"],
                 r["CVSS v3.1 вектор"].replace("CVSS:3.1/", "").replace("/", "/​"),
                 r["Бал"], r["Рівень"], r["Рішення"]])
add_table(rows, widths=[12, 58, 17, 38, 10, 18, 20], size=9, fixed=True)

# ---------- Б ----------
appendix("Б", "Конфігурації інструментів і середовища")
table_caption("Б.1", "Версії інструментів (scans/before/tool-versions.txt)")
vers = [l.strip() for l in _rd("scans/before/tool-versions.txt").splitlines() if l.strip()]
add_table([["Інструмент", "Версія"], ["Semgrep", vers[0]],
           ["Trivy", vers[1].replace("Version: ", "")], ["gitleaks", vers[2]]],
          widths=[60, 60], size=11, fixed=True)
listing("Б.1", "власне taint-правило Semgrep для CWE-78", "semgrep-rules/php-os-command-injection.yml")
listing("Б.2", "скрипт сканування «до/після»", "scripts/scan.sh")
listing("Б.3", "ізольований стенд", "docker-compose.yml")
listing("Б.4", "конвеєр CI із quality gate", ".github/workflows/security-gate.yml")

# ---------- В ----------
appendix("В", "Зведення звітів сканування, тріаж і докази")
table_caption("В.1", "Знахідки Semgrep за правилами (scans/*/semgrep.json)")
b, a = _semgrep_by_rule("before"), _semgrep_by_rule("after")
rows = [["Правило", "Рівень", "До", "Після"]]
for k in sorted(set(b) | set(a), key=lambda k: (-b.get(k, 0), k)):
    rows.append([k[0], k[1], b.get(k, 0), a.get(k, 0)])
rows.append(["Усього", "", sum(b.values()), sum(a.values())])
add_table(rows, widths=[85, 30, 20, 20], size=10, fixed=True)

table_caption("В.2", "Інші сканери (scans/*/trivy-*.json, gitleaks.json, sbom.cdx.json)")
tb, ta = _trivy_sev("before"), _trivy_sev("after")
rows = [["Показник", "До", "Після"]]
for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"]:
    rows.append([f"Trivy image — {sev}", tb.get(sev, 0), ta.get(sev, 0)])
rows.append(["Trivy fs — вразливості залежностей", 0, 0])
rows.append(["gitleaks — секрети", _len("before", "gitleaks.json"), _len("after", "gitleaks.json")])
rows.append(["SBOM (CycloneDX) — компонентів", _len("before", "sbom.cdx.json", "components"),
             _len("after", "sbom.cdx.json", "components")])
add_table(rows, widths=[95, 25, 25], size=10, fixed=True)
para("Знахідки Trivy image стосуються пакетів базового образу Debian і не залежать від коду "
     "застосунку, тому виправлення коду їх не змінює; рішення щодо них — у розділі 5 (оновлення "
     "базового образу). Знахідка gitleaks — хибнопозитивна (F-010).", space_before=4)

table_caption("В.3", "Зведена таблиця тріажу (triage/findings.csv)")
with open(os.path.join(ROOT, "triage/findings.csv"), encoding="utf-8") as f:
    fr = list(csv.DictReader(f, delimiter=";"))
rows = [["ID", "Інструмент / правило", "CWE", "Файл:рядок", "Вердикт", "Обґрунтування"]]
for r in fr:
    rows.append([r["ID"], f'{r["Інструмент"]}: {r["Правило"]} ({r["Серйозність"]})', r["CWE"],
                 r["Файл:рядок"].replace("/", "/​"), r["Вердикт"], r["Обґрунтування"]])
add_table(rows, widths=[13, 38, 18, 38, 15, 53], size=9, fixed=True)

p = para("Докази ізоляції стенда (evidence/isolation/isolation.txt):", space_before=6)
code_block(_rd("evidence/isolation/isolation.txt"), size=8)
para("Результат CI-gate на базовій лінії та після виправлень (evidence/ci-gate/, фрагменти):",
     space_before=6)
gb = [l for l in _rd("evidence/ci-gate/gate-before.txt").splitlines()
      if "Semgrep" not in l and "semgrep.dev" not in l]
ga = [l for l in _rd("evidence/ci-gate/gate-after.txt").splitlines()
      if "Semgrep" not in l and "semgrep.dev" not in l]
code_block("\n".join(gb[-12:] + ["", "..."] + ga[-3:]), size=8)

# ---------- Г ----------
appendix("Г", "Лістинги виправлень")
listing("Г.1", "валідація IPv4 за білим списком і виклик ping без оболонки",
        "app/dvwa/includes/net_validate.php")
listing("Г.2", "виправлений модуль exec, рівень low (V-01)", "app/vulnerabilities/exec/source/low.php")
listing("Г.3", "виправлений модуль exec, рівень medium (V-02)", "app/vulnerabilities/exec/source/medium.php")
listing("Г.4", "виправлений модуль exec, рівень high (V-03)", "app/vulnerabilities/exec/source/high.php")
listing("Г.5", "виправлене завантаження файлів (V-04)", "app/vulnerabilities/upload/source/low.php")
listing("Г.6", "виправлене включення файлів (V-05)", "app/vulnerabilities/fi/source/low.php")
listing("Г.7", "виправлена SQL-ін'єкція (V-07)", "app/vulnerabilities/sqli/source/low.php")
p = doc.add_paragraph()
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
p.paragraph_format.space_before = Pt(6); p.paragraph_format.keep_with_next = True
r = p.add_run("Лістинг Г.8 — анти-CSRF токен у формі exec (V-06), "
              "git diff app/vulnerabilities/exec/index.php"); _set_run(r, 14)
diff = subprocess.run(["git", "-C", ROOT, "diff", "-U1", "13c985c", "22b5720", "--",
                       "app/vulnerabilities/exec/index.php"], capture_output=True, text=True).stdout
code_block("\n".join(diff.splitlines()[4:]), size=8)

# ---------- Д ----------
appendix("Д", "Лістинги регресійних тестів")
listing("Д.1", "юніт-тести валідації (PHPUnit)", "tests/unit/NetValidateTest.php")
listing("Д.2", "спільні фікстури e2e-тестів (pytest)", "tests/security/conftest.py")
listing("Д.3", "регресійні тести CMDi V-01…V-03", "tests/security/test_cmdi.py")
listing("Д.4", "регресійні тести V-04…V-07", "tests/security/test_other.py")
para("Результати прогону: pytest — 31 passed (evidence/tests-green.txt); PHPUnit — OK, 20 tests "
     "(evidence/phpunit-green.txt); базова лінія до виправлень — 14 падінь (evidence/tests-red.txt).",
     space_before=6)


# ===================== ЗБЕРЕЖЕННЯ =====================
out = os.path.join(HERE, "report.docx")
doc.save(out)
# Записати маркери заголовків для другого проходу (пошук у pdftotext)
markers = {}
for lvl, num, title in TOC_ITEMS:
    key = (num or title)
    markers[key] = (f"ДОДАТОК {num}" if num in APPX else f"{num} {title}" if num else title)
json.dump(markers, open(os.path.join(HERE, "toc_markers.json"), "w"), ensure_ascii=False, indent=1)
print("saved", out)
