"""Очищення і збереження резюме вакансії: після parse_dump.py, перед `rekruter.py import`.

    python collectors/build.py <папка вакансії> candidates_workua.json [candidates_linkedin.json ...]

Для кожного кандидата:
  - прибирає вік, дату народження, сімейний стан (rekruter.strip_protected), email і телефони;
  - шукає витоки прізвища (Work.ua: рядок «Імʼя Прізвище, Місто (галузь)» у назві роботодавця, рядки ВЕЛИКИМИ
    літерами) — друкує попередження, нічого не вигадує;
  - перезаписує resume_text у JSON уже очищеним;
  - зберігає resumes/<портал>/<id>.md (з fsync — на мережевій папці open().write() без закриття давав 0 байт)
    і дописує resume_map.json (url -> шлях);
  - наприкінці перевіряє, що жоден файл резюме не порожній."""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "recruiter-mvp"))
import rekruter as R  # noqa: E402

PORTAL_DIR = {"Work.ua": "workua", "Robota.ua": "robotaua", "LinkedIn": "linkedin"}


def file_id(c: dict) -> str:
    u = c.get("url") or ""
    m = re.search(r"/(?:resumes|candidates)/(\d+)", u) or re.search(r"/in/([^/?#]+)", u)
    return m.group(1) if m else R.cand_id(c)


def scrub(text: str) -> str:
    text = R.strip_protected(text)
    text = R._EMAIL_RE.sub("[приховано]", text)
    return R._PHONE_RE.sub(R._mask_phone, text)


def leaks(c: dict) -> list[str]:
    out = []
    first = re.split(r"[\s(]", (c.get("name") or "").strip())[0]
    if c.get("source") != "LinkedIn" and len(first) >= 3:
        for l in c["resume_text"].split("\n"):
            m = re.search(rf"\b{re.escape(first)}\s+([А-ЯІЇЄҐA-Z][а-яіїєґʼ'a-z]{{2,}})\b", l)
            if m and not re.match(r"(Київ|Kyiv|Львів|Одеса|Дніпро|Харків)", m.group(1)) and not m.group(1).endswith(("ович", "івна", "ївна", "овна")):
                out.append(f"можливе прізвище «{m.group(1)}»: {l.strip()[:90]}")
        for l in c["resume_text"].split("\n"):
            t = l.strip()
            if re.fullmatch(r"[А-ЯІЇЄҐ]{3,}(\s+[А-ЯІЇЄҐ]{3,}){1,2}", t) and not re.search(r"ДОСВІД|ОСВІТА|НАВИЧКИ|КОНТАКТ|ПРОФІЛЬ|МОВИ", t):
                out.append(f"рядок великими літерами (можливо ПІБ): {t[:60]}")
    return out


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    run = Path(sys.argv[1])
    map_path = run / "resume_map.json"
    rmap = json.loads(map_path.read_text(encoding="utf8")) if map_path.exists() else {}
    for jf in sys.argv[2:]:
        jp = run / jf if not Path(jf).is_absolute() else Path(jf)
        data = json.loads(jp.read_text(encoding="utf8"))
        for c in data:
            c["resume_text"] = scrub(c.get("resume_text") or "")
            c.pop("age", None)
            for w in leaks(c):
                print(f"  ⚠ {c.get('url')}: {w}")
            rel = f"resumes/{PORTAL_DIR.get(c.get('source'), 'other')}/{file_id(c)}.md"
            path = run / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            head = [f"# {c.get('name') or 'Без імені'} — {c.get('title') or ''}", "",
                    f"- Джерело: {c.get('source')}", f"- Посилання: {c.get('url')}",
                    f"- Місто: {c.get('location') or '—'}", f"- Зарплатні очікування: {c.get('salary') or '—'}",
                    f"- Загальний стаж: {c.get('experience_years') or '—'} р.",
                    "- Збережено без контактів, віку і дати народження", "", "---", ""]
            with open(path, "w", encoding="utf8") as h:
                h.write("\n".join(head) + c["resume_text"] + "\n")
                h.flush()
                os.fsync(h.fileno())
            rmap[c["url"]] = rel
        with open(jp, "w", encoding="utf8") as h:
            json.dump(data, h, ensure_ascii=False, indent=1)
            h.flush()
            os.fsync(h.fileno())
        print(f"{jf}: {len(data)} резюме збережено")
    with open(map_path, "w", encoding="utf8") as h:
        json.dump(rmap, h, ensure_ascii=False, indent=1)
        h.flush()
        os.fsync(h.fileno())
    empty = [p for p in (run / "resumes").rglob("*.md") if p.is_file() and p.stat().st_size == 0]
    if empty:
        sys.exit(f"✗ Порожні файли резюме ({len(empty)}): " + ", ".join(str(p) for p in empty[:10]))
    print(f"resume_map.json: {len(rmap)} записів; порожніх файлів немає.")


if __name__ == "__main__":
    main()
