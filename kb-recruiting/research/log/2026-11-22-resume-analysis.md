# Журнал пошуку: теоретична база аналізу резюме (2026-11-22)

## Постановка

- **Питання:** що відомо з досліджень про оцінку кандидатів за резюме (валідність ознак, рубрики, узгодженість, упередження, подача, ШІ-скринінг, ШІ-резюме), і що з цього випливає для скіла `recruit-ua` та інструмента `recruiter-mvp`.
- **Рішення, яке обслуговує:** які зміни в скілі й логіці рейтингу обґрунтовані доказами (пропозиції користувачу), що відкинути.
- **Тип:** «що працює» (Б, Е) + «що обов'язково» (А, для права) + «як зробити» (Д).
- **Межі:** етап резюме і першого дзвінка; не-ІТ ролі; Україна. Співбесіди — лише як суміжне (структурованість).
- **Вага:** більшість тверджень Ц2 (впливають на якість відбору і стають правилами скіла); право і персональні дані — Ц3; терміни — Ц0.

## Інвентар

У проекті вже є: звіт про готові скіли (`recruiting-skills/ЗВІТ-скіли-для-рекрутингу.md`, 17.11.2026) і тексти скілів (клас Д); практична перевірка рейтингу Academy DTEK (Claude Doc, 22.11.2026). Наукових джерел у проекті не було.

## Канали (стан 22.11.2026, хмарна сесія)

- Веб-пошук працює.
- `curl` з контейнера закрито проксі для всіх наукових хостів (arxiv, crossref, nber, iza, openalex): «CONNECT tunnel failed, 403». Тому Crossref-перевірка DOI з контейнера неможлива; існування підтверджено відкриттям самих сторінок (DOI в тексті PDF).
- Інструмент відкриття сторінок (WebFetch) читає PDF, але файлів не зберігає → `checked: secondary`; сирі PDF завантажуємо на ПК (`research/raw/`).
- protocol.ua — robots_disallowed; zakon.rada.gov.ua — закрито для роботів (за rm-tools). Текст закону — через браузер на ПК.
- Сторінка Cambridge з довгою адресою — відмова «url exceeds the maximum fetchable length».

## Запити (раунд 1)

| Клас | Запит | Що дало |
|---|---|---|
| Б | Sackett Zhang Berry Lievens 2022 revisiting validity | sackett2022 (PDF gwern) |
| Б | Van Iddekinge 2019 prehire work experience | vaniddekinge2019 (анотація) |
| Б | Kuncel 2013 mechanical vs clinical | kuncel2013 (PDF) |
| Б/Е | resume screening inter-rater reliability | лише вендорське (Kickresume) і блог interviewing.io; наукового не знайдено |
| Б | Wilson Caliskan 2024 LLM retrieval bias | wilson-caliskan2024 |
| Б | Wiles Munyikwa Horton writing assistance | wiles2023 |
| Б | Quillian 2017; Lippens 2023 meta | lippens2023 (IZA DP) |
| Б | Neumark 2019 age field experiment | neumark2019 |
| Б | Behaghel 2015; Krause 2012 anonymous CV | обидва |
| Б | Ruffle Shtudiner photo | ruffle-shtudiner2015 |
| Б | Kroft 2013 unemployment duration | kroft2013 |
| Б | Henle 2019 resume fraud | henle2019 |
| Б | Cole 2009 personality inferences from resume | cole2009 |
| Б | Sterkens 2023 spelling errors | sterkens2023 |
| Б | Liang 2023 GPT detectors non-native | liang2023 |
| Ж | Galdin Silbert 2025 AI cover letters signaling | galdin-silbert2025 |
| Б/Ж | LLM resume screening position bias 2025 | rozado2025, armstrong2024, an2025 |
| Б | Raghavan 2020 algorithmic hiring | raghavan2020 |
| А | EU AI Act Annex III | artificialintelligenceact.eu (не дослівно) |
| А | Закон «Про зайнятість населення» ст. 11 | Омбудсман 2023, Держпраці через dtkt 2025; текст норми не відкрито |
| Е | Bloomberg 2024 GPT ranks resumes | репозиторій методики |
| Б | Levashina 2014 structured interview | levashina2014 |
| Б | Quiñones 1995 experience | quinones1995 (звіт AFRL 2001) |
| Б | hobo syndrome turnover | core.ac.uk |
| укр | дискримінація при наймі Україна дослідження | Work.ua аналітика, texty.org.ua (вік) — кандидати |

## Спростування (заплановано)

- Анонімні резюме: шукали «працює» і «не працює» → Behaghel (погіршило для мігрантів) проти Krause/Åslund.
- ШІ-упередження: Wilson-Caliskan (на користь білих чоловіків) проти An 2025 / Rozado 2025 (на користь жінок) → кандидат у `q-…`.
- Досвід: Van Iddekinge (слабкий) проти Quiñones (помірний) → діагностика: міри досвіду.
