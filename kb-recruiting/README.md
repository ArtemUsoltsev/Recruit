# kb-recruiting — теоретична база аналізу резюме

Зібрано 2026-11-22 за правилами бази DevTraining (методика `C:\Claude\AppDevelopment\kb\research-method\`, формат `C:\Claude\BusinessSims\kb\CONVENTIONS.md`). Відмінності й теми — `kb/CONVENTIONS.md`.

## Що де

- `kb/concepts/rr-hub.md` — **вхід**: карта бази і порядок читання.
- `kb/concepts/` — 9 нот понять з твердженнями й мітками.
- `kb/sources/` — 46 нот джерел (наукові статті, норми, вендори, наш кейс Academy).
- `kb/questions/` — відкриті розбіжності (`q-…`).
- `kb/principles/` — наші принципи-гіпотези (`p-…`, `hypothesis`, доки не погоджено).
- `kb/instruments/proposals-recruit-ua-2026-11.md` — пропозиції змін до скіла й інструмента.
- `kb/INDEX.md` — генерований зміст. `build/` — генеровані `kb.sqlite`, `lint.md`.
- `research/log/` — журнал пошуку. `research/norms/` — тексти законів з датою і sha256. `research/raw/` — відкриті PDF і `manifest.md` зі звіркою цитат.
- `scripts/build.py`, `scripts/q.py` — копії з DevTraining; `scripts/fetch_raw.py` — завантаження PDF і звірка цитат.

## Команди (з цієї теки)

```
pip install pyyaml pypdf
python scripts/build.py          # INDEX, kb.sqlite, лінт (має бути 0 помилок)
python scripts/q.py "фото"       # пошук по базі
python scripts/q.py --backlinks kuncel2013
python scripts/fetch_raw.py      # завантажити відкриті PDF і звірити цитати
```

Граф: відкрити теку `kb-recruiting` як сховище Obsidian — посилання `[[…]]` і поля `related`, `supports`, `affects` дають граф зв'язків.

## Стан (2026-11-22)

63 ноти, 106 тверджень: Перевірено 52 (з них 9 за текстом норм, решта — за анотацією), Аналіз 29, Одне джерело 18, Консенсус 4, Розбіжність 2, Не перевірено 1. Більшість наукових джерел прочитано інструментом відкриття сторінок (`checked: secondary`); після `fetch_raw.py` і звірки цитат їх можна підняти до `fulltext`.
