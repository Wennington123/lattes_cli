---
name: lattes-cli
description: >
  Atualiza o Currículo Lattes (CNPq) pela sessão real do Firefox: exporta o XML,
  cataloga certificados (PDF/OCR), compara com o currículo, monta um lote mínimo
  de importação, valida no DTD 2004, importa produções/eventos/bancas e preenche
  os formulários que a importação não cobre. Use quando o usuário pedir para
  "atualizar meu Lattes", "importar certificados/eventos/bancas no Lattes",
  "corrigir item no lugar errado", "meu Lattes está desatualizado", "Lattes CV"
  ou "CNPq curriculum". Não use para gerar PDF/BibTeX do currículo nem para
  raspar currículos de terceiros.
license: MIT
compatibility: >
  Requer Firefox com firefox-cli (extensão + native host) e sessão logada no
  Lattes; Node 18+; lxml ou xmllint; pdftotext e tesseract opcionais (OCR).
metadata:
  version: "1.2.2"
  last-verified: "2026-12-12"
allowed-tools: Bash(python3:*) Bash(node:*) Bash(npx:*) Bash(firefox-cli:*) Bash(pdftotext:*) Bash(pdftoppm:*) Bash(tesseract:*)
---

# Currículo Lattes via CLI

Opera a Plataforma Lattes pela **sessão real do Firefox** (`firefox-cli`) e edita
o XML localmente (`lattes-toolkit`). Os comandos abaixo são relativos à raiz
desta skill; se o seu cwd for a raiz do repositório, prefixe
`skills/lattes-cli/`.

O que a importação faz e não faz muda o desenho do fluxo: **o Importar só
adiciona produções**. Item existente fica vermelho e bloqueia a solicitação;
editar ou remover item publicado é sempre pelo formulário. Por isso o lote que
sobe é **mínimo** — só os itens novos — e não o export inteiro.

## Contrato (não negociável)

1. **Nada sobe sem aprovação humana** do plano (`import-plan.md`) e do diff.
2. **Só itens novos** entram no XML de importação. Alterados e removidos vão
   para a lista de formulários, nunca para o lote.
3. **Backup antes de escrever** (`.lattes-backup/`; o toolkit já faz o dele).
4. **XML é dado pessoal**: não commitar, não mandar para serviço externo, não
   colar CPF/endereço em log. O arquivo mínimo exclui documentos por construção.
5. **Uma solicitação pendente por vez**; confirmar ou descartar antes de reenviar.
6. **"Sucesso" na tela não é prova**: conferir a LISTA da seção com `verify.py`.

## Fluxo

### 0. Preflight

```bash
python3 scripts/preflight.py
```

Pronto quando: `lxml`/`xmllint`, `firefox-cli`, Node e sessão do Firefox ok.
Se `firefox-cli doctor` falhar, pare e conserte antes de abrir o Lattes.

### 1. Exportar o XML

Na aba logada, abra **Menu secundário › Exportar** e rode os scripts emitidos:

```bash
python3 scripts/emit_js.py export --out js/
# execute js/00-neutralize.js e js/05-export.js na aba (firefox-cli eval)
python3 scripts/export.py --wait 90 --out curriculo.xml
```

Pronto quando: `curriculo.xml` existe, parseia e tem `DADOS-GERAIS` com o seu
nome. Não tente curl com cookies: a sessão é SSO Keycloak e cai no login.

### 2. Catalogar certificados

```bash
python3 scripts/catalog.py ~/Documentos/certificados --out catalog.json
```

PDF com texto usa `pdftotext`; sem texto cai para `pdftoppm` + `tesseract`.
Pronto quando: todo arquivo tem `text_chars > 0` ou `needs_review: true` com
motivo claro. OCR é indício, não verdade — confira título/ano/instituição.

### 3. Deduplicar antes de editar

```bash
python3 scripts/dedupe.py --export curriculo.xml --candidates catalog.json
```

