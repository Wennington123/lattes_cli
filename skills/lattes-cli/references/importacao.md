# Exportar e importar pela sessão do Firefox

O importador do Lattes **só adiciona produções**. Ele não atualiza item
existente, não remove nada e não cobre formação, projetos, estágio, idiomas nem
vínculos. Todo o desenho abaixo parte disso: o arquivo que sobe é **mínimo**,
com só os itens novos.

## 1. Exportar

O export fica em **Menu secundário › Exportar** (`PKG_MENU.menu`). O modal abre
um iframe `pkg_impcv.get_arquivo?f_cod=...` com o formulário:

```js
// firefox-cli eval — dentro da página do menu; ou use scripts/emit_js.py export
(() => {
  const f = [...document.querySelectorAll("iframe")].find((f) =>
    (f.getAttribute("src") || "").includes("pkg_impcv")
  );
  const fm = f.contentDocument.PKG_IMP;
  fm.f_tpo_arq[1].checked = true; // [0]=RTF, [1]=XML
  fm.f_ctr.value = "G";
  fm.submit();
})();
```

O download cai como `CV_<id>.zip` no diretório de download do Firefox (pode ser
localizado; o script usa `xdg-user-dir DOWNLOAD`). O ZIP contém `<id>.xml` em
ISO-8859-1.

```bash
python3 scripts/emit_js.py export --out js/   # 00-neutralize.js + 05-export.js
python3 scripts/export.py --wait 90 --out curriculo.xml
```

**Não tente curl/fetch com os cookies** (`imp`, `imp2`): a sessão do
cvlattesweb depende do SSO Keycloak (`login.cnpq.br`) e o curl cai em
`pkg_sec.logon`. Toda operação acontece dentro da aba logada.

## 2. Por que arquivo mínimo

Importar o export inteiro depois de editar funciona, mas erra por três motivos:

1. qualquer violação de DTD recusa o arquivo **inteiro**;
2. item existente fica vermelho e bloqueia a solicitação;
3. sequência em lacuna é descartada em silêncio.

O arquivo mínimo leva raiz + `DADOS-GERAIS` com cinco atributos
(`NOME-COMPLETO`, `NOME-EM-CITACOES-BIBLIOGRAFICAS`, `NACIONALIDADE`,
`PERMISSAO-DE-DIVULGACAO`, `SEXO`) + os itens novos nos contêineres originais.
CPF, RG, nascimento, endereço, filiação e documentos ficam de fora. As
sequências recomeçam em **1..N** (não use o número do export: vira lacuna).

`plan_import.py` gera esse arquivo a partir do delta entre export e editado,
numera os novos e grava `expected.json` com os títulos que devem aparecer na
lista.

> **Teste real (dez/2026):** o servidor recusou o mínimo mesmo com DTD OK e
> `SEXO`, com o erro genérico de DTD. O mesmo lote passou com o **XML completo**
> (export + itens novos) e a seleção só dos novos no passo 3. Se acontecer,
> use o `editado.xml` como arquivo do passo 1 — o plano continua valendo.

