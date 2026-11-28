#!/usr/bin/env python3
"""report/RAPOR.md → report/RAPOR.html → report/RAPOR.pdf

Gereksinimler: `pip install markdown` ve Chromium / Google Chrome.

    python3 tools/build_report_pdf.py
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import markdown
except ImportError:
    sys.exit("markdown paketi gerekli: pip install markdown")

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "report" / "RAPOR.md"
HTML = ROOT / "report" / "RAPOR.html"
PDF = ROOT / "report" / "RAPOR.pdf"

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
* { box-sizing: border-box; }
body { font-family: 'DejaVu Serif', 'Liberation Serif', Georgia, serif; font-size: 10.5pt;
       line-height: 1.5; color: #1f2933; max-width: 180mm; margin: 0 auto; }
h1 { font-size: 20pt; margin: 0 0 6pt; line-height: 1.25; }
h2 { font-size: 15pt; margin: 22pt 0 8pt; padding-bottom: 3pt; border-bottom: 1.5px solid #cfd4dc;
     break-after: avoid; }
h2.chapter { break-before: page; }
h3 { font-size: 12pt; margin: 14pt 0 6pt; break-after: avoid; }
p, li { text-align: justify; }
code { font-family: 'DejaVu Sans Mono', monospace; font-size: 8.8pt; background: #f1f3f6;
       padding: 0 2px; border-radius: 2px; }
pre { background: #f6f8fa; border: 1px solid #e1e4e8; border-radius: 4px; padding: 7pt 9pt;
      font-size: 8.3pt; line-height: 1.35; overflow: hidden; white-space: pre-wrap; break-inside: avoid; }
pre code { background: none; padding: 0; font-size: inherit; }
table { border-collapse: collapse; width: 100%; margin: 8pt 0 10pt; font-size: 9pt;
        break-inside: avoid; }
th, td { border: 1px solid #d0d5dd; padding: 3pt 5pt; vertical-align: top; }
th { background: #eef2f6; text-align: left; }
td[style*="right"], th[style*="right"] { font-variant-numeric: tabular-nums; }
img { max-width: 100%; display: block; margin: 8pt auto 2pt; break-inside: avoid; }
p:has(> img) { text-align: center; font-size: 9pt; color: #475467; }
hr { display: none; }
a { color: #2b6cb0; text-decoration: none; word-break: break-all; }
blockquote { border-left: 3px solid #b7791f; margin: 8pt 0; padding: 2pt 10pt; color: #475467; }
"""


def main() -> None:
    text = SRC.read_text(encoding="utf-8")
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)   # YAML ön bilgisi
    text = re.sub(r"<!-- /?TABLO:\w+ -->\n?", "", text)
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    # Ana bölümler (## 1. ...) yeni sayfadan başlasın
    body = re.sub(r"<h2>(\d+\. )", r'<h2 class="chapter">\1', body)
    # Şekil altyazısı: görselin alt metnini altına yaz
    body = re.sub(r'<p><img alt="([^"]+)" src="([^"]+)" ?/?></p>',
                  r'<p><img alt="\1" src="\2"><br>\1</p>', body)
    HTML.write_text(f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<title>2B Çarpışma Tespiti Motoru — C++ ve Python Karşılaştırması</title>
<style>{CSS}</style></head><body>
{body}
</body></html>
""", encoding="utf-8")
    print(f"HTML: {HTML}")

    browser = next((shutil.which(b) for b in ("chromium", "google-chrome-stable", "google-chrome",
                                              "chrome") if shutil.which(b)), None)
    if not browser:
        sys.exit("Chromium / Chrome bulunamadı; HTML dosyasını tarayıcıdan PDF olarak yazdırın.")
    subprocess.run([browser, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF}", HTML.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"PDF:  {PDF}")


if __name__ == "__main__":
    main()
