"""Збирає похідні файли бази знань і перевіряє її (лінт).

Вхід: Markdown-ноти сховища (kb/, games/, courses/, clients/, docs/ …).
Вихід (усе генерується, руками не правити):
  kb/INDEX.md        — карта бази для людини й Claude
  build/kb.sqlite    — таблиці notes, claims, links, sources + FTS для scripts/q.py
  build/lint.md      — помилки й попередження
  build/coverage.md  — етапи методології × принципи й інструменти

Запуск:
  python scripts/build.py            # зібрати й перевірити (код виходу 1, якщо є помилки)
  python scripts/build.py --new-id 3 # видати 3 вільні блок-ID для тверджень
Нове твердження можна закінчити плейсхолдером ^k-new: build замінить його вільним ID у самому файлі.
"""
import argparse
import datetime as dt
import random
import re
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
KB = ROOT / "kb"
BUILD = ROOT / "build"
INDEX = KB / "INDEX.md"

# теки поза сховищем знань (так само виключені в .obsidian/app.json)
IGNORED_DIRS = {"research", "library", "build", "scripts", ".claude", ".obsidian", ".git", "_templates", "__pycache__", ".trash", "_inbox", "zbirka-treningu"}  # _inbox — пакети до перенесення; zbirka-treningu — згенерована збірка
NOTE_ROOTS = ("kb", "games", "courses", "clients")

TYPES = {
    "concept": "concepts", "source": "sources", "product": "products", "mechanic": "mechanics",
    "method": "methods", "instrument": "instruments", "market": "market-ua", "question": "questions",
    "playbook": "playbooks", "path": "paths", "principle": "principles",
    "stage": "theory/method-v1", "decision": "theory/decisions",
}
EXTRA_DIRS = {"concept": ("claude-ui",)}  # DevTraining: тематичні розділи поняття поза kb/concepts/
TYPE_TITLES = {
    "concept": "Поняття", "principle": "Наші принципи", "stage": "Методологія v1 (етапи)",
    "playbook": "Сценарії задач", "path": "Шляхи (курси)", "question": "Відкриті питання",
    "method": "Чужі методології", "instrument": "Інструменти", "mechanic": "Механіки",
    "product": "Продукти ринку", "market": "Ринок України", "decision": "Журнал рішень",
    "source": "Джерела",
}
INDEX_FULL = {"playbook"}                                     # типи з повним summary в INDEX
INDEX_TITLED = {"concept", "principle", "decision", "path"}   # з короткою назвою; решта — лише ID одним рядком
FULL_MAX = 25                                                 # більше нот типу — без summary
INDEX_ORDER = ["concept", "principle", "stage", "playbook", "path", "question", "method",
               "instrument", "mechanic", "product", "market", "decision"]
COMMON_REQUIRED = ["id", "type", "title", "summary", "status", "updated"]
TYPE_REQUIRED = {
    "source": ["kind", "checked"],
    "principle": ["p_status", "supports"],
    "question": ["q_status", "priority"],
    "stage": ["order", "gate"],
    "market": ["as_of"],
}
DATED_KINDS = {"meta-analysis", "study", "review", "book", "chapter", "article"}  # рік обов'язковий (попередження)
ENUMS = {
    "status": {"draft", "stable", "needs-review"},
    "kind@source": {"meta-analysis", "study", "review", "book", "chapter", "article", "web", "vendor",
                    "report", "ai-research", "interview"},
    "checked": {"none", "abstract", "secondary", "fulltext"},
    "access": {"open", "paywall", "own-pdf", "own-epub", None, ""},
    "design": {"meta-analysis", "review", "rct", "quasi", "correlational", "case", "expert", "vendor-claim",
               "ai-synthesis", None, ""},
    "p_status": {"hypothesis", "adopted", "tested", "retired"},
    "q_status": {"open", "resolved", "parked"},
    "priority": {"high", "medium", "low"},
}
LABELS = ["Перевірено", "Консенсус", "Одне джерело", "Не перевірено", "Розбіжність", "Аналіз"]
NEEDS_SOURCE = {"Перевірено", "Консенсус", "Одне джерело"}

