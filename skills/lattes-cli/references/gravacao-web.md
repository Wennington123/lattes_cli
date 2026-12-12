# Gravar e editar por formulário (POST direto)

Quando a UI trava (modal com `confirm`, muitos itens, campo que não persiste),
dá para reproduzir o submit com `fetch` dentro da aba logada. O que segue foi
observado em uma edição real (dez/2026) e custou tentativa; siga na ordem.

## 1. Serialize o formulário; não invente campos

Pegue o `<form>` com mais elementos e monte os pares:

- `checkbox`/`radio`: só os `checked`;
- `select`: value da option selecionada;
- resto: `.value` como está.

O corpo **precisa** de `f_cod` e `f_ctr`:

| `f_ctr` | efeito |
| --- | --- |
| `U` | alterar |
| `E` | excluir |
| `I` | incluir |

Sem `f_cod` no corpo o mod_plsql responde **404** (não 401).

## 2. Campo que o procedure não declara derruba o POST

`f_jcr` (artigo) e `f_inst_dout*` (formação) fazem o servidor responder
`404 Not Found`, mesmo com o formulário válido. Remova-os da serialização.

Sintoma: o mesmo form com body reduzido responde 200. Bissecção por campo
acha o culpado em poucos POSTs.

## 3. Corpo em ISO-8859-1

`URLSearchParams` codifica em UTF-8; o servidor lê Latin-1 e grava
`EducaÃ§Ã£o`. Codifique byte a byte:

```js
const enc = (s) => [...s].map((ch) => {
  const c = ch.codePointAt(0);
  if (c < 128) return encodeURIComponent(ch);
  if (c <= 255) return "%" + c.toString(16).toUpperCase().padStart(2, "0");
  return [...new TextEncoder().encode(ch)]
    .map((b) => "%" + b.toString(16).toUpperCase().padStart(2, "0")).join("");
}).join("");

const body = fields.map(([k, v]) => enc(k) + "=" + enc(String(v))).join("&");
```

Acento corrompido **não dá erro**: só aparece ao reler o campo. Reler sempre
com `cache: "no-store"`.

## 4. A `action` do form pode não ser a URL que grava

Às vezes o `action` é `PKG_X.FORM` e responde 404; a URL real aparece em
`cancelar()` (`dc.action = "pkg_x.FORM"`) ou é o próprio `pkg_x.form`. Tente a
`action`; se vier 404, repita com o pathname em minúsculas.

## 5. Lista é somente leitura

`pkg_*.lista` não tem `<form>` nem botão Excluir. Para excluir, abra o item
(`PKG_X.form?f_cod=...&f_seq=N`) e POSTe com `f_ctr=E`. O modal pergunta
"Deseja realmente excluir"; o POST direto dispensa o `confirm`. Depois
reconte a lista: confirme que só o `f_seq` alvo saiu.

## 6. Formulário em duas etapas (`FORM2`)

Formação complementar: etapa 1 (dados gerais) → **Avançar** → etapa 2
(período, bolsa, privacidade). `PKG_FORMACAO_COMPL.FORM2` é a etapa 2.

- POSTar a etapa 1 com `f_ctr=U` grava sem privacidade/anos: o item **some da
  lista** com `ORA-01407` (`EN_PRIVACIDADE.COD_TIPO_PRIVACIDADE` NULL).
- Para editar, percorra as duas etapas no modal (`w.check()` avança) e só
  submeta na segunda, com `f_ano_ini`, `f_ano_fim` e `f_tipo_privacidade=1`.
- Se sumir, o registro ainda existe: reabra pelo `f_seq` e refaça as duas
  etapas; o item volta com período e visibilidade.

## 7. Nome de curso é catálogo, não texto

`f_curso` é ignorado quando existe código (`f_cod_curso2` = `D…`, ou
`f_cod_curso` = `V…`). Editar o texto retorna 200 e mantém o nome antigo.

Para renomear:

1. `prc_curso_outro?f_cod=...&f_nivel=<n>&f_inst=<código>&f_sta_area=S`;
2. `f_dsc_curso` = nome novo (máx. **75** caracteres);
3. `area()` abre `prc_area_curso`; selecione com
   `check(70800006,'Educação',1)` (código da árvore de cursos);
4. Confirme: o curso ganha um código `D…` novo;
5. Aponte o item para o código novo (`f_cod_curso2`) e regrave.

O nome antigo fica no catálogo (não há edição); o item passa a usar o novo.
Códigos `V…` são cursos oficiais (CAPES/instituição); `D…` são do usuário.

## 8. Citações é grid, não string

`prc_ident` guarda `f_nome_citacao` como concatenação das linhas do grid com
`;` sem espaço. O visual `SILVA...;AQUINO...` é renderização; cada linha está
limpa. Não tente "corrigir" o hidden por POST: a página monta XML em
`f_dados_grid` e a gravação direta não persiste.

## 9. Áreas de atuação: quebrado na plataforma

`prc_area_atuacao`: o "Incluir nova" chama `check()` do seletor, que usa
`gridArea` (inexistente; a tela usa `areaGrid`):

```text
can't access property "novoCorpo", grid is undefined
```

POST manual no formato do grid (`1|Educação|r<cod>|1`) retorna
`ORA-02291` (FK `FK_COD_AREA_CON_ATUACAO_RH`) ou `ORA-06502` (nome longo).
Não automatize: oriente a tentar pela UI e, se falhar, abrir chamado em
`suporte@cnpq.br` citando o erro.

## 10. Publicar

1. `pkg_publicar.enviar?...&f_chk=1` (GET) cria a solicitação. Se já existe
   uma, a resposta é um `confirm()` que oferece descartar a anterior.
2. `pkg_publicar.salvar?f_cod=...&f_idioma=1&f_email_contato=...` finaliza e
   responde "O currículo foi enviado para publicação."
3. A consulta pública pode ficar **até 24h** na versão antiga; o menu do autor
   já mostra a data nova. Não use a página pública como prova imediata.

## Verificação

POST 200 não é prova: a resposta pode ser vazia ou um script que fecha o
modal. Releia o item (`cache: "no-store"`) e a lista, e confira o campo
alterado. Para exclusão, reconte a lista.