Bloqueado = já existe (seria vermelho no passo 3). Revisar = variação de título.
Pronto quando: nenhum candidato do lote está `blocked`; os `review` foram
decididos um a um.

### 4. Editar o XML

Campo isolado: `npx lattes-toolkit set/patch` (com allowlist). Estrutura:

```bash
python3 scripts/edit_xml.py assign-new --original curriculo.xml --edited editado.xml
python3 scripts/edit_xml.py check-order --xml editado.xml
python3 scripts/dtd_validate.py editado.xml --dtd LMPLCurriculo.DTD
```

Ordene contêineres, numere só os itens novos e valide no **DTD 2004** (o
importador não usa o XSD 2022). Baixe o `LMPLCurriculo.DTD` pelo link do próprio
Importar (abre aba nova), salve na pasta de trabalho e não commite. Detalhes e
mapa de campos: `references/edicao-xml.md`.

Pronto quando: DTD sem violação nova (as 7 benignas do export são baseline) e
`check-order` OK.

### 5. Montar o plano e o lote mínimo

```bash
python3 scripts/plan_import.py \
  --original curriculo.xml --edited editado.xml \
  --dtd LMPLCurriculo.DTD --out-dir .
```

Saída: `import-minimal.xml` (só novos, sequências contíguas, sem CPF/endereço),
`expected.json`, `import-plan.json` e **`import-plan.md`** com o que sobe e o
que não sobe.

Pronto quando: você leu `import-plan.md` e o usuário aprovou os títulos/anos.
`modified`/`removed`/`duplicate` não podem ir para o lote.

> Se o passo 1 recusar o `import-minimal.xml` (erro genérico de DTD) mesmo com o
> DTD OK, use o `editado.xml` completo e selecione só os itens novos no passo 3.

### 6. Importar

```bash
python3 scripts/emit_js.py upload --xml import-minimal.xml --out js/
# no Importar: 00-neutralize -> 10-upload-* (em ordem) -> 10-upload-final -> 20-modules
# na lista do passo 3: 30-scrape.js; use a saída para escolher os índices
python3 scripts/emit_js.py select --indices 0,3,5 --out js/
# rode 31-select.js, confira os títulos marcados e só então 32-submit.js
```

Ordem: `00-neutralize` → `10-upload-*` (em ordem) → `10-upload-final` →
`20-modules` → `30-scrape` → `31-select` → `32-submit`. Se a aba estiver
ambígua, passe `--tab id:N`. **Não recarregue** no meio do upload.

Pronto quando: a lista da seção mostra os itens (passo 7), não quando a tela diz
"sucesso". Limites e armadilhas: `references/importacao.md`.

> A listagem pode vir do cache. Refaça o GET com `cache: "no-store"` (ou F5)
> antes de concluir que um item não entrou. Depois, abra cada item novo: se o
> formulário vier em branco, o registro foi criado sem detalhe — exclua e
> reimporte um a um.

### 7. Verificar

```bash
python3 scripts/emit_js.py verify --out js/
# na lista da seção, rode js/40-scrape-list.js e salve a saída em actual.json
python3 scripts/verify.py --expected expected.json --actual actual.json
```

Pronto quando: `faltando: 0`. Faltante pode ser flakiness (reenvie só ele) ou
colisão de título (formulário). O Exportar entrega a versão **publicada**, não a
atual: não use reexportar como prova.

### 8. Formulários

O que a importação não cobre — formação complementar, monitoria, projeto,
estágio, idioma, vínculo, item vermelho — vai por formulário web. Passo a passo,
lookups e erros: `references/formularios.md`.

**Capítulo de livro que veio sem detalhe** (aparece na lista, mas o formulário
abre vazio / `f_ctr=I`): o importador pode criar só o cabeçalho. Exclua o
registro vazio e cadastre pelo formulário, incluindo os autores via `autorGrid`;
o passo a passo e o script estão em `references/capitulos.md`.

## Decisão rápida

