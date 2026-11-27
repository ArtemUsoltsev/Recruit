---
id: lau2026-judge
type: source
kind: study
title: 'Same input, different scores: a multi-model study on the inconsistency of LLM judge'
summary: '5 моделей, 10 повторів: однакові входи отримують різні бали навіть при temperature = 0; зниження температури допомагає не всім моделям.'
authors:
- Lau, F.
year: 2026
venue: arXiv 2603.04417
url: https://arxiv.org/pdf/2603.04417
access: open
checked: secondary
design: rct
population: GPT-4o, GPT-4o-mini, Gemini 2.5 Flash, Claude Haiku 4.5, Claude Sonnet 4.5; корпоративні RAG-відповіді
effects: []
moderators: []
limits: препринт одного автора; не резюме
lane: frontier
maturity: evaluated
theme:
- 5
status: draft
updated: '2026-11-22'
---
## Що показано

Моделі-судді оцінювали ті самі пари «питання–відповідь» 10 разів: суттєва неузгодженість у всіх моделей навіть при temperature = 0; зниження температури покращує стабільність лише деяких моделей.

## Як використовувати

Бал ШІ за вимогу — випадкова величина. Аргумент для повторної оцінки спірних випадків і для перевірок «низький бал при багатьох ключових словах» (P2).

## Де звірити

arXiv за url. Відкрито 2026-11-22 інструментом відкриття сторінок (переказ + дослівні фрази анотації).
