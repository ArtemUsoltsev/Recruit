---
id: rozado2025
type: source
kind: study
title: 'Gender and positional biases in LLM-based hiring decisions: evidence from comparative CV/résumé evaluations'
summary: '22 моделі, 70 професій, ~30 700 рішень у парах: усі моделі обирали кандидаток-жінок і більшість — кандидата, поданого першим.'
authors:
- Rozado, D.
year: 2025
venue: arXiv 2505.17049; PeerJ Computer Science (2026)
url: https://arxiv.org/pdf/2505.17049v1
access: open
checked: secondary
design: rct
n: ~30 690 рішень
population: 22 LLM, синтетичні резюме
effects: []
moderators: []
limits: порівняння пар, не бали за рубрикою; синтетичні резюме
lane: frontier
maturity: evaluated
theme:
- 5
status: draft
updated: '2026-11-22'
---
## Що показано

У парах однакових резюме з переставленими іменами всі моделі стабільно обирали жіночі імена в 70 професіях; більшість моделей мала сильне упередження на користь кандидата, поданого першим у промпті.

## Як використовувати

Два уроки: (1) напрямок гендерного упередження в LLM не стабільний між дослідженнями — [[q-llm-gender-direction]]; (2) позиційне упередження: не порівнювати кандидатів парами в одному промпті, оцінювати кожного окремо за рубрикою (як у нас).

## Де звірити

arXiv за url. Відкрито 2026-11-22 інструментом відкриття сторінок (переказ + дослівні фрази анотації).
