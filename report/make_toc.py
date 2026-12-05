#!/usr/bin/env python3
"""Другий прохід змісту: шукає маркери заголовків (toc_markers.json) у report.pdf
і записує номери сторінок у toc.json. Запуск: python make_toc.py && python build_report.py toc.json"""
import json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
markers = json.load(open(os.path.join(HERE, "toc_markers.json")))
txt = subprocess.run(["pdftotext", "-layout", os.path.join(HERE, "report.pdf"), "-"],
                     capture_output=True, text=True, check=True).stdout
pages = txt.split("\f")
norm = lambda s: " ".join(s.split()).upper()
toc, start = {}, 2          # сторінки 1–2: титул і зміст
for key, marker in markers.items():
    m = norm(marker)
    for i in range(start, len(pages)):
        if any(norm(l).startswith(m) for l in pages[i].splitlines()):
            toc[key] = i + 1; start = i; break
    else:
        print("не знайдено:", key)
json.dump(toc, open(os.path.join(HERE, "toc.json"), "w"), ensure_ascii=False, indent=1)
print(toc)