FM_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.S)
LINK_RE = re.compile(r"\[\[([^\[\]|#]+?)(?:#([^\[\]|]*))?(?:\|[^\[\]]*)?\]\]")
BLOCK_RE = re.compile(r"\s\^(k-[0-9a-f]{4})\s*$")
CLAIM_RE = re.compile(r"^\s*[-*]\s+\*{0,2}\[(" + "|".join(LABELS) + r")(?::([^\]]*))?\]\*{0,2}\s+(.*)$")
FENCE_RE = re.compile(r"^(```|~~~).*?^\1", re.S | re.M)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
QUOTE_RE = re.compile(r"«([^»]{40,})»|\"([^\"\n]{40,})\"|“([^”]{40,})”")


def strip_code(text: str) -> str:
    """Прибирає блоки й вставки коду, зберігаючи кількість рядків (для номерів рядків)."""
    text = FENCE_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    return INLINE_CODE_RE.sub("", text)


def iter_vault_files():
    for p in ROOT.rglob("*"):
        rel = p.relative_to(ROOT)
        if any(part in IGNORED_DIRS for part in rel.parts[:-1]) or p.is_dir():
            continue
        yield p, rel


def frontmatter_links(value):
    if isinstance(value, str):
        yield from LINK_RE.finditer(value)
    elif isinstance(value, list):
        for v in value:
            yield from frontmatter_links(v)
    elif isinstance(value, dict):
        for v in value.values():
            yield from frontmatter_links(v)


class Lint:
    def __init__(self):
        self.items = []

    def err(self, path, msg, line=None):
        self.items.append(("error", str(path).replace("\\", "/"), line, msg))

    def warn(self, path, msg, line=None):
        self.items.append(("warn", str(path).replace("\\", "/"), line, msg))

    @property
    def errors(self):
        return [i for i in self.items if i[0] == "error"]


def load(lint: Lint):
    """Повертає (targets, notes): усі імена файлів сховища і розібрані ноти."""
    targets = defaultdict(list)  # stem або ім'я з розширенням -> [rel]
    notes = {}
    for p, rel in iter_vault_files():
        if p.suffix.lower() == ".md":
            targets[p.stem].append(rel)
        targets[p.name].append(rel)
    for stem, rels in targets.items():
        mds = [r for r in rels if r.suffix.lower() == ".md"]
        if len(mds) > 1 and not stem.endswith(".md"):
            lint.err(mds[0], f"ім'я файлу «{stem}» не унікальне в сховищі: {', '.join(map(str, mds))}")

    for p, rel in iter_vault_files():
        if p.suffix.lower() != ".md" or rel.parts[0] not in NOTE_ROOTS or p == INDEX:
            continue
        raw = p.read_text(encoding="utf-8")
        m = FM_RE.match(raw)
        fm, body, body_line0 = {}, raw, 1
        if m:
            try:
                fm = yaml.safe_load(m.group(1)) or {}
            except yaml.YAMLError as e:
                lint.err(rel, f"frontmatter не розбирається YAML: {str(e).splitlines()[0]}")
                fm = {}
            body = raw[m.end():]
            body_line0 = raw[:m.end()].count("\n") + 1
        if not isinstance(fm, dict):
            lint.err(rel, "frontmatter має бути словником")
            fm = {}
        if fm.get("type") == "meta" or rel.parts[0] != "kb" and not fm:
            continue
        notes[p.stem] = {"rel": rel, "fm": fm, "body": body, "line0": body_line0, "raw": raw}
    return targets, notes


def resolve(name: str, targets) -> bool:
    name = name.strip()
    return name in targets or Path(name).name in targets


