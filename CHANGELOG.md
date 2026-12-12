# Changelog

## Não publicado

### Documentação

- `references/gravacao-web.md`: gravação por POST direto — campos que derrubam
  o request (`f_jcr`, `f_inst_dout*`), corpo em ISO-8859-1 (acento corrompido
  sem erro), wizard `FORM2` (item some com `ORA-01407`), catálogo de curso
  (renomear exige curso novo + `f_cod_curso2`), grid de citações, áreas de
  atuação quebradas (`gridArea`/`ORA-02291`) e fluxo de publicação (24h).
- SKILL.md, `formularios.md`, `recuperacao.md` e `limitacoes.md` apontam para
  o novo arquivo e registram os limites 16 (nome de curso) e 17 (áreas).

- README reescrito com capa centralizada, marca própria, badges, sumário com
  âncoras, demonstração em SVG e dois diagramas Mermaid (fluxo e delta do plano
  de importação).
- Marca própria do projeto em `docs/assets/logo.svg` (lockup) e
  `logo-mark.svg` (ícone), com PNGs exportados: terminal com prompt e cursor
  sobre as linhas do currículo. Os logotipos oficiais da Plataforma Lattes e do
  CNPq **não** são usados.
- `docs/assets/demo.svg`: reprodução da saída real de `preflight.py`,
  `dedupe.py` e `verify.py`.

## 1.2.2 — 2026-12-12

### Adicionado

- `references/capitulos.md`: fallback para capítulo de livro que o Importar criou
  só com cabeçalho. Cobre exclusão do registro vazio (`f_ctr=E`), campos do
  formulário, `f_serie` numérico, ISBN, autores via `autorGrid`/`autorDP` e
  verificação por `f_ctr=U`.
- README e mapa de referências apontam para o fallback.

### Observado no teste real

- O importador aceitou um lote de 4 capítulos, mas gravou detalhe de apenas 1;
  os outros 3 ficaram na lista com formulário em branco.
- Arquivos com um único capítulo novo foram recusados com o erro genérico de DTD.
- A solução foi excluir os 3 vazios e cadastrar pelo formulário, com os códigos
  de autor lidos de `window.autorDP`. Os 4 ficaram completos.

## 1.2.1 — 2026-12-12

### Corrigido (achado em teste real)

- `build_minimal_import` perdia capítulos: `LIVROS-E-CAPITULOS >
  CAPITULOS-DE-LIVROS-PUBLICADOS` fica um nível abaixo do que o gerador
  percorria. Agora o caminho inteiro é reconstruído.
- `DADOS-GERAIS` mínimo não copiava `SEXO`, exigido pelo DTD 2004.
- Sequência no arquivo mínimo recomeça em **1..N**; usar o máximo do export
  (148…) cria lacuna e o servidor recusa/descarta.
- Teste de regressão para contêiner aninhado.

### Observado no teste real

- O servidor pode recusar o arquivo mínimo mesmo com DTD OK; o fallback é subir
  o XML completo e selecionar só os itens novos no passo 3.
- Um lote de 4 capítulos criou 4 entradas na lista, mas 3 abriram formulário em
  branco. Confira sempre abrindo o item; se persistir, exclua o registro vazio e
  reimporte um a um.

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
