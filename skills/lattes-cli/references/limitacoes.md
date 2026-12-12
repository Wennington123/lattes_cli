# Limitações observadas (comprovadas em uso)

Consolidado de uma atualização real (193 documentos locais, ~60 itens
importados + formulários), com reprodução. Onde a documentação antiga da
comunidade dizia o contrário, está anotado. **Última verificação: nov/2026** —
se a plataforma mudou, atualize esta data e `metadata.last-verified` do
`SKILL.md`.

## Tabela rápida

| # | Limite | Efeito | Contorno |
| --- | --- | --- | --- |
| 1 | Importar cobre só produções (17 módulos) | formação/projeto/estágio/idioma/vínculo ignorados | formulário |
| 2 | Validação pelo DTD 2004 | arquivo inteiro recusado | `dtd_validate.py` |
| 3 | Vermelho bloqueia | solicitação consumida sem importar | `dedupe.py` + formulário |
| 4 | Match por título | falso positivo entre tipos | formulário |
| 5 | Filtro de ano | itens antigos nem aparecem | menor ano no passo 2 |
| 6 | "Sucesso" não confirma | item some em silêncio | conferir lista + `verify.py` |
| 7 | Flakiness | mesmo item falha e entra depois | reenviar só o faltante |
| 8 | Sequência | lacuna/ausente = descarte | acima do máximo, contíguo |
| 9 | Sessão SSO | curl não autentica | aba logada |
| 10 | Dialog de iframe | eval trava | neutralizar antes |
| 11 | Eval 100 KB | upload grande não cabe | gzip+base64 em chunks |
| 12 | Instituição fora do registro | não dá para preencher | cadastro manual |
| 13 | Export XML = só Produções | formação/atuação/dados pessoais ausentes | não usar como backup total |
| 14 | Inovação, Educação e Popularização, Citações fora do DTD | não sobem por importação | formulário e "Sim" na origem |
| 15 | Sem "Enviar ao CNPq" | alteração fica em rascunho | enviar no fim do fluxo |
| 16 | Nome de curso preso ao catálogo | editar `f_curso` não muda nada | criar curso novo e repontuar |
| 17 | Áreas de atuação quebradas | "Incluir nova" lança erro de JS | chamado no suporte |

## 1. Importar XML

### Cobertura — só produções

O importador tem 17 módulos (artigos, livros/capítulos, trabalhos em anais,
apresentações, outras produções bibliográficas, softwares, produtos, processos,
trabalhos técnicos, outras produções técnicas, produção artística/cultural,
orientações, demais trabalhos, eventos, bancas). **Tudo fora disso é ignorado
silenciosamente**: formação complementar, monitorias, projetos de pesquisa,
estágio, idiomas, áreas de atuação. Vão por formulário ou vínculo em Atuação
Profissional.

### Validação pelo DTD 2004, não pelo XSD 2022

