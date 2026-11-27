# Recruit — рекрутинг на не-ІТ вакансії з Claude

Набір для рекрутера: скіл Claude `recruit-ua` (алгоритм «від опису вакансії до звіту для прозвону»), інструмент рейтингу кандидатів `rekruter.py`, скрипти збору резюме з Work.ua / Robota.ua / LinkedIn і база знань з аналізу резюме.

> У репозиторії **немає персональних даних кандидатів**. Прогони конкретних вакансій (резюме, оцінки, звіти, фото, бази) зберігаються локально у рекрутера і закриті `.gitignore`. Демо-кандидати в `examples/` вигадані (позначка «(тест)», адреси `example.com`).

## Що де

| Тека | Що всередині |
|---|---|
| `recruiting-skills/recruit-ua/` | скіл `SKILL.md` (v4) і шаблони папки вакансії (`templates/`) |
| `recruiter-mvp/` | `rekruter.py` (профіль → імпорт → оцінка → звіт HTML + Excel), шаблон звіту, тести, демо; докладно в `recruiter-mvp/README.md` |
| `collectors/` | збір резюме з порталів (`collector.js`, `parse_dump.py`, `build.py`, `photos.js`); процедура в `collectors/README.md` |
| `portal-research/` | екстрактор картки кандидата Work.ua / Robota.ua і схема формату |
| `kb-recruiting/` | база знань: дослідження про валідність резюме, упередження, оцінку LLM, право УА/ЄС |

## Як почати

1. **Скіл.** Завантажте теку `recruiting-skills/recruit-ua/` (запакуйте в zip) у claude.ai → Settings → Capabilities → Skills, або покладіть у `~/.claude/skills/recruit-ua/` для Claude Code. У скілі шляхи вказано як `/mnt/project-files/...` — це файли проєкту Claude; у себе підставте теку, куди клонували репозиторій.
2. **Інструмент.**
   ```
   cd recruiter-mvp
   pip install -r requirements.txt
   python tests/selftest.py          # має завершитись «Усі перевірки пройдено»
   python rekruter.py --help
   ```
   Розділ 7 самоперевірки потребує `node` і `playwright`; без них він пропускається.
3. **Нова вакансія.** Створіть окрему локальну теку на вакансію за шаблоном `recruiting-skills/recruit-ua/templates/` і тримайте її **поза репозиторієм**.

## Правила для персональних даних

- Не комітьте резюме, звіти з реальними кандидатами, `*.db`, фото, дампи з порталів, LinkedIn PDF, куки чи ключі API. `.gitignore` це блокує, але перевіряйте `git status` перед комітом.
- Резюме й бази вакансії зберігаються 6 місяців після закриття вакансії, потім видаляються.
- Вік, фото та інші захищені ознаки на оцінку не передаються (див. `kb-recruiting/kb/principles/p-protected-signals-out.md`).
