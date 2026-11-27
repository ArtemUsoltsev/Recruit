"""Самоперевірка інструмента: запускайте після кожної зміни rekruter.py або шаблону звіту.

    python tests/selftest.py

Нічого не змінює в робочих базах: усе робиться в тимчасовій папці. Код виходу 0 — усе гаразд."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import rekruter as R  # noqa: E402

FAILS = []


def check(name, cond, detail=""):
    print(("  ✓ " if cond else "  ✗ ") + name + ("" if cond else f" — {detail}"))
    if not cond:
        FAILS.append(name)


def run(*args):
    return subprocess.run([sys.executable, str(HERE / "rekruter.py"), *args], capture_output=True, text=True,
                          encoding="utf8")


print("1. Імпорт PDF з LinkedIn (examples/linkedin_pdf)")
r = run("import", str(HERE / "examples" / "linkedin_pdf"), "--dry-run")
check("обидва приклади розібрано", "готові до імпорту 2" in r.stdout, r.stdout + r.stderr)
check("без помилок читання", "не вдалося прочитати" not in r.stdout, r.stdout)
for f in sorted((HERE / "examples" / "linkedin_pdf").glob("*.pdf")):
    c = R.parse_linkedin_pdf(f)
    check(f"{f.name}: імʼя і стаж", bool(c.get("name")) and c.get("experience_years"), str(c.get("name")))
    check(f"{f.name}: без email і телефону", not R._EMAIL.search(c["resume_text"]))

print("2. Маскування особистих даних")
t = R.strip_protected("Дата народження: 01.02.1990\nУ листопаді 2015 р. нагороджений грамотою\n1990 р. н.")
check("рядок з датою народження прибрано", "1990" not in t.split("\n")[0], t)
check("«2015 р. нагороджений» не зачеплено", "2015 р. нагороджений" in t, t)
check("«1990 р. н.» приховано", "1990 р. н." not in t, t)
m = R._PHONE_RE.sub(R._mask_phone, "Юрист 2015 - 2019, тел. +380 67 123 45 67")
check("роки роботи «2015 - 2019» лишились", "2015 - 2019" in m, m)
check("телефон приховано", "123 45 67" not in m, m)

print("3. Перевірка цитат")
resume = "Організувала 12 корпоративних заходів на 200 учасників. Вела документообіг відділу."
ev = {"requirements": [{"id": "R1", "score": "3", "evidence": "«Організувала 12 корпоративних заходів»"},
                       {"id": "R2", "score": "2", "evidence": "веде документи"},
                       {"id": "R3", "score": "2", "evidence": "«керувала бюджетом на 5 млн грн»"},
                       {"id": "R4", "score": "nodata", "evidence": "у резюме не згадано"}], "gates": []}
bad = R.check_evidence(ev, resume)
check("дослівна цитата приймається", "R1" not in bad, bad)
check("бал без цитати позначено", bad.get("R2") == "noquote", bad)
check("вигадана цитата позначена", bad.get("R3") == "notfound", bad)
check("«немає даних» не перевіряється", "R4" not in bad, bad)

print("4. Вимога «одне з» (any_of)")
prof = {"title": "Тест", "requirements": [
    {"id": "R1", "text": "Досвід організації заходів", "type": "must", "weight": 30, "any_of": "A"},
    {"id": "R2", "text": "Адміністративна підтримка", "type": "must", "weight": 30, "any_of": "A"},
    {"id": "R3", "text": "Англійська B2+", "type": "must", "weight": 25},
    {"id": "R4", "text": "Excel", "type": "nice", "weight": 15}], "gates": [], "exclude_employers": []}


def ev_of(*scores):
    return {"requirements": [{"id": f"R{i + 1}", "score": s, "evidence": "x"} for i, s in enumerate(scores)],
            "gates": [], "recommendation": "maybe"}


g = lambda *s: R.compute_match(prof, ev_of(*s))["group"]  # noqa: E731
check("заходи 0, адмін 3 → Дзвонити", g("0", "3", "3", "2") == "confirmed", g("0", "3", "3", "2"))
check("заходи 1, адмін 1 → Резерв", g("1", "1", "3", "2") == "weak")
check("заходи 0, адмін 0 → Не підходить", g("0", "0", "3", "2") == "failed")
check("заходи 1, адмін «немає даних» → Уточнити", g("1", "nodata", "3", "2") == "verify")
check("звичайна must і далі обовʼязкова", g("3", "3", "0", "2") == "failed")
m = R.compute_match(prof, ev_of("0", "3", "3", "0"))
check("% для «одне з»: 0,7 × краща + 0,3 × інша", m["pct_low"] == 67.0, m["pct_low"])
check("обидві функції цінуються вище за одну",
      R.compute_match(prof, ev_of("3", "3", "3", "0"))["pct_low"] > R.compute_match(prof, ev_of("3", "0", "3", "0"))["pct_low"])
p2 = json.loads(json.dumps(prof))
for x in p2["requirements"]:
    x.pop("any_of", None)
check("мітка any_of не змінює ідентифікатор профілю", R.profile_id(prof) == R.profile_id(p2))
check("без any_of — як раніше (обидві обовʼязкові)", R.compute_match(p2, ev_of("0", "3", "3", "2"))["group"] == "failed")

print("4а. Поправки до балів (шкала англійської, умови, давність, рівень)")
el = lambda t: (R.english_level(t) or {}).get("score")  # noqa: E731
check("«Англійська — вище середнього» → 2", el("Англійська — вище середнього") == 2, el("Англійська — вище середнього"))
check("Robota.ua: рівень окремим рядком через порожній", el("Англійська\n\nВище середнього\n\nМоже проходити співбесіду на цій мові") == 2)
check("«Professional working proficiency» → 2", el("English\nProfessional working proficiency") == 2)
check("«Limited working proficiency» → 1", el("English\nLimited working proficiency") == 1)
check("«вільно» → 3", el("Англійська — вільно") == 3)
check("B2 + переклад англійською → 3", el("Англійська — Upper-Intermediate (B2)\nПереклад договорів англійською") == 3)
check("«B1/B2» → 1", el("Англійська Середній (B1/B2)") == 1)
check("суперечливі рівні не вирішуються", R.english_level("English A2-B1\nEnglish (Fluent)")["score"] is None)
check("викладання англійської — не декларація рівня", R.english_level("Проведення уроків англійської мови для дітей") is None)
pc = {"conditions": {"format": "office", "employment": "full"}}
check("Work.ua «лише дистанційно» — невідповідність",
      [x["level"] for x in R.conditions_check(pc, "Готовий працювати:\nДистанційно")] == ["mismatch"])
check("Work.ua «Дистанційно, Київ» — гаразд", R.conditions_check(pc, "Готовий працювати:\nДистанційно, Київ") == [])
check("Work.ua «неповна» — невідповідність", R.conditions_check(pc, "Вид зайнятості:\nнеповна")[0]["kind"] == "employment")
check("Robota.ua «Повна зайнятість, неповна» — гаразд", R.conditions_check(pc, "Повна зайнятість, неповна зайнятість") == [])
rg = R.job_ranges("Досвід роботи\nМенеджер\nз 03.2019 по 06.2020\nОрганізувала 40 конференцій щороку для партнерів\n"
                  "Асистент\nз 07.2020 по нині\nВела документообіг\nОсвіта\nВища, з 2010 по 2015")
check("періоди роботи без освіти", [r["start"] for r in rg] == [(2019, 3), (2020, 7)], rg)
pr = {"requirements": [{"id": "R1", "text": "Заходи", "type": "must", "weight": 50, "recency": 5}], "gates": []}
old_job = ("Event manager\nз 01.2010 по 12.2015\nОрганізувала 40 конференцій щороку для партнерів\n"
           "Офіс-менеджер\nз 01.2016 по нині\nВела документообіг")
evo = {"requirements": [{"id": "R1", "score": "3", "evidence": "«Організувала 40 конференцій щороку»"}], "gates": []}
a = R.apply_adjustments(pr, evo, {"resume_text": old_job})
check("давній досвід (понад 5 років до останньої роботи) → не вище 2", evo["requirements"][0]["score"] == "2", a)
gap_job = ("Event manager\nз 01.2014 по 12.2019\nОрганізувала 40 конференцій щороку для партнерів")
evg = {"requirements": [{"id": "R1", "score": "3", "evidence": "«Організувала 40 конференцій щороку»"}], "gates": []}
R.apply_adjustments(pr, evg, {"resume_text": gap_job})
check("перерва в кар'єрі не карається (давність — від останньої роботи, не від сьогодні)", evg["requirements"][0]["score"] == "3")
lf = R.level_flags({"title": "Помічник директора"}, "", [])
check("«Помічник директора» — не завищений рівень", not [f for f in lf if f["kind"] == "over"], lf)
check("«Операційний директор» — завищений рівень", R.level_flags({"title": "Операційний директор"}, "", [])[0]["kind"] == "over")

print("5. Дублі, транслітерація")
check("«Київ» → kyiv", R.translit("Київ") == "kyiv")
check("«Харків» → kharkiv", R.translit("Харків") == "kharkiv")
short = [{"id": "a", "name": "A", "resume_text": "Office manager at Company"},
         {"id": "b", "name": "B", "resume_text": "Office manager at Company and more text"}]
check("короткі профілі не позначаються дублями", R.find_duplicates(short) == {})

print("6. Повний цикл: імпорт → оцінки → звіт (тимчасова база)")
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    db = str(td / "t.db")
    (td / "profile.json").write_text(json.dumps(prof, ensure_ascii=False), encoding="utf8")
    cands = [{"name": "Олена Тест", "title": "Офіс-менеджер", "location": "Київ", "source": "Work.ua",
              "url": "https://example.org/1", "resume_text": resume + " Англійська: B2. Excel."},
             {"name": "Ivan Test", "title": "Event manager", "location": "Kyiv", "source": "LinkedIn",
              "url": "https://example.org/2", "resume_text": "Event manager. Organized 30 conferences. English C1."}]
    (td / "c.json").write_text(json.dumps(cands, ensure_ascii=False), encoding="utf8")
    r = run("--db", db, "import", str(td / "c.json"))
    check("імпорт", "Імпортовано 2" in r.stdout, r.stdout + r.stderr)
    ids = [R.cand_id(c) for c in cands]
    base = {"current_employers": [], "summary": "s", "strengths": [], "weaknesses": [], "contradictions": [],
            "call_questions": ["?"], "recommendation": "shortlist", "confidence": "high"}
    evs = [{"candidate_id": ids[0], **base, "gates": [], "requirements": [
        {"id": "R1", "score": "0", "evidence": "у резюме не згадано"},
        {"id": "R2", "score": "3", "evidence": "«Вела документообіг відділу»"},
        {"id": "R3", "score": "3", "evidence": "«Англійська: B2»"},
        {"id": "R4", "score": "2", "evidence": "«Excel»"}]},
        {"candidate_id": ids[1], **base, "gates": [], "requirements": [
        {"id": "R1", "score": "3", "evidence": "«Organized 30 conferences»"},
        {"id": "R2", "score": "nodata", "evidence": "у резюме не згадано"},
        {"id": "R3", "score": "3", "evidence": "«English C1»"},
        {"id": "R4", "score": "nodata", "evidence": "у резюме не згадано"}]}]
    (td / "e.json").write_text(json.dumps(evs, ensure_ascii=False), encoding="utf8")
    r = run("--db", db, "import-evals", str(td / "e.json"), "--profile", str(td / "profile.json"))
    check("імпорт оцінок", r.returncode == 0, r.stdout + r.stderr)
    r = run("--db", db, "report", "--profile", str(td / "profile.json"), "--out", str(td / "report.html"))
    check("звіт збудовано", r.returncode == 0 and (td / "report.html").exists(), r.stdout + r.stderr)
    check("обидва в «Дзвонити»", "Дзвонити: 2" in r.stdout, r.stdout)
    html = (td / "report.html").read_text(encoding="utf8")
    check("у звіті кнопка «Зберегти у файл»", "saveBtn" in html)
    check("у звіті цитати для підсвічування в резюме", "data-quotes=" in html and "qlegend" in html)
    check("пошук знає «kyiv» для «Київ»", 'kyiv' in html.split('data-s="')[1].split('"')[0] or 'kyiv' in html)
    # резюме оновили після оцінки
    cands[0]["resume_text"] += " Нове місце роботи 2026."
    (td / "c.json").write_text(json.dumps(cands, ensure_ascii=False), encoding="utf8")
    r = run("--db", db, "import", str(td / "c.json"))
    check("імпорт попереджає про оновлене резюме", "Резюме оновлено після оцінки: 1" in r.stdout, r.stdout)
    con = R.db_connect(Path(db))
    todo = R.pending(con, R.load_profile(str(td / "profile.json")))
    check("оновлене резюме стоїть у черзі на переоцінку", [c["id"] for c in todo] == [ids[0]], [c["id"] for c in todo])
    r = run("--db", db, "report", "--profile", str(td / "profile.json"), "--out", str(td / "report.html"))
    check("у звіті позначка «резюме оновлено»", "резюме оновлено</span>" in (td / "report.html").read_text(encoding="utf8"))
    # нова редакція формулювання → rebind
    p3 = json.loads(json.dumps(prof))
    p3["requirements"][3]["text"] = "Впевнений Excel"
    (td / "p3.json").write_text(json.dumps(p3, ensure_ascii=False), encoding="utf8")
    r = run("--db", db, "report", "--profile", str(td / "p3.json"), "--out", str(td / "r3.html"))
    check("звіт під нову редакцію підказує rebind", "rebind" in (r.stdout + r.stderr), r.stdout + r.stderr)
    r = run("--db", db, "rebind", "--profile", str(td / "p3.json"))
    check("rebind переносить оцінки", "Перенесено оцінок: 2" in r.stdout, r.stdout + r.stderr)

print("7. Перерахунок рейтингу в браузері = логіка rekruter.py (демо, потрібні node і playwright)")
import copy, shutil  # noqa: E402
if not shutil.which("node") or subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, cwd="/tmp").returncode:
    print("  – пропущено: немає node або playwright")
else:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); db = str(td / "d.db"); ex = HERE / "examples"; pp = str(ex / "profile_office_manager.json")
        run("--db", db, "import", str(ex / "candidates.json"))
        run("--db", db, "import-evals", str(ex / "evaluations_demo.json"), "--profile", pp)
        run("--db", db, "report", "--profile", pp, "--out", str(td / "r.html"))
        prof = R.load_profile(pp); con = R.db_connect(Path(db)); pid = R.profile_id(prof)
        base = R.ranked(con, prof)
        check("демо-звіт збудовано", (td / "r.html").exists() and len(base) > 2, len(base))
        for cfg in [{}, {"R3": {"type": "nice"}}, {"R1": {"type": "off"}, "R4": {"type": "must", "level": "high"}},
                    {"R2": {"level": "low"}, "R5": {"level": "high"}}]:
            mp = copy.deepcopy(prof); reqs = []
            for r in mp["requirements"]:
                c = cfg.get(r["id"], {}); t = c.get("type", r["type"])
                if t == "off":
                    continue
                lv0 = R.weight_level(r["weight"]); r["weight"] = r["weight"] * R.PRIORITY_PTS[c.get("level", lv0)] / R.PRIORITY_PTS[lv0]
                r["type"] = t; r["any_of"] = r.get("any_of", "") if t == "must" else ""; reqs.append(r)
            mp["requirements"] = reqs
            exp = []
            for c in base:
                ev = json.loads(con.execute("SELECT result FROM evaluations WHERE candidate_id=? AND profile_id=?",
                                            (c["id"], pid)).fetchone()[0])
                adj = R.apply_adjustments(prof, ev, c)
                ev.update(R.compute_match(mp, ev, c["resume_text"])); exp.append((c["id"], ev, adj["pen"]))
            exp.sort(key=lambda x: R.rank_key(x[1], x[2]))
            out = subprocess.run(["node", str(HERE / "tests" / "report_parity.js"), str(td / "r.html"), json.dumps(cfg)],
                                 capture_output=True, text=True, cwd="/tmp")
            got = json.loads(out.stdout) if out.returncode == 0 else {"errs": [out.stderr[-300:]], "out": []}
            want = [(i, ev["group"], f"{round(ev['pct_low'])}%" if round(ev["pct_low"]) == round(ev["pct_high"])
                     else f"{round(ev['pct_low'])}–{round(ev['pct_high'])}%") for i, ev, _ in exp]
            have = [(x["id"], x["g"], x["pct"]) for x in got["out"]]
            check(f"налаштування {json.dumps(cfg, ensure_ascii=False) or 'початкові'}: порядок, групи і % як у Python",
                  not got["errs"] and want == have, got["errs"] or [w for w, h in zip(want, have) if w != h][:3])

print()
if FAILS:
    print(f"НЕ ПРОЙДЕНО: {len(FAILS)} перевірок")
    sys.exit(1)
print("Усі перевірки пройдено.")
