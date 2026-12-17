#!/usr/bin/env python3
"""Static integrity checks for the ORBITA ENERGY GitHub Pages demo."""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML_FILE = ROOT / "index.html"


class DashboardParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.nav_pages: list[str] = []
        self.sections: set[str] = set()
        self.html_attrs: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag == "html":
            self.html_attrs = values
        if values.get("id"):
            self.ids.append(values["id"])
            if tag == "section":
                self.sections.add(values["id"])
        if values.get("data-page"):
            self.nav_pages.append(values["data-page"])


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


if not HTML_FILE.is_file():
    fail("index.html is missing")

source = HTML_FILE.read_text(encoding="utf-8")
parser = DashboardParser()
parser.feed(source)
parser.close()

duplicates = sorted(key for key, count in Counter(parser.ids).items() if count > 1)
if duplicates:
    fail("duplicate HTML ids: " + ", ".join(duplicates))

missing = sorted(set(parser.nav_pages) - parser.sections)
if missing:
    fail("navigation targets without matching section: " + ", ".join(missing))

if parser.html_attrs.get("lang") not in {"fa", "fa-IR"}:
    fail("root html lang must be fa or fa-IR")
if parser.html_attrs.get("dir") != "rtl":
    fail("root html dir must be rtl")
if not re.search(r"name=['\"]viewport['\"]", source, re.I):
    fail("responsive viewport meta tag is missing")

for marker in ("شبیه‌سازی", "PLC", "DCS", "SCADA"):
    if marker not in source:
        fail(f"required demo/safety marker is missing: {marker}")

scripts = list(re.finditer(r"<script\b([^>]*)>(.*?)</script\s*>", source, re.I | re.S))
if not scripts:
    fail("no inline JavaScript blocks found")

with tempfile.TemporaryDirectory(prefix="orbita-static-check-") as temp_dir:
    for number, match in enumerate(scripts, start=1):
        attrs, body = match.group(1), match.group(2)
        if re.search(r"\bsrc\s*=", attrs, re.I):
            continue
        if not body.strip():
            continue
        js_file = Path(temp_dir) / f"inline-{number}.js"
        js_file.write_text(body, encoding="utf-8")
        result = subprocess.run(
            ["node", "--check", str(js_file)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            fail(f"JavaScript syntax error in inline block {number}:\n{result.stderr}")

print(
    "PASS: "
    f"{len(parser.ids)} unique IDs, "
    f"{len(set(parser.nav_pages))} navigation targets, "
    f"{len(scripts)} inline script blocks syntax-checked, "
    "RTL/lang/responsive and demo safety markers verified."
)