def analyse(targets, notes, lint: Lint):
    claims, links, blocks = [], [], defaultdict(list)
    for nid, n in notes.items():
        rel, fm, body = n["rel"], n["fm"], n["body"]
        t = fm.get("type")
        # --- frontmatter
        if fm.get("id") != nid:
            lint.err(rel, f"id «{fm.get('id')}» не дорівнює імені файлу «{nid}»")
        for f in COMMON_REQUIRED + TYPE_REQUIRED.get(t, []):
            if f not in fm or fm[f] in (None, "") and f not in ("supports",):
                lint.err(rel, f"бракує обов'язкового поля «{f}»")
        if t == "source" and fm.get("kind") in DATED_KINDS and not fm.get("year"):
            lint.warn(rel, f"для kind={fm.get('kind')} бракує року (year)")
        if t not in TYPES:
            lint.err(rel, f"невідомий тип «{t}»")
        elif rel.parts[0] == "kb" and not str(rel.parent).replace("\\", "/").endswith((TYPES[t],) + EXTRA_DIRS.get(t, ())):
            lint.warn(rel, f"нота типу {t} лежить не в kb/{TYPES[t]}/")
        for key, allowed in ENUMS.items():
            field, _, only = key.partition("@")
            if only and t != only:
                continue
            if field in fm and fm[field] not in allowed:
                lint.err(rel, f"поле «{field}» = «{fm[field]}», дозволено: {', '.join(sorted(a for a in allowed if a))}")
        summ = fm.get("summary") or ""
        if len(str(summ)) > 200:
            lint.warn(rel, f"summary {len(str(summ))} символів (≤ 200)")
        if t == "principle" and fm.get("p_status") not in (None, "hypothesis") and not fm.get("supports"):
            lint.err(rel, "принцип без «supports» може мати лише p_status: hypothesis")
        if t == "product" and fm.get("pricing") and not fm.get("as_of"):
            lint.warn(rel, "є pricing, але немає as_of")
        size = len(n["raw"])
        if size > 12000:
            lint.warn(rel, f"нота {size} символів (> 12 тис.) — розділити")

        # --- посилання з frontmatter
        for m in frontmatter_links(fm):
            links.append((nid, m.group(1).strip(), m.group(2) or "", "frontmatter", None))

        # --- тіло: посилання, блоки, твердження
        clean = strip_code(body)
        for i, line in enumerate(clean.splitlines()):
            ln = n["line0"] + i
            for m in LINK_RE.finditer(line):
                links.append((nid, m.group(1).strip(), m.group(2) or "", "body", ln))
            b = BLOCK_RE.search(line)
            if b:
                blocks[b.group(1)].append((nid, ln))
            cm = CLAIM_RE.match(line)
            if cm:
                label, detail, text = cm.group(1), (cm.group(2) or "").strip(), cm.group(3)
                block = b.group(1) if b else None
                text = BLOCK_RE.sub("", text).strip()
                cites = [x.group(1).strip() for x in LINK_RE.finditer(text)]
                claims.append({"note": nid, "block": block, "label": label, "detail": detail,
                               "text": text, "cites": cites, "line": ln})
                if not block:
                    lint.warn(rel, f"твердження без блок-ID: «{text[:60]}…»", ln)
            for q in QUOTE_RE.finditer(line):
                quote = next(g for g in q.groups() if g)
                if len(quote.split()) > 25:
                    lint.warn(rel, f"цитата {len(quote.split())} слів (> 25): «{quote[:50]}…»", ln)

    for bid, where in blocks.items():
        if len(where) > 1:
            for nid, ln in where:
                lint.err(notes[nid]["rel"], f"блок-ID ^{bid} повторюється ({len(where)} рази)", ln)

    block_owner = {bid: where[0][0] for bid, where in blocks.items()}
    for src, dst, anchor, where, ln in links:
        if not resolve(dst, targets):
            lint.err(notes[src]["rel"], f"бите посилання [[{dst}]]", ln)
        elif anchor.startswith("^") and block_owner.get(anchor[1:]) != Path(dst).stem:
            lint.err(notes[src]["rel"], f"посилання на неіснуючий блок [[{dst}#{anchor}]]", ln)

    for c in claims:
        rel = notes[c["note"]]["rel"]
        src_notes = [x for x in c["cites"] if notes.get(x, {}).get("fm", {}).get("type") == "source"]
        if c["label"] in NEEDS_SOURCE and not src_notes:
            lint.err(rel, f"[{c['label']}] без посилання на ноту-джерело: «{c['text'][:60]}…»", c["line"])
        if c["label"] == "Розбіжність" and not any(x.startswith("q-") for x in c["cites"]):
            lint.err(rel, f"[Розбіжність] без посилання на питання q-…: «{c['text'][:60]}…»", c["line"])
        if c["label"] == "Перевірено" and src_notes and all(
                notes[x]["fm"].get("checked") in (None, "none") for x in src_notes):
            lint.warn(rel, f"[Перевірено], але жодне джерело не має checked ≠ none: «{c['text'][:50]}…»", c["line"])

    try:
        tracked = subprocess.run(["git", "ls-files", "library", "build"], cwd=ROOT,
                                 capture_output=True, text=True).stdout.split()
        for f in tracked:
            lint.err(f, "файл з library/ або build/ під git — прибрати з індексу (git rm --cached)")
    except FileNotFoundError:
        pass
    return claims, links, blocks


