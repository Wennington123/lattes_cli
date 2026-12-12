<div align="center">

<a href="https://lattes.cnpq.br/"><img src="docs/assets/lattes-logo.png" alt="Plataforma Lattes" width="210"></a>

# lattes-cli

**Atualize o Currículo Lattes pelo terminal — sem preencher formulário por formulário.**

Skill para agentes de código (Claude Code, Codex, OpenCode, Cursor…) que opera a
[Plataforma Lattes](https://lattes.cnpq.br/) na **sua sessão real do Firefox**:
exporta o XML, cruza com os certificados locais, sobe um **lote mínimo** de
importação e confere item por item na lista da seção.

[![CI](https://github.com/Wennington123/lattes_cli/actions/workflows/ci.yml/badge.svg)](https://github.com/Wennington123/lattes_cli/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab.svg)](https://www.python.org/)
[![Node 18+](https://img.shields.io/badge/node-18%2B-339933.svg)](https://nodejs.org/)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-skills%2Flattes--cli-0969da.svg)](skills/lattes-cli/SKILL.md)

<sub><a href="#por-que">Por que</a> · <a href="#demonstração">Demonstração</a> · <a href="#instalação">Instalação</a> · <a href="#uso">Uso</a> · <a href="#como-funciona">Como funciona</a> · <a href="#segurança-e-privacidade">Privacidade</a> · <a href="#licença">Licença</a></sub>

</div>

> [!WARNING]
> O **Importar** do Lattes **só adiciona** produções. Editar ou remover item já
> publicado é sempre pelo formulário. A skill assume isso e sobe um **lote
> mínimo** — só itens novos — em vez do export inteiro.

## Sumário

- [Por que](#por-que)
- [Demonstração](#demonstração)
- [Pré-requisitos](#pré-requisitos)
- [Instalação](#instalação)
- [Uso](#uso)
- [Como funciona](#como-funciona)
- [O que a importação cobre](#o-que-a-importação-cobre)
- [Scripts](#scripts)
- [Segurança e privacidade](#segurança-e-privacidade)
- [Solução de problemas](#solução-de-problemas)
- [Relacionados](#relacionados)
- [Desenvolvimento](#desenvolvimento)
- [Contribuindo](#contribuindo)
- [English](#english)
- [Licença](#licença)

## Por que

| Problema real na plataforma | O que a skill faz |
| --- | --- |
| O `cvlattesweb` usa SSO Keycloak: `curl` com cookie **não autentica** | opera a aba já logada via [firefox-cli](https://github.com/respawn-llc/firefox-cli) |
| O Importar recusa o arquivo inteiro por erro de DTD | manda raiz + `DADOS-GERAIS` mínimo + **só** os itens novos |
| Item vermelho (já cadastrado) **bloqueia** a solicitação toda | `dedupe.py` aplica a mesma normalização de título, com camada difusa |
| "Sucesso" na tela não prova que o item entrou | `verify.py` compara a **lista da seção** com o esperado |
| Cada execução reinterpretava os mesmos passos | export, OCR, delta, sequências e upload são **scripts** |

## Demonstração

<img src="docs/assets/demo.svg" alt="Terminal: preflight, dedupe e verify" width="980">

<sub>Saída real de `preflight.py`, `dedupe.py` e `verify.py`, reproduzida em SVG
(5 candidatos, 3 já cadastrados).</sub>

## Pré-requisitos

| Item | Para quê |
| --- | --- |
| Firefox com `firefox-cli` (extensão + native host) | operar a aba logada |
| sessão logada no Lattes | exportar e importar |
| Node 18+ e `@paladini/lattes-toolkit` | edição tipada do XML |
| Python 3.9+ | scripts da skill |
| `lxml` **ou** `xmllint` | validar a DTD |
| `pdftotext`, `pdftoppm`, `tesseract` | catalogar certificados (opcional) |

```bash
firefox-cli setup && firefox-cli doctor   # extensão + native host
npm i @paladini/lattes-toolkit            # edição tipada do XML
```

## Instalação

```bash
# 1) como Agent Skill (Claude Code, Codex, OpenCode, Cursor…)
npx skills@latest add Wennington123/lattes_cli

# 2) ou clone e copie a pasta da skill
git clone https://github.com/Wennington123/lattes_cli
cp -r lattes_cli/skills/lattes-cli ~/.config/opencode/skills/
```

A skill vive em [`skills/lattes-cli/`](skills/lattes-cli) — o nome do diretório
precisa bater com o `name` do frontmatter. Se o instalador pedir o nome:
`lattes-cli`.

Confira o ambiente antes de abrir o Lattes:

```bash
python3 skills/lattes-cli/scripts/preflight.py
```

## Uso

```bash
cd skills/lattes-cli

# 1. exportar (na UI: Menu secundário > Exportar)
python3 scripts/emit_js.py export --out js/
python3 scripts/export.py --wait 90 --out curriculo.xml

# 2. catalogar certificados (PDF com texto ou OCR)
python3 scripts/catalog.py ~/Documentos/certificados --out catalog.json

# 3. deduplicar antes de editar
python3 scripts/dedupe.py --export curriculo.xml --candidates catalog.json

# 4. editar o XML e validar na DTD 2004
python3 scripts/edit_xml.py assign-new --original curriculo.xml --edited editado.xml
python3 scripts/edit_xml.py check-order --xml editado.xml
python3 scripts/dtd_validate.py editado.xml --dtd LMPLCurriculo.DTD

# 5. plano humano + lote mínimo (import-minimal.xml, expected.json)
python3 scripts/plan_import.py --original curriculo.xml --edited editado.xml \
  --dtd LMPLCurriculo.DTD --out-dir .

# 6. importar (na UI: Menu secundário > Importar)
python3 scripts/emit_js.py upload --xml import-minimal.xml --out js/
# 00-neutralize -> 10-upload-* -> final -> 20-modules
python3 scripts/emit_js.py select --indices 0,3,5 --out js/
# 31-select -> conferir -> 32-submit

# 7. verificar na lista da seção
python3 scripts/emit_js.py verify --out js/
python3 scripts/verify.py --expected expected.json --actual actual.json
```

O fluxo completo — com critérios **"pronto quando"**, recuperação de erro e a
regra de **Enviar ao CNPq** no fim — está em
[`skills/lattes-cli/SKILL.md`](skills/lattes-cli/SKILL.md).

## Como funciona

```mermaid
flowchart LR
  A["1 Exportar XML<br/>sessão Firefox"] --> B["2 Catalogar<br/>PDF / OCR"]
  B --> C["3 Dedupe<br/>título normalizado"]
  C --> D["4 Editar XML<br/>toolkit + DTD"]
  D --> E["5 plan_import<br/>delta"]
  E -->|novos| F["6 Importar<br/>lote mínimo"]
  E -->|alterados / removidos| H["Formulário web"]
  F --> G["7 Verificar<br/>lista da seção"]
  G -->|faltou| F
  G --> I["8 Enviar ao CNPq"]
```

O delta do passo 5 é o que decide o caminho de cada item:

```mermaid
flowchart TD
  D["delta<br/>original × editado"] --> N["novo"]
  D --> M["alterado"]
  D --> R["removido"]
  D --> X["duplicado"]
  N --> L[("lote mínimo<br/>import-minimal.xml")]
  M --> F["formulário"]
  R --> F
  X --> F
```

## O que a importação cobre

| Cobre | Não cobre (vai por formulário) |
| --- | --- |
| artigos, livros e capítulos, anais | formação complementar |
| apresentações, outras produções | monitoria, estágio, projeto |
| softwares, produtos, processos | idiomas, áreas de atuação |
| orientações, bancas, eventos | vínculos profissionais |
| produção artística e cultural | item já existente (vermelho) |

Além disso, **Inovação**, **Educação e Popularização de C&T** e **Citações**
existem na interface mas não na DTD 2004: entram por formulário ou pelo
preenchimento duplo ("Sim" na aba de origem).

> [!NOTE]
> Em teste real (dez/2026), o importador criou capítulos da série "Caminhos para
> a Diversidade" só com o cabeçalho (título/ano), sem livro, páginas ou autores.
> O fallback pelo formulário — inclusive autores via `autorDP` — está em
> [`references/capitulos.md`](skills/lattes-cli/references/capitulos.md).

## Scripts

| Script | Função |
| --- | --- |
| `preflight.py` | confere Firefox/firefox-cli, Node, DTD, OCR e pasta de download |
| `export.py` | espera o ZIP do Exportar e extrai o XML |
| `catalog.py` | PDF/imagem → texto (OCR) → `catalog.json` |
| `dedupe.py` | compara títulos com o export (exato + difuso) |
| `edit_xml.py` | numera novos, insere fragmento, confere ordem e encoding |
| `dtd_validate.py` | valida a DTD 2004 e separa as 7 violações benignas |
| `plan_import.py` | delta, plano humano, `import-minimal.xml`, `expected.json` |
| `emit_js.py` | gera os scripts de navegador (export/upload/select/verify) |
| `verify.py` | compara a lista da seção com o esperado |
| `validate_skill.py` | valida frontmatter e links da própria skill (CI) |

Todos imprimem tabela legível por padrão e aceitam `--json` quando faz sentido.

## Segurança e privacidade

> [!IMPORTANT]
> O XML do Lattes é **dado pessoal**. Nada aqui sai da sua máquina.

- O arquivo mínimo **exclui** CPF, RG, nascimento, endereço, filiação e
  documentos por construção.
- A skill **não** lê nem armazena senha: a sessão continua no Firefox.
- OCR e parsing são locais; nenhum dado vai para serviço externo.
- `*.xml` do currículo, `CV_*.zip` e `.lattes-backup/` já estão no `.gitignore`.
- Não automatize cadastro de instituição, curso ou área sem decisão do usuário.

Detalhes em [`SECURITY.md`](SECURITY.md).

## Solução de problemas

| Sintoma | Onde olhar |
| --- | --- |
| erro opaco de DTD / arquivo recusado | [`dtd_validate.py`](skills/lattes-cli/scripts/dtd_validate.py) + bissecção do lote |
| item na lista abre vazio (`f_ctr=I`) | [`capitulos.md`](skills/lattes-cli/references/capitulos.md) |
| aba travada / "Ambiguous tab" | [`recuperacao.md`](skills/lattes-cli/references/recuperacao.md) |
| comportamento novo da plataforma | [`limitacoes.md`](skills/lattes-cli/references/limitacoes.md) |
| gerar PDF, BibTeX ou ORCID | [`comunidade.md`](skills/lattes-cli/references/comunidade.md) |

## Relacionados

| Projeto | Para quê |
| --- | --- |
| [`paladini/lattes-toolkit`](https://github.com/paladini/lattes-toolkit) | edição tipada, backup e allowlist do XML |
| [`rlueder/lattes-editor`](https://github.com/rlueder/lattes-editor) | editor local e referência do arquivo mínimo |
| [`rafatieppo/lucylattes`](https://github.com/rafatieppo/lucylattes) | extração e análise de currículos |
| [`mpds/lattes2pdf`](https://github.com/mpds/lattes2pdf) · [`philkleer/curriculo-acad`](https://github.com/philkleer/curriculo-acad) | versão de leitura depois da atualização |

## Desenvolvimento

```bash
python3 -m unittest discover -s tests -v
python3 skills/lattes-cli/scripts/validate_skill.py skills/lattes-cli
npx -y skills-ref validate skills/lattes-cli
python3 skills/lattes-cli/scripts/preflight.py --offline
```

Os testes usam fixtures higienizados em `tests/fixtures/` (sem dados pessoais). O
CI roda unittest e as validações da skill em Python 3.9, 3.11 e 3.12.

## Contribuindo

- Mudou o comportamento da plataforma? Atualize
  [`limitacoes.md`](skills/lattes-cli/references/limitacoes.md) com data,
  reprodução e recuperação, e `metadata.last-verified` no `SKILL.md`.
- Rode os testes, o `validate_skill.py` e o `skills-ref validate` antes do PR.
- Nunca inclua XML real, prints com dados pessoais, `CV_*.zip` ou
  `.lattes-backup/`.

## English

`lattes-cli` is an Agent Skill that updates the Brazilian CNPq **Lattes CV**
from the user's real Firefox session. It exports the XML, OCRs local
certificates, deduplicates titles, builds a minimal import batch, validates
against the legacy DTD, drives the import UI, and verifies the result in the
section list. It does not log in, bypass CAPTCHA, or scrape third-party CVs.

## Licença

MIT — veja [`LICENSE`](LICENSE).

<div align="center">
<br>
<img src="docs/assets/cnpq-logo.png" alt="CNPq" width="150">
<br><br>
<sub>Projeto independente, sem vínculo com o CNPq. “Plataforma Lattes” e a marca
CNPq pertencem ao Conselho Nacional de Desenvolvimento Científico e Tecnológico.</sub>
</div>
