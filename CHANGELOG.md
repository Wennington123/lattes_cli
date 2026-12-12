# Changelog

## 1.2.0 — 2026-12-12

### Adicionado

- `scripts/` com preflight, export, catálogo/OCR, dedupe, delta/mínimo, edição
  estrutural, validação DTD, geração de JS, verificação e validação da skill.
- **Arquivo mínimo de importação**: `plan_import.py` extrai só os itens novos,
  reaproveita a ordem do export, numera acima do máximo e exclui CPF/endereço.
- **Dedupe local** com normalização de título e camada difusa, reproduzindo o
  marcador vermelho do passo 3.
- **Gate humano**: `import-plan.md` com o que sobe, o que não sobe e checklist.
- **Verificação** da lista da seção (`verify.py` + `40-scrape-list.js`).
- `tests/` com fixtures higienizados, CI em Python 3.9/3.11/3.12 e validação da skill.
- `evals/cases.json`, `SECURITY.md`, `CHANGELOG.md` e empacotamento de plugin
  (`.claude-plugin/`).
- Referências novas: `recuperacao.md`, `autoria.md`, `comunidade.md`.

### Mudado

- A skill foi movida para `skills/lattes-cli/` e o `name` passou de `lattes_cli`
  para **`lattes-cli`**, conforme a especificação Agent Skills (minúsculas,
  hífens, nome = diretório).
- `SKILL.md` reescrito: contrato de segurança, fluxo com "pronto quando",
  tabela de decisão, mapa de referências e recuperação rápida.
- Referências reorganizadas e sem duplicação (as 7 violações benignas agora
  vivem em `assets/dtd-baseline.json`).
- Importação passou a ser **só de itens novos**; alterados/removidos vão para a
  lista de formulários.
- README de projeto: instalação, arquitetura, scripts, privacidade e
  desenvolvimento.

### Corrigido

- Encoding: gravação em ISO-8859-1 com `xmlcharrefreplace` e declaração
  preservada.
- Sequências: numeração contígua acima do máximo, sem lacunas.
- Detecção de alteração por hash canônico (ignora `SEQUENCIA-PRODUCAO` e ordem
  de atributos).

### Notas

- O fluxo de navegador foi reorganizado em scripts gerados; os detalhes de tela
  continuam sendo os verificados em nov/2026 (`metadata.last-verified`).
- Nada aqui dispensa revisão humana: a importação é irreversível pela UI e a
  plataforma responde "sucesso" mesmo quando descarta um item.
