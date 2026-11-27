---
id: rr-hub
type: concept
title: Аналіз резюме в рекрутингу — карта теоретичної бази
summary: >-
  Вхід у базу: 8 понять, 2 відкриті питання, 5 принципів-гіпотез і пропозиції до скіла recruit-ua; що доведено, що ні, звідки брати.
aliases: [карта бази, хаб, resume screening theory, теоретична база рекрутингу]
kind: framework
theme: [1, 2, 3, 4, 5, 6, 7, 8]
related: ["[[resume-information-validity]]", "[[structured-scoring-and-aggregation]]", "[[screening-discrimination-evidence]]", "[[anonymised-screening]]", "[[resume-presentation-signals]]", "[[llm-as-resume-rater]]", "[[ai-written-applications]]", "[[hiring-law-ua-eu]]", "[[proposals-recruit-ua-2026-11]]"]
as_of: 2026-11-22
review_by: 2027-05-22
status: draft
updated: 2026-11-22
---
## Суть

База зібрана 2026-11-22 для інструмента рейтингу резюме і скіла `recruit-ua`: не-ІТ вакансії холдингу в Україні. Правила — як у базі DevTraining (див. `kb/CONVENTIONS.md`). Цей хаб — порядок читання.

## Докази

Ключові висновки (деталі й мітки — у нотах):

- [Аналіз] Архітектура інструмента (бали за блоками з цитатою, формула, групи за правилами, людина вирішує) підтримана найсильнішими даними бази — метааналізом механічного поєднання і переглядом валідності методів відбору; слабке місце — послідовність балу за блок, а не формула [[kuncel2013]] [[sackett2022]] [[structured-scoring-and-aggregation]]. ^k-7ed3
- [Аналіз] Роки досвіду — слабкий предиктор; зміст, масштаб і давність задач — сильніші [[vaniddekinge2019]] [[quinones1995]] [[resume-information-validity]]. ^k-ce60
- [Аналіз] Вік, фото, перерви, ім'я сильно змінюють рішення людей і моделей, але не доведено, що передбачають роботу; українське право забороняє дискримінацію і під час добору, пряму й непряму [[screening-discrimination-evidence]] [[llm-as-resume-rater]] [[hiring-law-ua-eu]] [[zakon-zainiatist-5067]]. ^k-36eb
- [Аналіз] Стиль і форма резюме у 2026 році майже не несуть сигналу (ШІ-редагування, детектори упереджені); надійні — перевірювані факти [[resume-presentation-signals]] [[ai-written-applications]] [[galdin-silbert2025]] [[liang2023]]. ^k-6622

## Моделі й різновиди

Порядок читання:

1. [[structured-scoring-and-aggregation]] — чому формула над балами, шум рекрутерів, якорі.
2. [[resume-information-validity]] — що в резюме передбачає роботу.
3. [[llm-as-resume-rater]] — ризики ШІ-оцінювача.
4. [[screening-discrimination-evidence]] і [[anonymised-screening]] — упередження і що з ними робити.
5. [[resume-presentation-signals]] і [[ai-written-applications]] — шар «як подано».
6. [[hiring-law-ua-eu]] — право (Ц3).
7. [[proposals-recruit-ua-2026-11]] — що змінити в скілі.

Відкриті питання: [[q-anonymous-cv-effect]], [[q-llm-gender-direction]].

## Наші принципи

[[p-mechanical-combination]], [[p-anchored-scales]], [[p-score-tasks-not-years]], [[p-protected-signals-out]], [[p-presentation-layer-no-score]] — усі `hypothesis`.

## Інструменти

[[proposals-recruit-ua-2026-11]]

## Відкрите

Покриття першого раунду (2026-11-22): 46 джерел; класи — Б (дослідження) переважають, є А (норми UA і ЄС), В (вендори), Д (скіл, блог), Е (кейс Academy, журналістський аудит). Перекіс: майже всі емпіричні дані — США і Західна Європа; українських досліджень скринінгу не знайшли. Квота ≤ 40 % з одного класу для теми порушена (клас Б) — потрібен другий раунд з українськими даними (опитування порталів, KSE, Gradus) і практикою HR-спільноти.

Не знайдено або не відкрито: наукові дані про узгодженість рекрутерів на не-ІТ резюме; валідність «досягнень проти обов'язків»; Tesluk & Jacobs 1998; Roch et al. 2012; Noise (книга, закрита); Behaghel 2015 повний текст; Закон 5207-17 (403); Info Sapiens 2019.