def write_sqlite(notes, claims, links):
    BUILD.mkdir(exist_ok=True)
    db = BUILD / "kb.sqlite"
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.executescript("""
    CREATE TABLE notes(id TEXT PRIMARY KEY, type TEXT, title TEXT, summary TEXT, aliases TEXT,
                       theme TEXT, status TEXT, state TEXT, updated TEXT, path TEXT, chars INT);
    CREATE TABLE claims(note TEXT, block TEXT, label TEXT, detail TEXT, text TEXT, cites TEXT, line INT);
    CREATE TABLE links(src TEXT, dst TEXT, anchor TEXT, field TEXT);
    CREATE TABLE sources(id TEXT PRIMARY KEY, kind TEXT, authors TEXT, year TEXT, title TEXT, venue TEXT,
                         doi TEXT, url TEXT, checked TEXT, design TEXT, file TEXT, sha256 TEXT);
    CREATE VIRTUAL TABLE fts_notes USING fts5(id, title, summary, aliases, body, tokenize='trigram');
    CREATE VIRTUAL TABLE fts_claims USING fts5(note, block, label, text, tokenize='trigram');
    """)
    for nid, n in notes.items():
        fm = n["fm"]
        al = fm.get("aliases") or []
        al = " | ".join(map(str, al)) if isinstance(al, list) else str(al)
        theme = fm.get("theme") or []
        theme = ",".join(map(str, theme)) if isinstance(theme, list) else str(theme)
        con.execute("INSERT INTO notes VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (nid, fm.get("type"), fm.get("title"), str(fm.get("summary") or ""), al, theme,
                     fm.get("status"), fm.get("q_status") or fm.get("p_status"), str(fm.get("updated") or ""), str(n["rel"]).replace("\\", "/"),
                     len(n["raw"])))
        con.execute("INSERT INTO fts_notes VALUES(?,?,?,?,?)",
                    (nid, str(fm.get("title") or ""), str(fm.get("summary") or ""), al, n["body"]))
        if fm.get("type") == "source":
            authors = fm.get("authors") or []
            authors = "; ".join(map(str, authors)) if isinstance(authors, list) else str(authors)
            con.execute("INSERT INTO sources VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (nid, fm.get("kind"), authors, str(fm.get("year") or ""), str(fm.get("title") or ""),
                         str(fm.get("venue") or ""), str(fm.get("doi") or ""), str(fm.get("url") or ""),
                         fm.get("checked"), fm.get("design"), str(fm.get("file") or ""), str(fm.get("sha256") or "")))
    for c in claims:
        con.execute("INSERT INTO claims VALUES(?,?,?,?,?,?,?)",
                    (c["note"], c["block"], c["label"], c["detail"], c["text"], " ".join(c["cites"]), c["line"]))
        con.execute("INSERT INTO fts_claims VALUES(?,?,?,?)", (c["note"], c["block"], c["label"], c["text"]))
    for src, dst, anchor, where, _ in links:
        con.execute("INSERT INTO links VALUES(?,?,?,?)", (src, Path(dst).stem, anchor, where))
    con.commit()
    con.close()


