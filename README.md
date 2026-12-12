# lattes-cli

[![CI](https://github.com/Wennington123/lattes_cli/actions/workflows/ci.yml/badge.svg)](https://github.com/Wennington123/lattes_cli/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Node 18+](https://img.shields.io/badge/node-18%2B-339933.svg)](https://nodejs.org/)

Skill de automação do [Currículo Lattes](https://lattes.cnpq.br/) para agentes de
código. Atualiza o currículo usando a **sessão real do Firefox**
([firefox-cli](https://github.com/respawn-llc/firefox-cli)) e edita o XML
localmente com [lattes-toolkit](https://github.com/paladini/lattes-toolkit).

> O Importar do Lattes **só adiciona** produções. Editar ou remover item
> publicado é sempre pelo formulário. Esta skill assume isso e sobe um **lote
> mínimo** — só itens novos — em vez do export inteiro.

## Por que

- **Sessão de verdade**: o cvlattesweb usa SSO Keycloak; curl com cookie não
  autentica. A skill opera na aba logada.
- **Menos erro de DTD**: o arquivo de importação leva raiz + `DADOS-GERAIS`
  mínimo + itens novos. CPF, RG, endereço e documentos nunca saem.
- **Dedupe antes do vermelho**: o passo 3 bloqueia por título, inclusive falso
  positivo entre tipos. `dedupe.py` aplica a mesma normalização localmente.
- **Prova de que entrou**: "sucesso" na tela não basta; `verify.py` compara a
  lista da seção com o esperado.
- **Determinístico**: export, OCR, delta, sequências e upload são scripts, não
  instruções que o agente reinterpreta a cada execução.

## Instalação

```bash
# agent skills (Claude Code, Codex, OpenCode, Cursor…)
npx skills@latest add Wennington123/lattes_cli

# ou clone e copie a pasta da skill
git clone https://github.com/Wennington123/lattes_cli
cp -r lattes_cli/skills/lattes-cli ~/.config/opencode/skills/
```

A skill vive em `skills/lattes-cli/` (o nome precisa bater com o diretório).
Se o seu instalador pedir o nome: `lattes-cli`.

### Pré-requisitos

| Item | Para quê |
| --- | --- |
| Firefox com `firefox-cli` (extensão + native host) | operar a aba logada |
| sessão logada no Lattes | exportar/importar |
| Node 18+ e `npm i @paladini/lattes-toolkit` | edição tipada do XML |
| Python 3.9+ | scripts da skill |
| `lxml` **ou** `xmllint` | validar DTD |
| `pdftotext`, `pdftoppm`, `tesseract` | catalogar certificados (opcional) |

```bash
firefox-cli setup && firefox-cli doctor
npm i @paladini/lattes-toolkit
python3 skills/lattes-cli/scripts/preflight.py
```

## Uso

```bash
cd skills/lattes-cli

# 1. exportar (na UI: Menu secundário > Exportar)
python3 scripts/emit_js.py export --out js/
python3 scripts/export.py --wait 90 --out curriculo.xml

# 2. catalogar certificados
python3 scripts/catalog.py ~/Documentos/certificados --out catalog.json

# 3. deduplicar
python3 scripts/dedupe.py --export curriculo.xml --candidates catalog.json

# 4. editar (toolkit + scripts)
python3 scripts/edit_xml.py assign-new --original curriculo.xml --edited editado.xml
python3 scripts/edit_xml.py check-order --xml editado.xml
python3 scripts/dtd_validate.py editado.xml --dtd LMPLCurriculo.DTD

# 5. plano + lote mínimo
python3 scripts/plan_import.py --original curriculo.xml --edited editado.xml \
  --dtd LMPLCurriculo.DTD --out-dir .

# 6. importar (UI: Menu secundário > Importar)
python3 scripts/emit_js.py upload --xml import-minimal.xml --out js/
# 00-neutralize -> 10-upload-* -> final -> 20-modules
python3 scripts/emit_js.py select --indices 0,3,5 --out js/
# 31-select -> conferir -> 32-submit

# 7. verificar
python3 scripts/emit_js.py verify --out js/
python3 scripts/verify.py --expected expected.json --actual actual.json
```

O fluxo completo, com critérios "pronto quando" e recuperação, está em
[`skills/lattes-cli/SKILL.md`](skills/lattes-cli/SKILL.md).

## Como funciona

```mermaid
flowchart LR
  A[Exportar XML<br/>sessão Firefox] --> B[Catalogar<br/>PDF/OCR]
  B --> C[Dedupe<br/>título normalizado]
  C --> D[Editar XML<br/>toolkit + DTD]
  D --> E[plan_import<br/>delta]
  E -->|novos| F[Importar<br/>lote mínimo]
  E -->|alterados/removidos| H[Formulário web]
  F --> G[Verificar<br/>lista da seção]
  G -->|faltou| F
```

## O que a importação cobre

| Cobre | Não cobre (formulário) |
| --- | --- |
| artigos, livros/capítulos, anais | formação complementar |
| apresentações, outras produções | monitoria, estágio, projeto |
| softwares, produtos, processos | idiomas, áreas de atuação |
| orientações, bancas, eventos | vínculos profissionais |
| produção artística/cultural | item já existente (vermelho) |

> Em teste real (dez/2026), o importador criou capítulos da série “Caminhos para
> a Diversidade” só com o cabeçalho (título/ano), sem livro/páginas/autores. A
> skill documenta o fallback pelo formulário — inclusive autores via `autorDP` —
> em [`capitulos.md`](skills/lattes-cli/references/capitulos.md).

## Scripts

| Script | Função |
| --- | --- |
| `preflight.py` | confere Firefox/firefox-cli, Node, DTD, OCR, download |
| `export.py` | espera o ZIP do Exportar e extrai o XML |
| `catalog.py` | PDF/imagem → texto (OCR) → `catalog.json` |
| `dedupe.py` | compara títulos com o export (exato + difuso) |
| `edit_xml.py` | numera novos, insere fragmento, confere ordem, encoding |
| `dtd_validate.py` | valida DTD 2004 e separa as 7 violações benignas |
| `plan_import.py` | delta, plano humano, `import-minimal.xml`, `expected.json` |
| `emit_js.py` | gera os scripts de navegador (export/upload/select/verify) |
| `verify.py` | compara a lista da seção com o esperado |
| `validate_skill.py` | valida frontmatter/links da própria skill (CI) |

Todos imprimem tabela legível por padrão e aceitam `--json` quando faz sentido.

## Segurança e privacidade

- O XML do Lattes é **dado pessoal**: não commite (`*.xml` do currículo,
  `CV_*.zip`, `.lattes-backup/` já estão no `.gitignore`).
- A skill **não** lê nem armazena senha; a sessão continua no Firefox.
- Nada é enviado a serviço externo. OCR e parsing são locais.
- O arquivo mínimo **exclui** CPF, RG, nascimento, endereço, filiação e
  documentos por construção.
- Não automatize cadastro de instituição/curso/área sem decisão do usuário.

Detalhes em [`SECURITY.md`](SECURITY.md).

## Solução de problemas

- Sintoma → causa → comando:
  [`references/recuperacao.md`](skills/lattes-cli/references/recuperacao.md)
- Limites e reproduções:
  [`references/limitacoes.md`](skills/lattes-cli/references/limitacoes.md)
- Ferramentas vizinhas (PDF, BibTeX, ORCID):
  [`references/comunidade.md`](skills/lattes-cli/references/comunidade.md)
- Capítulo importado sem detalhe / autores:
  [`references/capitulos.md`](skills/lattes-cli/references/capitulos.md)

## Relacionados

- [`paladini/lattes-toolkit`](https://github.com/paladini/lattes-toolkit) —
  edição tipada, backup, allowlist (publica skill própria de campos).
- [`rlueder/lattes-editor`](https://github.com/rlueder/lattes-editor) — editor
  local e referência do arquivo mínimo.
- [`rafatieppo/lucylattes`](https://github.com/rafatieppo/lucylattes) — extração
  e análise de currículos.
- [`mpds/lattes2pdf`](https://github.com/mpds/lattes2pdf),
  [`philkleer/curriculo-acad`](https://github.com/philkleer/curriculo-acad) —
  versão de leitura depois da atualização.

## Desenvolvimento

```bash
python3 -m unittest discover -s tests -v
python3 skills/lattes-cli/scripts/validate_skill.py skills/lattes-cli
npx -y skills-ref validate skills/lattes-cli
python3 skills/lattes-cli/scripts/preflight.py --offline
```

Testes usam fixtures higienizados em `tests/fixtures/` (sem dados pessoais). O
CI roda unittest + validação da skill em Python 3.9/3.11/3.12.

## Contribuindo

- Mudou o comportamento da plataforma? Atualize `references/limitacoes.md` com
  data, reprodução e recuperação, e `metadata.last-verified` no `SKILL.md`.
- Rode os testes, o `validate_skill.py` e o `skills-ref validate` antes de abrir
  PR.
- Nunca inclua XML real, prints com dados pessoais, `CV_*.zip` ou
  `.lattes-backup/` no repositório.

## English

`lattes-cli` is an Agent Skill that updates the Brazilian CNPq **Lattes CV**
from the user's real Firefox session. It exports the XML, OCRs local
certificates, deduplicates titles, builds a minimal import batch, validates
against the legacy DTD, drives the import UI, and verifies the result in the
section list. It does not log in, bypass CAPTCHA, or scrape third-party CVs.

## Licença

MIT. Projeto independente, sem vínculo com o CNPq.