Qualquer violação de DTD recusa o arquivo inteiro ("Não foi possível processar o
arquivo enviado... DTD do Currículo Lattes"):

- `PROJETO-DE-PESQUISA` com `NATUREZA="ENSINO"` — o DTD só aceita
  DESENVOLVIMENTO/EXTENSAO/PESQUISA/OUTRA. PIBID precisa virar EXTENSAO/OUTRA.
- atributo não declarado;
- `&` não escapado;
- contêiner fora de ordem.

O export oficial carrega **7 violações benignas** (atributos novos que o DTD
2004 não declara): `ORCID-ID`, `PCD` (DADOS-GERAIS); `ELETRONICO`,
`OUTRA-FORMA-DE-CONTATO`, `REDE-SOCIAL` (ENDERECO); `STATUS-OASISBR`, `ID-OASIS`
(MESTRADO). Elas importam; o baseline está em `assets/dtd-baseline.json`.
**Violação nova ≠ 8.**

### Marcador vermelho BLOQUEIA

Item vermelho ("está cadastrada") confirmado no passo 3 responde "Não foi
possível atualizar as informações porque ocorreram os seguintes problemas:" com
**lista vazia** e consome a solicitação. A doc antiga dizia que vermelho era só
aviso e duplicava; o comportamento atual é bloqueio.

- O match é por **TÍTULO**: participação em evento cujo título iguala um resumo
  em "Outras produções bibliográficas" fica vermelha sem a participação estar
  cadastrada. Ex.: "Aprimorando o Ensino da Matemática..." (resumo) x a
  apresentação do mesmo trabalho. Vai por formulário.
- Itens "Produção sem título" (eventos de ouvinte) são sempre verdes e nunca
  casam — importar duplica. Não selecione.

### Filtro de ano do passo 2

`f_ano_prod` ("Produção C&T a partir de") limita a lista do passo 3. O default é
o ano mais recente; com ele, itens antigos nem aparecem. Escolha o **menor ano**
quando a edição tocar itens antigos.

### Arquivo mínimo recusado (teste real, dez/2026)

O servidor recusou um `import-minimal.xml` com DTD OK e `SEXO`, com o erro
genérico de DTD. O mesmo lote passou com o **XML completo** (export + itens
novos) e seleção só dos novos no passo 3. Portanto: mínimo é a primeira
tentativa, não a única; se o passo 1 recusar, use o `editado.xml`.

### Registro criado sem detalhe (teste real, dez/2026)

Em um lote de 4 capítulos, 4 entradas apareceram na lista, mas 3 abriram
formulário em branco (`f_ctr=I`, sem livro/páginas/autores) e 1 abriu completo.
O importador aceitou o lote, mas gravou só o cabeçalho dos capítulos da série
“Caminhos para a Diversidade”; arquivos com um único capítulo novo foram
recusados com o erro genérico de DTD.

Solução que funcionou: **excluir os registros vazios** (`f_ctr=E`) e cadastrar
os 3 pelo formulário do capítulo, preenchendo os campos e setando o
`autorGrid` com os códigos de `window.autorDP`. Passo a passo e script:
`references/capitulos.md`. Depois disso, os 4 ficaram com `f_ctr=U`, livro,
ISBN, páginas e autores corretos.

Detalhes que o formulário revelou: `f_serie` só aceita número (“Caminhos para a
Diversidade” dá “Série inválida”); ISBN é validado pelo dígito; o dono do CV
precisa estar na lista de autores (`checkIncluiUsuarioComoAutor`).

### "Sucesso" não é conferência

O passo 3 pode responder "A operação foi realizada com sucesso!" e o item não
entrar. Caso reproduzido: evento sem a própria pessoa em
`PARTICIPANTE-DE-EVENTOS-CONGRESSOS` foi descartado, consumindo uma sequência do
servidor. Confira a LISTA da seção (`pkg_evento.lista` etc.). O **Exportar
entrega a versão publicada**, não a atual — reexportar logo após importar mostra
o currículo antigo e não prova nada.

### Flakiness real

O mesmo item, no mesmo arquivo, pode não entrar numa tentativa e entrar na
seguinte (reproduzido 3×). Também relatado no `rlueder/lattes-editor` PR #73.
Não trate "falhou" como definitivo em uma tentativa: confira a lista e reenvie.

### Sequências do servidor

`TRABALHO-EM-EVENTOS` sem `SEQUENCIA-PRODUCAO` = descarte silencioso; com
sequência em lacuna da exportação = descarte; acima do máximo = aceito. Cada
importação confirmada consome números do servidor, que não são os do arquivo.

### Solicitação pendente

Solicitação não confirmada/descartada trava novos uploads: o Importar reabre no
passo 2/3 dela. Descarte (`f_ctr=D`) ou confirme antes de reenviar. Só existe uma
pendente por vez.

### Sessão

O cvlattesweb depende de SSO Keycloak: cookies `imp`/`imp2` copiados para curl
não autenticam (cai em `pkg_sec.logon` / redirect para lattes.cnpq.br). Toda
operação precisa ser dentro da aba logada (eval / `fetch` com
`credentials: "include"`). Form POST direto via curl está fora.

### ZIP e erros opacos

O passo 1 recusa ZIP — descompacte e envie o `.xml` puro. As mensagens
("problemas:" vazio, "Erro. Não foi possível processar") não dizem a causa; não
há log acessível. Metodologia que funciona: validar com lxml contra o DTD
(diferença contra o export isola o problema) ou importar em lotes menores.

## 2. Formulários web

- **Campos `disabled`**: `f_inst`/`f_curso` (formação) e outros nascem
  desabilitados e são populados por lookup. Setar `.value` sem antes
  `e.disabled = false` = POST sem o campo ("Campo Instituição obrigatório" com o
  valor visível na tela).
- **Registro de instituições incompleto**: Alura, AOVS, DIO, Mimo, Canva não
  existem no lookup `gn_inst_form` (nem por razão social). Instituição nova
  exige `gn_inst_outra` + curso novo (`prc_curso_outro`) + área pela árvore AJAX
  (`prc_area_curso`) — inviável de automatizar com segurança; faça na UI.
- **Área do conhecimento**: árvore hierárquica com expansão AJAX; automação
  frágil e a escolha é julgamento do usuário (risco de poluir o registro).
- **`F_TPO` só popula no `onclick` do radio `F_FORMA`**: setar `.checked` não
  popula o select. Use `.click()` e force `sel.selectedIndex`; confira
  `sel.value` antes de salvar.
- **ORA-12899**: colunas Oracle pequenas em vínculo/formação; estourar devolve
  "valor é demasiado grande para a coluna" com o nome cortado. Reduza
  `f_vinc`/`f_outras_inf` ao mínimo e reenvie (bissecção).
- **Erros DHTML**: a validação usa `alerta()` customizado (div), não
  `window.alert` — dá para LER a mensagem do DOM após `check()`.

## 3. firefox-cli / automação de iframe

- **`confirm()`/`alert()` de iframe travam a thread**: o eval não retorna
  (timeout) e a extensão não vê o dialog. Recuperação: `firefox-cli reload`.
  Prevenção: sobrescreva `alert`/`confirm` no iframe E no top window antes de
  qualquer clique (`00-neutralize.js`).
- **`input[type=file]` dentro de iframe**: `firefox-cli upload` não alcança;
  `snapshot` também não lista. Injete via JS (`DataTransfer` + `File`).
- **Limite do eval: 100 KB por script**; XML grande vai comprimido e fatiado.
- **Mixed content**: página https não faz fetch para `http://127.0.0.1`;
  servidor local não serve de transporte.
- **Eval multi-statement pode retornar `undefined`** mesmo executando —
  embrulhe em IIFE com `return`.
- **Globals persistem entre evals, mas morrem em reload** — e o reload acontece
  sozinho em algumas telas; resete os buffers antes de reusar, senão o base64
  concatenado corrompe (`atob` → "invalid character").
- **Abas extras**: link de ajuda/DTD abre aba nova e o próximo eval vira
  "Ambiguous tab" — feche com `firefox-cli tab close id:<n>` e passe
  `--tab id:N`.

## 4. lattes-toolkit

- `bibliographicProduction.booksAndChapters` não expõe
  `CAPITULO-DE-LIVRO-PUBLICADO` (só LIVRO-PUBLICADO-OU-ORGANIZADO) — capítulos
  existem no XML mas aparecem em outra chave/unmapped. Confira o XML cru antes
  de concluir que "não está catalogado".
- O resumo do `parse` (articles/advisoriesCompleted) é raso para auditoria —
  para comparar "o que tem" vs "o que deveria ter", itere as estruturas tipadas
  ou o XML cru.
- `set`/`patch` fazem backup e sincronizam só a seção — mas edição estrutural
  fina (ordem de contêineres, atributos de DTD) ainda é manual no XML cru,
  seguida de validação e re-parse.

## 5. Gravação por formulário (POST direto)

Reprodução de dez/2026, corrigindo páginas, 4 nomes de curso e 25 duplicatas:

- `f_jcr` (artigo) e `f_inst_dout*` (formação) derrubam o POST com
  `404 Not Found`; remova-os da serialização.
- Corpo em UTF-8 grava `EducaÃ§Ã£o` sem dar erro; o servidor lê ISO-8859-1.
  Percent-encode byte a byte e releia o campo para conferir.
- Gravar a etapa 1 de `PKG_FORMACAO_COMPL.FORM2` com `f_ctr=U` remove
  privacidade/anos e o item **some da lista** (`ORA-01407`). Reabrir pelo
  `f_seq` e refazer as duas etapas restaura.
- Renomear curso: `f_curso` é ignorado; vale o código `D…`/`V…`. Crie o curso
  em `prc_curso_outro` (nome ≤ 75 caracteres, área obrigatória via
  `prc_area_curso`) e aponte `f_cod_curso2` para o código novo.
- Áreas de atuação: o seletor usa `gridArea` (inexistente; a tela usa
  `areaGrid`) e lança `can't access property "novoCorpo", grid is undefined`.
  POST manual no formato `1|Educação|r<cod>|1` retorna `ORA-02291` (FK) ou
  `ORA-06502` (nome longo). Sem contorno pela API.

Receita completa: [`gravacao-web.md`](gravacao-web.md).

## 6. Corroboração externa

| Fonte | O que confirma |
| --- | --- |
| `rlueder/lattes-editor` PR #73 | importação frágil; arquivo mínimo com `NACIONALIDADE`/`PERMISSAO-DE-DIVULGACAO`; passos 1–2 via conector |
| `paladini/lattes-toolkit` issues/docs | modelo tipado, backup, allowlist, importação manual |
| `rafatieppo/lucylattes` | captcha bloqueia scraping em massa; extração é outro problema |
| `unifesp/prodmais` | consumo de XML para busca, não edição |

Se um destes limites mudar, registre a data e o teste que provou a mudança —
esta lista é o ativo mais valioso da skill.