def write_index(notes, claims):
    by_type = defaultdict(list)
    for nid, n in notes.items():
        by_type[n["fm"].get("type")].append(nid)
    labels = Counter(c["label"] for c in claims)
    open_q = [q for q in by_type["question"] if notes[q]["fm"].get("q_status") == "open"]
    src_kinds = Counter(notes[s]["fm"].get("kind") for s in by_type["source"])
    checked = Counter(notes[s]["fm"].get("checked") for s in by_type["source"])
    out = [
        "---", "id: INDEX", "type: meta", "title: Карта бази знань (згенеровано)", "---", "",
        "# Карта бази знань",
        "",
        f"> [!note] Згенеровано `scripts/build.py` {dt.date.today().isoformat()}. Не редагувати.",
        "> Як читати й правити — [[CONVENTIONS]] і `CLAUDE.md`. Пошук: `python scripts/q.py \"запит\"`; план ноти: `q.py --show <id>`, далі розділ `--show <id> <Заголовок>` або твердження `--show <id> k-xxxx`.",
        "",
        "**Обсяг:** " + " · ".join(f"{TYPE_TITLES.get(t, t)} {len(by_type[t])}" for t in INDEX_ORDER + ["source"] if by_type[t]),
        "",
        f"**Твердження:** {len(claims)} — " + " · ".join(f"{l} {labels[l]}" for l in LABELS if labels[l]),
        "",
        f"**Джерела:** {len(by_type['source'])} — за видом: " + ", ".join(f"{k} {v}" for k, v in src_kinds.most_common()) +
        "; прочитано нами: " + ", ".join(f"{k} {v}" for k, v in checked.most_common()) +
        ". Окремо не перелічуються: `q.py --source <автор|назва|doi>`.",
        "",
    ]
    mig = ROOT / "knowledge-base" / "MIGRATION.md"
    if mig.exists():
        left = len(re.findall(r"\| (?:ні|частково) \|", mig.read_text(encoding="utf-8")))
        out += [(f"**Ще в архіві v1:** {left} підрозділів не перенесено — див. `knowledge-base/MIGRATION.md`." if left else
                 "**Архів v1** перенесено повністю; мапа «розділ архіву → ноти» — `knowledge-base/MIGRATION.md`."), ""]
    # Бюджет INDEX ≈ 2–3 тис. токенів: summary лише для сценаріїв задач; поняття, принципи, рішення — коротка назва;
    # решта типів — ID одним рядком (ID — змістовні слаги). Пошук за змістом — q.py.
    short = lambda s: re.split(r" — | \(", str(s or ""))[0].strip()
    for t in ["playbook"] + [x for x in INDEX_ORDER if x != "playbook"]:
        ids = sorted(by_type[t], key=lambda i: (notes[i]["fm"].get("order") or 0, str(notes[i]["fm"].get("title") or i)))
        if t == "question":
            ids = [q for q in ids if q in open_q]
        if not ids:
            continue
        out.append(f"## {TYPE_TITLES[t]}" + (" (відкриті)" if t == "question" else "") + f" — {len(ids)}")
        if t == "stage":
            out += [" → ".join(f"[[{i}]] " + re.sub(r"^Етап \d+\. ", "", str(notes[i]["fm"].get("title") or ""))
                               for i in ids), ""]
            continue
        if t == "question":
            high = [q for q in ids if notes[q]["fm"].get("priority") == "high"]
            out += [f"- [[{q}]] {notes[q]['fm'].get('title') or ''}" for q in high]
            rest = sorted(q for q in ids if q not in high)
            if rest:
                out.append("- інші: " + " · ".join(f"[[{q}]]" for q in rest) + " (черга — `q.py --unverified`)")
            out.append("")
            continue
        if t not in INDEX_FULL | INDEX_TITLED:
            out += [" · ".join(f"[[{i}]]" for i in sorted(ids)), ""]
            continue
        full = t in INDEX_FULL and len(ids) <= FULL_MAX
        for i in ids:
            fm = notes[i]["fm"]
            extra = f" · {fm.get('p_status')}" if t == "principle" else ""
            tail = f" — {str(fm.get('summary') or '').strip()}" if full else ""
            out.append(f"- [[{i}]] {fm.get('title') if full else short(fm.get('title'))}{extra}{tail}")
        out.append("")
    INDEX.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")


