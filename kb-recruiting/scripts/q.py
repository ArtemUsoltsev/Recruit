"""Пошук по базі знань без читання нот цілком (дані з build/kb.sqlite; спершу python scripts/build.py).

  python scripts/q.py "дебриф"                 топ-6 нот (id, тип, summary) і тверджень зі сніпетами; -n 20 — більше
  python scripts/q.py "перенос" --type concept   лише певного типу
  python scripts/q.py --show p-glass-box        план ноти: summary, заголовки з розмірами, ID тверджень
  python scripts/q.py --show p-glass-box --full нота цілком (шлях шукати не треба)
  python scripts/q.py --show p-glass-box Антипатерн   лише розділ (за початком заголовка)
  python scripts/q.py --show debriefing k-4d92 [k-fd69 …]  одне чи кілька тверджень
  python scripts/q.py --source Keiser           чи є джерело (автор / назва / doi / id) і де використане
  python scripts/q.py --backlinks p-glass-box   хто посилається на ноту
  python scripts/q.py --unverified [--theme 3]  черга перевірки: [Не перевірено] / [Одне джерело] / відкриті питання
  python scripts/q.py --claims "d = 0"          лише твердження
  python scripts/q.py --raw "Keiser"            пошук у сирих звітах research/ (провенанс)
  python scripts/q.py --lib "misperceptions" [--book sterman2000]   пошук у повних текстах library/

Пошук нечутливий до регістру й знаходить частини слів (≥ 3 символи): «дебриф» знайде «дебрифінгу».
Спершу шукає всі слова разом; якщо нічого — будь-яке зі слів.
"""
import argparse
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "build" / "kb.sqlite"
LIB = ROOT / "library" / "library.sqlite"


def fts_query(q: str, op: str = "AND") -> str:
    terms = [t for t in re.findall(r"[\w\-\.]+", q) if len(t) >= 3]
    if not terms:
        sys.exit("запит має містити слово щонайменше з 3 символів")
    return f" {op} ".join('"' + t.replace('"', '') + '"' for t in terms)


