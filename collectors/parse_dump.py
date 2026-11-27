"""Розбір дампу з collector.js у JSON кандидатів для `rekruter.py import`.

    python collectors/parse_dump.py <файл get_page_text> [ще файли] --out <папка вакансії>/candidates_linkedin.json

Файл — збережений вивід get_page_text вкладки, де працював Collector (записи @@C@@{json}@@E@@).
Записи з тим самим url обʼєднуються (лишається останній). Записи з помилкою друкуються і пропускаються."""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "recruiter-mvp"))
import rekruter as R  # noqa: E402

REC = re.compile(r"@@C@@(.*?)@@E@@", re.S)
LI_NOISE = re.compile(r"^(Show all|Показати всі|Показати все|Show more|…see more|… більше|Follow|Стежити|Message|"
                      r"Повідомлення|Connect|Встановити контакт|Contact info|Контактна інформація|More|Ще|"
                      r"\d+ (followers|connections|підписник\w*|контакт\w*)|Activity|Активність|Posts|Дописи|"
                      r"Loaded \d+ .*|Like|Comment|Repost|Send|Подобається|Коментувати|Поширити|Надіслати)$", re.I)
HEADERS = {"experience", "досвід", "education", "освіта", "languages", "мови", "activity", "активність", "posts", "дописи"}
LI_RANGE = re.compile(rf"({R._DATE})\s*[-–—]\s*({R._DATE}|{R._PRESENT})", re.I)


def clean_lines(text: str) -> list[str]:
    out, prev = [], None
    for line in (text or "").split("\n"):
        t = line.strip()
        if not t or LI_NOISE.match(t) or t == prev:
            continue
        out.append(t)
        prev = t
    return out


def linkedin(rec: dict) -> dict:
    p = rec.get("pages") or {}
    main = clean_lines(p.get("main"))
    name = main[0] if main else None
    title = main[1] if len(main) > 1 else None
    loc = next((l for l in main[:8] if re.search(r"ukraine|україна|area|область|kyiv|київ", l, re.I)), None)
    about = ""
    for i, l in enumerate(main):
        if l.lower() in ("about", "про себе", "інформація"):
            about = "\n".join(main[i + 1:i + 15])
            break
    def body(key, n=None):
        ls = clean_lines(p.get(key))
        if ls and ls[0].lower() in HEADERS:
            ls = ls[1:]
        return ls[:n] if n else ls
    exp = body("experience")
    ranges = [(m.group(1), m.group(2)) for l in exp for m in [LI_RANGE.search(l)] if m]
    parts = [title or "", f"Локація: {loc}" if loc else "", "Про себе:\n" + about if about else "",
             "Experience\n" + "\n".join(exp),
             "Освіта\n" + "\n".join(body("education")) if body("education") else "",
             "Languages\n" + "\n".join(body("languages")) if body("languages") else "",
             "Останні пости (LinkedIn)\n" + "\n".join(body("posts", 60)) if body("posts") else ""]
    missing = [k for k in ("main", "experience", "languages", "education") if not p.get(k)]
    return {"name": name, "title": title, "location": loc, "salary": None,
            "experience_years": R._experience_years(ranges), "source": "LinkedIn", "url": rec["url"],
            "resume_text": "\n\n".join(x for x in parts if x.strip()), "_missing_pages": missing}


def portal(rec: dict) -> dict:
    src = {"workua": "Work.ua", "robotaua": "Robota.ua"}.get(rec.get("source"), rec.get("source"))
    return {"name": rec.get("name"), "title": rec.get("title"), "location": rec.get("location"),
            "experience_years": rec.get("experience_years"), "salary": rec.get("salary"),
            "skills": rec.get("skills") or [], "source": src, "url": rec.get("url"),
            "resume_text": rec.get("resume_text") or ""}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dumps", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    by_url = {}
    for f in a.dumps:
        for raw in REC.findall(Path(f).read_text(encoding="utf8")):
            raw = raw.replace('\\"', '"') if raw.startswith('{\\"') else raw  # вивід інструмента міг екранувати лапки
            try:
                rec = json.loads(raw)
            except json.JSONDecodeError as e:
                print(f"  ✗ не JSON ({e}): {raw[:80]}")
                continue
            if rec.get("error"):
                print(f"  ✗ {rec.get('url')}: {rec['error']}")
                continue
            c = linkedin(rec) if rec.get("source") == "LinkedIn" else portal(rec)
            if not c["resume_text"].strip():
                print(f"  ✗ {c['url']}: порожній текст")
                continue
            miss = c.pop("_missing_pages", [])
            if miss:
                print(f"  ! {c['url']}: не завантажились сторінки {', '.join(miss)}")
            by_url[c["url"]] = c
    out = list(by_url.values())
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
    print(f"Кандидатів: {len(out)} → {a.out}")


if __name__ == "__main__":
    main()