| Pedido | Caminho |
| --- | --- |
| "importar meus certificados" | 2 → 3 → 4 → 5 → 6 → 7 |
| "lançar este evento/banca" | 3 → 5 → 6 → 7 (evento precisa do próprio participante) |
| "corrigir título de um artigo" | formulário (importação não atualiza) |
| "apagar item duplicado" | formulário (importação não remove) |
| "meu Lattes está desatualizado" | fluxo completo |
| "gerar PDF/BibTeX/ORCID" | fora de escopo; ver `references/comunidade.md` |

## Limites duros (o resto está em `references/limitacoes.md`)

- Importar cobre **17 módulos de produção**; não cobre formação, projetos,
  estágio, idiomas nem vínculos.
- DTD 2004, não XSD 2022. `NATUREZA="ENSINO"` em projeto é recusada.
- Vermelho = **bloqueia** a solicitação (match por título, com falso positivo).
- Filtro `f_ano_prod` do passo 2 limita a lista do passo 3: escolha o menor ano.
- Importação é **flaky**; o mesmo item pode entrar na tentativa seguinte.
- Item sem a própria pessoa em `PARTICIPANTE-DE-EVENTOS-CONGRESSOS` é descartado
  em silêncio.
- Sequência em lacuna ou ausente = descarte silencioso; use acima do máximo.
- Instituições comuns (Alura, DIO, Mimo, Canva) não existem no registro do CNPq.
- Nome de curso vem do **catálogo** (`f_cod_curso`/`f_cod_curso2`); editar o
  texto não muda nada. Renomear exige criar curso novo e repontar o item.
- **Áreas de atuação** estão quebradas na plataforma (`gridArea` indefinido,
  `ORA-02291`); só por chamado no suporte.

## Recuperação rápida

| Sintoma | Ação |
| --- | --- |
| `eval` não volta / aba travada | `confirm()` de iframe; `firefox-cli reload` e reconferir a lista |
| "Ambiguous tab" | `firefox-cli tab list` e `--tab id:N`; feche abas de DTD |
| "solicitação pendente" | descarte (`f_ctr=D`) ou confirme antes de reenviar |
| upload não acha o arquivo | iframe errado; confira `src` com `pkg_importa` |
| erro de DTD sem detalhe | `dtd_validate.py` + bissecção do lote |
| ORA-12899 no formulário | campo Oracle curto; reduza o texto e reenvie |
| item na lista abre vazio (`f_ctr=I`) | exclua e cadastre pelo form; `references/capitulos.md` |
| POST responde `404 Not Found` | campo que o procedure não declara (`f_jcr`, `f_inst_dout*`) ou falta `f_cod`; ver `gravacao-web.md` |
| acento virou `Ã§` após salvar | corpo em UTF-8; reenvie em ISO-8859-1 (`gravacao-web.md`) |
| item sumiu da lista após salvar | etapa 1 do wizard gravada sozinha; reabra pelo `f_seq` e conclua a etapa 2 |
| nome de curso não muda | catálogo (`f_cod_curso2`); crie curso novo e repontue |
| `gridArea is undefined` em Áreas | bug da plataforma; chamado no suporte |

Tabela completa: `references/recuperacao.md`.

## Referências (ler sob demanda)

| Arquivo | Quando |
| --- | --- |
| `references/importacao.md` | exportar/importar: passos, formulários, armadilhas |
| `references/edicao-xml.md` | toolkit, DTD, sequências, onde cada item vai |
| `references/formularios.md` | formação, vínculo, evento bloqueado, lookups |
| `references/gravacao-web.md` | POST direto: charset, wizard, catálogo de curso, exclusão, publicação |
| `references/capitulos.md` | capítulo sem detalhe: form, autores (`autorDP`), exclusão |
| `references/limitacoes.md` | evidências e reproduções de cada limite |
| `references/recuperacao.md` | sintoma → causa → comando |
| `references/autoria.md` | checklist de campos por tipo de item novo |
| `references/comunidade.md` | projetos vizinhos e o que compor com eles |