def write_coverage(notes):
    stages = sorted([i for i, n in notes.items() if n["fm"].get("type") == "stage"],
                    key=lambda i: notes[i]["fm"].get("order") or 0)
    lines = ["# Покриття методології (згенеровано)", ""]
    if not stages:
        lines.append("Етапів методології в kb/theory/method-v1/ ще немає.")
    else:
        lines += ["| Етап | Принципи | Інструменти |", "|---|---|---|"]
        for s in stages:
            fm = notes[s]["fm"]
            pr = [m.group(1) for m in frontmatter_links(fm.get("principles") or [])]
            ins = [m.group(1) for m in frontmatter_links(fm.get("instruments") or [])]
            ins += [i for i, n in notes.items() if n["fm"].get("type") == "instrument"
                    and s in [m.group(1) for m in frontmatter_links(n["fm"].get("stage") or [])]]
            lines.append(f"| {s} {fm.get('title','')} | {', '.join(sorted(set(pr))) or '**—**'} | "
                         f"{', '.join(sorted(set(ins))) or '**—**'} |")
    (BUILD / "coverage.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_lint(lint: Lint):
    rows = sorted(lint.items, key=lambda x: (x[0] != "error", x[1], x[2] or 0))
    out = [f"# Лінт бази ({dt.datetime.now():%Y-%m-%d %H:%M})", "",
           f"Помилок: {len(lint.errors)} · попереджень: {len(rows) - len(lint.errors)}", ""]
    out += [f"- **{'ПОМИЛКА' if k == 'error' else 'увага'}** `{p}{':' + str(l) if l else ''}` — {m}" for k, p, l, m in rows]
    (BUILD / "lint.md").write_text("\n".join(out) + "\n", encoding="utf-8")


def new_ids(n: int):
    used = set()
    for p, rel in iter_vault_files():
        if p.suffix.lower() == ".md":
            used |= set(re.findall(r"\^(k-[0-9a-f]{4})", p.read_text(encoding="utf-8")))
    free = [f"k-{x:04x}" for x in range(0x10000) if f"k-{x:04x}" not in used]
    return random.sample(free, n)


def fill_new_ids() -> int:
    """Замінює плейсхолдери ^k-new у нотах вільними блок-ID (на місці)."""
    pat = re.compile(r"(?<=\s)\^k-new(?=\s*$)", re.M)
    files = [(p, p.read_text(encoding="utf-8")) for p, rel in iter_vault_files()
             if p.suffix.lower() == ".md" and rel.parts[0] in NOTE_ROOTS]
    need = sum(len(pat.findall(t)) for _, t in files)
    if not need:
        return 0
    ids = iter(new_ids(need))
    for p, text in files:
        if pat.search(text):
            p.write_text(pat.sub(lambda m: "^" + next(ids), text), encoding="utf-8")
    return need


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--new-id", type=int, metavar="N", help="видати N вільних блок-ID")
    ap.add_argument("-q", "--quiet", action="store_true")
    a = ap.parse_args()
    if a.new_id:
        print("\n".join("^" + i for i in new_ids(a.new_id)))
        return 0
    filled = fill_new_ids()
    if filled:
        print(f"підставлено нових блок-ID: {filled}")
    lint = Lint()
    targets, notes = load(lint)
    claims, links, _ = analyse(targets, notes, lint)
    write_sqlite(notes, claims, links)
    write_index(notes, claims)
    write_coverage(notes)
    write_lint(lint)
    errs, warns = len(lint.errors), len(lint.items) - len(lint.errors)
    print(f"ноти {len(notes)} · твердження {len(claims)} · посилання {len(links)} · помилок {errs} · попереджень {warns}")
    if not a.quiet:
        for k, p, l, m in sorted(lint.items, key=lambda x: x[0] != "error")[:25]:
            print(f"  {'ERR ' if k == 'error' else 'warn'} {p}{':' + str(l) if l else ''} — {m}")
        if len(lint.items) > 25:
            print(f"  … ще {len(lint.items) - 25}, див. build/lint.md")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
