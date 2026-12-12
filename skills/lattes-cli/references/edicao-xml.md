# Editar o XML com lattes-toolkit (sem poluir o currículo)

## Setup

```bash
npm i @paladini/lattes-toolkit        # v2.x
sudo pacman -S libxml2                # xmllint (opcional; lxml também serve)
```

O export do CNPq sai em **ISO-8859-1**. Parse/serialize do toolkit preserva; se
editar com Python/regex, grave em iso-8859-1 com `errors="xmlcharrefreplace"`
(`scripts/edit_xml.py fix-encoding` faz isso).

## Ciclo

```bash
npx lattes-toolkit parse <id>.xml --json          # resumo
npx lattes-toolkit diff original.xml novo.xml      # campos tipados alterados
npx lattes-toolkit validate novo.xml               # XSD via xmllint
python3 scripts/dtd_validate.py novo.xml --dtd LMPLCurriculo.DTD
python3 scripts/edit_xml.py check-order --xml novo.xml
```

Validação em **duas camadas**: o importador usa o **DTD 2004**
(`LMPLCurriculo.DTD`, baixado pelo link do próprio Importar), não o XSD 2022. O
`validate` do toolkit confere o XSD; o DTD é o que decide se o arquivo sobe.

O export do CNPq carrega **7 violações benignas** no DTD 2004 (atributos novos
que o DTD não declara):

| Atributo | Elemento |
| --- | --- |
| `ORCID-ID` | `DADOS-GERAIS` |
| `PCD` | `DADOS-GERAIS` |
| `ELETRONICO` | `ENDERECO` |
| `OUTRA-FORMA-DE-CONTATO` | `ENDERECO` |
| `REDE-SOCIAL` | `ENDERECO` |
| `STATUS-OASISBR` | `MESTRADO` |
| `ID-OASIS` | `MESTRADO` |

**Toda violação além dessas = o importador recusa o arquivo inteiro.** O script
compara com `assets/dtd-baseline.json`. Erros clássicos:

- `NATUREZA="ENSINO"` em `PROJETO-DE-PESQUISA` → o DTD só aceita
  `DESENVOLVIMENTO`/`EXTENSAO`/`PESQUISA`/`OUTRA`.
- `&` não escapado em texto/atributo.
- Contêiner fora de ordem (abaixo).

## Ordem dos contêineres

O DTD exige ordem fixa; o importador não reordena. `check-order` cobre as listas
conhecidas (`scripts/lib/lattes.py` → `CONTAINER_ORDER`):

- **PARTICIPACAO-EM-EVENTOS-CONGRESSOS**: CONGRESSO, FEIRA, SEMINARIO, SIMPOSIO,
  OFICINA, ENCONTRO, EXPOSICAO, OLIMPIADA, OUTRAS-PARTICIPACOES…
- **ATUACAO-PROFISSIONAL**: VINCULOS, DIRECAO, PESQUISA, ENSINO, ESTAGIO,
  SERVICO-TECNICO, EXTENSAO, TREINAMENTO, OUTRAS-ATIVIDADES, CONSELHO,
  PARTICIPACAO-EM-PROJETO.
- **DADOS-COMPLEMENTARES**: FORMACAO-COMPLEMENTAR, BANCA-TRABALHOS-CONCLUSAO,
  BANCA-JULGADORA, PARTICIPACAO-EM-EVENTOS, ORIENTACOES-CONCLUIDAS,
  ORIENTACOES-EM-ANDAMENTO, INFORMACOES-ADICIONAIS, OUTRAS-INFORMACOES.
- **FORMACAO-COMPLEMENTAR**: cada grupo (`DE-EXTENSAO-UNIVERSITARIA*`, `MBA*`,
  `CURSO-DE-CURTA-DURACAO*`, `OUTROS*`) entra após o último do **mesmo** grupo.

`edit_xml.py check-order` não conhece toda a árvore; para contêiner
desconhecido, compare com o export original e preserve a posição relativa.

## Sequências

