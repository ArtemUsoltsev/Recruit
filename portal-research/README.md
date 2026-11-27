# Збір кандидатів з порталів (прототип)

Файли:
- `extractors/extract_candidate.js` — екстрактор, що працює **у браузері рекрутера** на відкритій сторінці Work.ua / Robota.ua.
  Визначає `window.extractSearchList()` (сторінка пошуку → список посилань і превʼю) та `window.extractCandidate()` (сторінка резюме → кандидат).
- `candidate.schema.json` — формат кандидата. Сумісний з `recruiter-mvp/rekruter.py import` (перевірено на `candidate.example.json`).
- `candidate.example.json` — приклад (дані знеособлені).

## Чому через браузер, а не HTTP-парсер
Хмарне середовище Claude не має мережевого доступу до work.ua / robota.ua / djinni.co / linkedin.com (проксі повертає 403).
Тому збір іде через Chrome рекрутера (Claude in Chrome) або через Remote Control-сесію на його компʼютері.
Плюс: це ті самі сторінки, які бачить людина, без обходу захистів.

## Як зібрати лонг-ліст (Claude in Chrome)
1. Пошук:
   - Work.ua: `https://www.work.ua/resumes-<місто>-<запит>/?page=N` (місто латиницею: kyiv, lviv…; без міста — `/resumes-<запит>/`).
   - Robota.ua: `https://robota.ua/candidates/<запит>/<місто>?page=N` (без реєстрації видно лише частину бази, напр. 324 з 1871).
2. На сторінці пошуку вставити `extract_candidate.js` → `extractSearchList()` → відібрати 20–40 посилань за заголовком/зарплатою/містом.
3. Пакетно — `../collectors/collector.js` (`Collector.portal`, див. `../collectors/README.md`). Вручну — для кожного посилання: відкрити → (Robota.ua: дочекатись рендеру ~2 с) → `extractCandidate()` → зберегти JSON.
   Темп: не частіше 1 сторінки на 3–5 с, до ~50 резюме за сесію (robots.txt Work.ua: Crawl-delay 2 с для ClaudeBot).
4. Зібраний масив → `candidates.json` → `python rekruter.py import candidates.json` → `score` → `report`.

## Чого екстрактор НЕ робить
- Не натискає «відкрити контакти» і не завантажує PDF (`/resume-file/*/download/` заборонено в robots.txt Work.ua).
- Не викликає внутрішні API порталів (напр. `employer-api.robota.ua`) напряму — лише читає DOM.
- LinkedIn цим екстрактором не читається. Для нього — `../collectors/collector.js` (`Collector.linkedin`, через акаунт АРТЕМА, не більше 30 профілів на день, рішення 22.11.2026) або ручний «Зберегти у PDF» + `rekruter.py import <папка>`.

## Відомі обмеження
- Work.ua, резюме-файл: текст береться з «версії для швидкого перегляду»; у ньому часто є прізвище, дата народження, посилання (контакти замасковано).
- Work.ua: якщо шукач приховав особисті дані, `name` = null, віку немає.
- Robota.ua: `experience_years` — загальний стаж за всіма місцями (у т.ч. непрофільними); профільний стаж має рахувати скоринг з `resume_text`.
- Верстка порталів змінюється — селектори (`[id^=resume_]`, `div.resume-link`, `lib-resume-main-info`, `alliance-shared-ui-prof-resume-*`) треба перевіряти; перевірено 17.11.2026.