> A ideia do arquivo mínimo foi validada no `rlueder/lattes-editor` (PR #73). O
> XSD exige `NACIONALIDADE` e `PERMISSAO-DE-DIVULGACAO`; sem eles o arquivo não
> valida.

## 3. Importar — os três passos

Menu secundário › Importar (`pkg_importa_xml.inicio?f_cod=<10 chars>`).

### Passo 1 — upload

Form `fl`, POST multipart para `pkg_importa_xml.inicio`:

| Campo | Valor |
| --- | --- |
| `file` | o `.xml` puro (não o ZIP) |
| `f_cod` | 10 caracteres da URL |
| `f_ctr` | `I` |
| `f_ret` | retorno |

O botão chama `check()`, que só valida a extensão `.xml`. O conteúdo é validado
depois, contra o DTD 2004. Se houver violação, a resposta é "Não foi possível
processar o arquivo enviado... DTD do Currículo Lattes" e nada é importado.

### Passo 2 — módulos e ano

Form `pkg_imp_xml`, POST urlencoded para `pkg_importa_xml.mostra_modulos`:

- `f_cod`
- `f_solic` — número da solicitação criada no passo 1
- 17 checkboxes `f_chkp` (1 Artigos completos … 16 Eventos, 17 Bancas)
- `f_ano_prod` — "Produção C&T a partir de" — **limita a lista do passo 3**

O default é o ano mais recente. Se a edição toca itens antigos, escolha o
**menor ano** do select. `emit_js.py modules` marca os 17 e escolhe o menor.

### Passo 3 — seleção

Form `pkg_imp_xml`, POST para `pkg_importa_xml.mostra_lista_prod`:

- um checkbox `f_sq` por item; o valor é o **id do servidor** (não a
  `SEQUENCIA-PRODUCAO` do arquivo);
- marcador `<b class="quadrado verde">` (não cadastrada) ou `vermelho` (já
  cadastrada);
- `enviar()` põe `f_ctr=I`.

Use `30-scrape.js` para listar índice/id/verde/vermelho, `31-select.js` para
marcar índices e `32-submit.js` para confirmar.

## 4. Armadilhas (testadas na prática)

- **Vermelho bloqueia.** Confirmar item vermelho responde "Não foi possível
  atualizar as informações porque ocorreram os seguintes problemas:" com lista
  VAZIA e consome a solicitação sem importar nada. A doc antiga dizia que
  vermelho era só aviso; mudou.
- **O match do vermelho é por TÍTULO.** Uma participação em evento cujo título
  iguala um resumo em "Outras produções bibliográficas" fica vermelha sem a
  participação existir. `dedupe.py` reproduz a regra localmente.
- **"Produção sem título"** (eventos de ouvinte) é sempre verde e nunca casa;
  importar duplica. Não selecione.
- **Uma solicitação pendente trava novos uploads.** Se o Importar abre no passo
  2/3, descarte (`f_ctr=D`) ou confirme antes de reenviar.
- **"Sucesso" não garante que entrou.** Caso reproduzido: evento sem a própria
  pessoa em `PARTICIPANTE-DE-EVENTOS-CONGRESSOS` é descartado em silêncio,
  consumindo sequência. Confira a LISTA da seção.
- **O Exportar entrega a versão publicada**, não a atual. Reexportar logo depois
  de importar mostra o currículo antigo e não prova nada.
- **Flakiness real.** O mesmo item, no mesmo arquivo, pode não entrar numa
  tentativa e entrar na seguinte (reproduzido 3×; também relatado no
  `rlueder/lattes-editor` PR #73). Reenvie só o faltante.
- **Lista em cache.** `pkg_*.lista` pode devolver a versão anterior mesmo depois
  de importar. Recarregue com `cache: "no-store"` (ou F5) antes de concluir que
  faltou.
- **Registro sem detalhe.** Em um lote real de 4 capítulos, 4 entradas apareceram
  na lista, mas 3 abriram formulário em branco (`f_ctr=I`) e 1 abriu completo.
  O importador aceita o lote e cria só o cabeçalho dos capítulos da série. Abra
  cada item depois de importar; se o detalhe não estiver lá, exclua o registro
  vazio e cadastre pelo formulário (`references/capitulos.md`).
- **Sequência** ausente, em lacuna ou repetida = descarte silencioso. Acima do
  máximo = aceito. Cada importação confirmada consome números do servidor, que
  não são os do arquivo.
- **ZIP é recusado** no passo 1; descompacte.
- **Erros opacos**: "problemas:" com lista vazia, sem log acessível. Valide com
  lxml contra o DTD (baseline de 7 violações) ou importe em lotes menores.
- **Só uma solicitação por vez** existe por usuário.
- **Sessão**: cookies copiados não autenticam; use a aba logada, inclusive para
  `fetch(..., {credentials: "include"})`.

## 5. Dirigindo o navegador

- O conteúdo dos modais vive em **iframes**. `snapshot` não alcança inputs de
  arquivo; use `eval` atravessando `document.querySelectorAll("iframe")`.
- `firefox-cli upload` não acha `input[type=file]` dentro do iframe. Injete por
  JS: `DataTransfer` + `File`. Servidor local não serve de transporte (mixed
  content https→http); o XML comprimido em base64 cabe no limite de 100 KB do
  eval.
- **Não recarregue** no meio do upload: `window.__LATTES_GZ` morre e o base64
  concatenado corrompe (`atob` → "invalid character"). `emit_js.py` fatia o
  payload em vários arquivos para caber no limite.
- **Neutralize `alert`/`confirm` no iframe E no top window ANTES de clicar.**
  `confirm()` de iframe trava a thread e o eval só volta depois de
  `firefox-cli reload`. `00-neutralize.js` faz isso.
- **Abas extras**: link de ajuda/DTD abre aba nova e o próximo eval vira
  "Ambiguous tab". Feche com `firefox-cli tab close id:<n>` e passe
  `--tab id:N`.
- **Eval multi-statement pode retornar `undefined`** mesmo executando — embrulhe
  em IIFE com `return`.
- **Globals persistem entre evals, mas morrem em reload**, e algumas telas
  recarregam sozinhas. Resete os buffers antes de reusar.

## 6. Sequência operacional

```bash
python3 scripts/preflight.py
# Exportar na UI + emit_js export + export.py
python3 scripts/catalog.py ~/certificados --out catalog.json
python3 scripts/dedupe.py --export curriculo.xml --candidates catalog.json
# editar: toolkit + edit_xml.py
python3 scripts/plan_import.py --original curriculo.xml --edited editado.xml \
  --dtd LMPLCurriculo.DTD --out-dir .
# ler import-plan.md, aprovar
python3 scripts/emit_js.py upload --xml import-minimal.xml --out js/
# 00 -> 10-upload-* -> final -> 20 -> 30 -> 31 -> 32
python3 scripts/emit_js.py verify --out js/
# 40-scrape-list.js na lista -> actual.json
python3 scripts/verify.py --expected expected.json --actual actual.json
```

**Pronto quando**: `verify.py` diz `faltando: 0`. Qualquer outra resposta é
retrabalho (reenviar faltante ou formulário).
