"""Завантажує відкриті PDF джерел у research/raw/ і звіряє цитати тверджень з текстом.

Запуск з кореня бази (потрібні інтернет і Python 3.9+; для звірки цитат — `pip install pypdf`):
  python scripts/fetch_raw.py            # завантажити відсутні PDF, порахувати sha256, звірити цитати
  python scripts/fetch_raw.py --check    # лише звірити цитати з уже завантаженими файлами

Результат: research/raw/<id>.pdf і research/raw/manifest.md (id, url, sha256, розмір, які цитати знайдено).
Ноти джерел скрипт не змінює: `checked: fulltext`, `file` і `sha256` переносить людина або агент після звірки.
"""
import argparse, hashlib, re, sys, unicodedata, urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "kb" / "sources"
RAW = ROOT / "research" / "raw"
FM = re.compile(r"\A---\r?\n(.*?)\r?\n---", re.S)
CLAIM_Q = re.compile(r"\[\[([a-z0-9-]+)\]\][^\n]*?цит\.: «([^»]+)»")
UA = "Mozilla/5.0 (research script; personal knowledge base)"


def norm(s):
    s = unicodedata.normalize("NFKC", s).lower()
    s = s.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("’", "'").replace("‘", "'")
    s = re.sub(r"[^\w%.,']+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def pdf_text(p):
    try:
        from pypdf import PdfReader
    except ImportError:
        return None
    try:
        return "\n".join((pg.extract_text() or "") for pg in PdfReader(str(p)).pages)
    except Exception as e:  # битий PDF
        return f"__ERROR__ {e}"


def sources():
    for f in sorted(SRC.glob("*.md")):
        m = FM.match(f.read_text(encoding="utf-8"))
        if m:
            yield yaml.safe_load(m.group(1))


def quotes():
    q = {}
    for f in (ROOT / "kb").rglob("*.md"):
        for sid, quote in CLAIM_Q.findall(f.read_text(encoding="utf-8")):
            q.setdefault(sid, []).append(quote)
    return q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    qs = quotes()
    rows = ["# research/raw — завантажені PDF і звірка цитат", "",
            "| id | sha256 | KB | цитат знайдено | не знайдено |", "|---|---|---|---|---|"]
    for s in sources():
        url = str(s.get("url") or "")
        if s.get("access") != "open" or not re.search(r"\.pdf($|\?)|/pdf/|/download|/content$|/Download$", url):
            continue
        out = RAW / f"{s['id']}.pdf"
        if not out.exists() and not a.check:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                data = urllib.request.urlopen(req, timeout=60).read()
                if not data.startswith(b"%PDF"):
                    print(f"!  {s['id']}: відповідь не PDF ({len(data)} байт) — {url}")
                    continue
                out.write_bytes(data)
                print(f"✓  {s['id']}: {len(data)//1024} КБ")
            except Exception as e:
                print(f"✗  {s['id']}: {e}")
                continue
        if not out.exists():
            continue
        data = out.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        text = pdf_text(out)
        found, miss = [], []
        if text and not text.startswith("__ERROR__"):
            t = norm(text)
            for q in qs.get(s["id"], []):
                (found if norm(q) in t else miss).append(q)
        mark = "pypdf немає" if text is None else ("помилка читання" if text.startswith("__ERROR__") else "")
        rows.append(f"| {s['id']} | `{sha}` | {len(data)//1024} | {len(found)} {mark} | " +
                    "; ".join(f"«{m[:60]}»" for m in miss) + " |")
    (RAW / "manifest.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"manifest: {RAW / 'manifest.md'}")


if __name__ == "__main__":
    sys.exit(main())