- `SEQUENCIA-PRODUCAO` é **global** (todas as produções). No XML completo, item
  novo recebe número **maior que o máximo do arquivo**, nunca lacuna, nunca sem
  atributo. O servidor descarta em silêncio item sem sequência ou em lacuna.
- **No arquivo mínimo** não existe o histórico 1..N: a sequência recomeça em
  **1..N**. Copiar o número do export (ex.: 152) cria lacuna e o servidor recusa.
- `SEXO` é obrigatório em `DADOS-GERAIS` no DTD 2004; o arquivo mínimo copia
  `NOME-COMPLETO`, `NOME-EM-CITACOES-BIBLIOGRAFICAS`, `NACIONALIDADE`,
  `PERMISSAO-DE-DIVULGACAO` e `SEXO`.
- `SEQUENCIA-FORMACAO`, `SEQUENCIA-FUNCAO-ATIVIDADE`, `SEQUENCIA-PROJETO`: idem,
  por seção.
- `scripts/edit_xml.py assign-new` numera só os itens novos, contíguos, acima do
  máximo dos dois arquivos. `plan_import.py` renumera de novo no arquivo mínimo.

## Onde cada coisa vai (locais que surpreendem)

- **Capítulo de livro**: o toolkit (`bibliographicProduction.booksAndChapters`)
  não expõe `CAPITULO-DE-LIVRO-PUBLICADO` — capítulos existem no XML, mas em
  outra chave/unmapped. Confira o XML cru antes de concluir que "não está
  catalogado".
- **Monitoria**: o XSD 2022 não tem MONITORIA. Práticas que funcionam:
  (a) vínculo "Monitor" em Atuação Profissional › VINCULOS do período, ou
  (b) `OUTRA-ATIVIDADE-TECNICO-CIENTIFICA` com `ATIVIDADE-REALIZADA` descritivo.
- **PIBID/PIBIC**: `PARTICIPACAO-EM-PROJETO` › `PROJETO-DE-PESQUISA` com
  `NATUREZA="EXTENSAO"` (PIBID) / `"PESQUISA"` (PIBIC); `ENSINO` quebra o import.
- **Estágio**: `ATIVIDADES-DE-ESTAGIO` › `ESTAGIO` com `ESTAGIO-REALIZADO`.
- **Eventos de atividades** (palestra/minicurso dentro de uma semana
  universitária): **não** são cursos. Vão como participação em evento
  (CONGRESSO/SEMINARIO/ENCONTRO/OFICINA) com `TITULO` da atividade e
  `TIPO-PARTICIPACAO="Outras formas"`/`"Apresentação oral"`.
- **Projeto de pesquisa**: `PARTICIPACAO-EM-PROJETO` › `PROJETO-DE-PESQUISA`.
  `NATUREZA="ENSINO"` não existe no DTD.

## Compor com a skill do toolkit

O `lattes-toolkit` já publica uma skill de edição em
`.cursor/skills/lattes-curriculum-edit/` (`SKILL.md`, `fields.md`, `examples.md`,
`playbooks.md`). Use-a como fonte do **mapa de paths e allowlist** em vez de
duplicar aqui:

1. `readCurriculum`
2. `applyCurriculumPatches` com `allowlist` explícita
3. `writeCurriculum` (backup automático)
4. re-parse + `diff`
5. importação manual

Esta skill cobre o que aquela não cobre: navegador, export/import, formulários e
verificação. Não replique campos.

## Backup e conferência

- `npx lattes-toolkit set/patch` cria snapshot em `.lattes-backup/`.
- Scripts daqui copiam para `.lattes-backup/` antes de qualquer escrita.
- Pós-edição: re-parse, DTD, `check-order` e `diff` contra o export. As 7
  benignas são baseline; qualquer erro novo → corrigir antes de importar.
- O importador só aceita o que valida; mas "valida" ≠ "importa": confira a lista
  da seção (`references/importacao.md`).

## Pronto quando

- `dtd_validate.py` sem erro fatal;
- `check-order` OK;
- `diff` mostra só as mudanças pretendidas;
- `plan_import.py` classificou os novos e avisou de alterados/removidos.
