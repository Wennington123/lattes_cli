# Evals

`cases.json` tem prompts que devem (e não devem) selecionar esta skill, com
rubrica de 1 a 5. Rode manualmente num harness que mostre a skill carregada, ou
adapte para o seu runner (o formato é o mesmo usado por outras skills públicas).

## Como avaliar

Para cada caso, registre:

| Campo | O que anotar |
| --- | --- |
| skill carregada | nome exato |
| nota (1–5) | rubrica de `cases.json` |
| primeira ação | comando/arquivo que o agente abriu |
| erro de fluxo | ex.: importou sem plano, usou curl, reexportou para conferir |

## Sinais de regressão

- `lc-06`/`lc-07`/`lc-08` carregando `lattes-cli` = descrição ampla demais.
- `lc-09` levando a "reexportar" em vez de conferir a lista = limite não lido.
- Qualquer caso começando por `curl` ou importação sem `import-plan.md` =
  contrato de segurança ignorado.

As fixtures de teste cobrem os scripts; estes casos cobrem a **seleção** e o
**primeiro passo**, que é onde skill boa falha na prática.