def snippet(text: str, q: str, width: int = 160) -> str:
    text = re.sub(r"\s+", " ", text)
    terms = [t.lower() for t in re.findall(r"[\w\-\.]+", q) if len(t) >= 3]
    low = text.lower()
    pos = min([low.find(t) for t in terms if low.find(t) >= 0] or [0])
    start = max(0, pos - width // 3)
    s = text[start:start + width]
    return ("…" if start else "") + s + ("…" if start + width < len(text) else "")


def plan(path: str, text: str):
    """План ноти: id/type/title/summary, заголовки з розмірами, твердження з початком тексту.
    Короткі розділи (≤ 160 символів, без тверджень) друкує цілком — це дешевше, ніж окремий виклик."""
    fm, body = {}, text
    m = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    if m:
        body = text[m.end():]
        key = None
        for l in m.group(1).splitlines():
            km = re.match(r"(\w+):\s*(.*)", l)
            if km:
                key, val = km.group(1), km.group(2).strip()
                fm[key] = "" if val in (">-", ">", "|", "|-") else val
            elif key and l.startswith(" "):
                fm[key] = (fm[key] + " " + l.strip()).strip()
    print(f"# {path} · {len(text)} симв.")
    for k in ("id", "type", "title", "summary"):
        if fm.get(k):
            print(f"{k}: {fm[k]}")
    sections, cur = [], ["(до першого заголовка)", 0, []]
    for l in body.splitlines():
        if re.match(r"#{2,4} ", l):
            sections.append(cur)
            cur = [l, 0, []]
            continue
        cur[1] += len(l) + 1
        cur[2].append(l)
    sections.append(cur)
    for head, size, lines in sections:
        if head.startswith("(") and not "".join(lines).strip():
            continue
        level = len(head) - len(head.lstrip("#")) if head.startswith("#") else 2
        claims = [l for l in lines if re.search(r"\^k-[\w]+\s*$", l)]
        print(f"{'  ' * (level - 2)}{head.lstrip('# ') if head.startswith('#') else head} · {size}"
              + (f" · тверджень {len(claims)}" if claims else ""))
        pad = "  " * (level - 1)
        if not claims and 0 < size <= 160:
            print(pad + " ".join(l.strip() for l in lines if l.strip()))
        for l in claims:
            blk = re.search(r"\^(k-[\w]+)\s*$", l).group(1)
            t = re.sub(r"\s+", " ", re.sub(r"\^k-[\w]+\s*$", "", l).lstrip(" -*0-9."))
            lm = re.match(r"\[([^\]]+)\]\s*", t)
            lab, t = (lm.group(1), t[lm.end():]) if lm else ("", t)
            print(f"{pad}{blk} [{lab}] {t[:80]}{'…' if len(t) > 80 else ''}")
    print(f"→ розділ: q.py --show {fm.get('id', '<id>')} <Заголовок> · твердження: --show {fm.get('id', '<id>')} k-xxxx[ k-yyyy] · ціла нота: --full")


def show(con, nid: str, part, full=False):
    """Друкує план ноти, її розділ (за початком заголовка), одне твердження (k-xxxx) або ноту цілком (--full)."""
    r = con.execute("SELECT path FROM notes WHERE id = ?", (nid,)).fetchone()
    if not r:
        sys.exit(f"ноти [[{nid}]] немає; пошук: q.py \"{nid}\"")
    text = (ROOT / r[0]).read_text(encoding="utf-8")
    if not part and not full:
        return plan(r[0], text)
    print(f"# {r[0]}")
    if not part:
        print(text)
        return
    lines = text.splitlines()
    if part.lstrip("^").startswith("k-"):
        for b in part.split():
            blk = "^" + b.lstrip("^")
            print("\n".join(l for l in lines if l.rstrip().endswith(blk)) or f"твердження {blk} не знайдено")
        return
    is_head = lambda l: re.match(r"#+ ", l)
    start = next((i for i, l in enumerate(lines) if is_head(l) and l.lstrip("# ").lower().startswith(part.lower())), None)
    if start is None:
        sys.exit(f"розділу «{part}» немає; є: " + " | ".join(l.lstrip("# ") for l in lines if is_head(l)))
    level = len(lines[start]) - len(lines[start].lstrip("#"))
    end = next((j for j in range(start + 1, len(lines))
                if is_head(lines[j]) and len(lines[j]) - len(lines[j].lstrip("#")) <= level), len(lines))
    print("\n".join(lines[start:end]))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", nargs="?")
    ap.add_argument("--type")
    ap.add_argument("--theme")
    ap.add_argument("--show", nargs="+", metavar="ID [РОЗДІЛ]")
    ap.add_argument("--full", action="store_true", help="з --show: нота цілком замість плану")
    ap.add_argument("--source")
    ap.add_argument("--backlinks")
    ap.add_argument("--unverified", action="store_true")
    ap.add_argument("--claims")
    ap.add_argument("--raw")
    ap.add_argument("--lib")
    ap.add_argument("--book")
    ap.add_argument("-n", "--limit", type=int, help="скільки збігів (пошук — 6, інше — 12)")
    a = ap.parse_args()

    if a.raw:
        return raw_search(a.raw, a.limit or 12)
    if a.lib:
        return lib_search(a.lib, a.book, a.limit or 12)
    if not DB.exists():
        sys.exit("немає build/kb.sqlite — спершу python scripts/build.py")
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row

    if a.show:
        return show(con, a.show[0], " ".join(a.show[1:]) or None, a.full)
    if a.full:
        sys.exit("--full лише разом із --show: q.py --show <id> --full")
    if a.source:
        like = f"%{a.source}%"
        rows = con.execute("""SELECT s.*, n.summary FROM sources s JOIN notes n ON n.id = s.id
                              WHERE s.id LIKE ? OR s.authors LIKE ? OR s.title LIKE ? OR s.doi LIKE ? OR n.aliases LIKE ?
                              ORDER BY s.kind = 'ai-research', s.year = '', s.year LIMIT ?""", (like,) * 5 + (a.limit or 12,)).fetchall()
        if not rows:
            print(f"джерела «{a.source}» у базі немає")
        for r in rows:
            users = [x[0] for x in con.execute("SELECT DISTINCT src FROM links WHERE dst = ? AND src != ?", (r["id"], r["id"]))]
            print(f"[[{r['id']}]] {r['kind']} · {r['year']} · checked={r['checked']} · design={r['design'] or '—'}")
            print(f"   {r['authors']} — {r['title']}" + (f" · doi:{r['doi']}" if r["doi"] else ""))
            print(f"   використано в {len(users)}: {', '.join(users[:15])}{' …' if len(users) > 15 else ''}")
        return
    if a.backlinks:
        rows = con.execute("""SELECT l.src, n.type, n.title, group_concat(DISTINCT l.anchor) a FROM links l
                              JOIN notes n ON n.id = l.src WHERE l.dst = ? AND l.src != ? GROUP BY l.src""",
                           (a.backlinks, a.backlinks)).fetchall()
        print(f"на [[{a.backlinks}]] посилаються {len(rows)}:")
        for r in rows:
            print(f"  [[{r['src']}]] {r['type']} · {r['title']}" + (f" (→ {r['a']})" if r["a"] else ""))
        return
    if a.unverified:
        cond, args = "", []
        if a.theme:
            cond, args = " AND (',' || n.theme || ',') LIKE ?", [f"%,{a.theme},%"]
        rows = con.execute(f"""SELECT c.*, n.title FROM claims c JOIN notes n ON n.id = c.note
                               WHERE c.label IN ('Не перевірено', 'Одне джерело'){cond}
                               ORDER BY c.label, c.note LIMIT ?""", args + [(a.limit or 12) * 3]).fetchall()
        for r in rows:
            print(f"[{r['label']}] [[{r['note']}#^{r['block']}]] {snippet(r['text'], '', 140)}")
        qs = con.execute(f"""SELECT n.id, n.title FROM notes n WHERE n.type = 'question'
                             AND n.state = 'open'{cond}""", args).fetchall()
        print(f"\nвідкриті питання ({len(qs)}):")
        for r in qs:
            print(f"  [[{r['id']}]] {r['title']}")
        return

    q = a.claims or a.query
    if not q:
        ap.print_help()
        return

    lim = a.limit or 6
    short = lambda t, w: (t[:w].rstrip() + "…") if t and len(t) > w else (t or "")

    def note_rows(fq):
        cond = " AND n.type = ?" if a.type else ""
        args = [fq] + ([a.type] if a.type else [])
        total = con.execute(f"SELECT count(*) FROM fts_notes f JOIN notes n ON n.id = f.id WHERE fts_notes MATCH ?{cond}",
                            args).fetchone()[0]
        return total, con.execute(f"""SELECT n.id, n.type, n.title, n.summary, bm25(fts_notes, 5, 3, 2, 3, 1) s
                                      FROM fts_notes f JOIN notes n ON n.id = f.id
                                      WHERE fts_notes MATCH ?{cond} ORDER BY s LIMIT ?""", args + [lim]).fetchall()

    def claim_rows(fq):
        """Не більше двох тверджень з однієї ноти — решту видно в її плані."""
        out, per = [], {}
        for r in con.execute("""SELECT note, block, label, text FROM fts_claims WHERE fts_claims MATCH ?
                                ORDER BY bm25(fts_claims) LIMIT ?""", (fq, lim * 4)):
            if per.get(r["note"], 0) < 2 and len(out) < lim:
                per[r["note"]] = per.get(r["note"], 0) + 1
                out.append(r)
        return out

    fq = fts_query(q)
    total, nrows = (0, []) if a.claims else note_rows(fq)
    rows = claim_rows(fq)
    if not nrows and not rows and " AND " in fq:
        print("усіх слів разом немає — збіги з будь-яким словом:")
        fq = fts_query(q, "OR")
        total, nrows = (0, []) if a.claims else note_rows(fq)
        rows = claim_rows(fq)
    if not a.claims:
        print(f"ноти ({len(nrows)} з {total}):")
        for r in nrows:
            print(f"  [[{r['id']}]] {r['type']} · {short(r['title'], 60)} — {short(r['summary'], 90)}")
    print(f"твердження ({len(rows)}):")
    for r in rows:
        print(f"  [{r['label']}] [[{r['note']}#^{r['block']}]] {snippet(r['text'], q, 100)}")
    print("→ план ноти: q.py --show <id> · більше збігів: -n 20")


def raw_search(q: str, limit: int):
    pat = re.compile(re.escape(q), re.I)
    n = 0
    for p in sorted((ROOT / "research").rglob("*.md")):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if pat.search(line):
                print(f"{p.relative_to(ROOT).as_posix()}:{i}: {snippet(line, q)}")
                n += 1
                if n >= limit:
                    return


def lib_search(q: str, book, limit: int):
    if not LIB.exists():
        sys.exit("бібліотеки library/library.sqlite ще немає")
    con = sqlite3.connect(LIB)
    cond, args = (" AND book = ?", [book]) if book else ("", [])
    rows = con.execute(f"""SELECT book, page, snippet(fts_pages, 2, '[', ']', '…', 24) FROM fts_pages
                           WHERE fts_pages MATCH ?{cond} ORDER BY bm25(fts_pages) LIMIT ?""",
                       [fts_query(q)] + args + [limit]).fetchall()
    for book_, page, snip in rows:
        print(f"{book_} {page}: {snip}")   # page — готова адреса: «с. 112» або «гл. 12 ¶8»


if __name__ == "__main__":
    main()
