---
id: sunkavalli2026-judges
type: source
kind: study
title: 'LLM judges as raters: a pre-registered audit of severity, halo, reliability, and version instability in LLM essay scoring on public corpora'
summary: '12 моделей-суддів, 2 377 есе: суворість суддів різниться на 219 з 1000 балів, кореляція з людьми .47–.56; повтори дають самоузгодженість, але не точність.'
authors:
- Sunkavalli, V. K.
year: 2026
venue: arXiv 2608.29517
url: https://arxiv.org/pdf/2608.29517
access: open
checked: secondary
design: rct
n: 2 377 есе; ~110 571 викликів API
population: ENEM (португальська), ASAP (англійська)
effects: []
moderators: []
limits: препринт; есе, не резюме; незалежний дослідник
lane: frontier
maturity: evaluated
theme:
- 5
status: draft
updated: '2026-11-22'
---
## Що показано

Попередньо зареєстрований аудит: суворість суддів різниться на 219 балів шкали 0–1000; кореляції суддя–людина у вузькому діапазоні .47–.56; повторні оцінки дають самоузгодженість (φ ≥ .80), але не точність рівня людини; зміна версії моделі змінює бали.

## Як використовувати

Зміна моделі = зміна шкали: після оновлення моделі чи промпту потрібне перекалібрування (у скілі вже є калібрування на 6–8 кандидатах — ця нота його підтримує).

## Де звірити

arXiv за url. Відкрито 2026-11-22 інструментом відкриття сторінок (переказ + дослівні фрази анотації).
