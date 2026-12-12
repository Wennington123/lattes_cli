# Recuperação: sintoma → causa → ação

Use esta tabela antes de inventar um caminho novo. As receitas abaixo assumem
que você está na aba logada e que `scripts/preflight.py` passou.

## Tabela

| Sintoma | Causa provável | Ação |
| --- | --- | --- |
| `eval` não retorna / aba congela | `alert`/`confirm` de iframe | `firefox-cli reload`; neutralizar antes do próximo clique |
| "Ambiguous tab" | aba extra (DTD/ajuda) | `firefox-cli tab list`; `tab close id:<n>`; `--tab id:N` |
| `atob` → "invalid character" | buffer `__LATTES_GZ` de um eval anterior | recarregar e rodar os chunks de novo, sem reload no meio |
| `input[type=file]` não encontrado | iframe errado ou tela errada | conferir `src` com `pkg_importa`; abrir Importar |
| `Mixed Content` / `NetworkError` | https → `http://127.0.0.1` | não usar servidor local; injetar o arquivo por JS |
| "script too large" / eval corta | limite de ~100 KB | `emit_js.py` com chunk menor (`--chunk-size 40000`) |
| Importar reabre no passo 2/3 | solicitação pendente | descartar (`f_ctr=D`) ou confirmar antes de reenviar |
| "Não foi possível... problemas:" vazio | item vermelho ou DTD | conferir marcador; validar DTD; bissecção do lote |
| DTD recusa o arquivo | violação nova (ordem, `ENSINO`, `&`) | `dtd_validate.py`; comparar com o export; `check-order` |
| "Sucesso" mas item não está na lista | descarte silencioso (participante/sequência) | conferir lista; corrigir o XML; reenviar |
| Lista não mostra item recém-importado | cache da listagem | refazer o GET com `cache: no-store` / F5 |
| Mínimo recusado no passo 1 | servidor exige o XML completo | subir `editado.xml`; se for capítulo, `references/capitulos.md` |
| Item na lista abre formulário em branco | import gravou só o cabeçalho | excluir (`f_ctr=E`) e cadastrar pelo form (`capitulos.md`) |
| Exportar mostra versão antiga | export entrega a versão publicada | conferir na LISTA, não no export |
| ORA-12899 no formulário | campo Oracle curto | reduzir `f_vinc`/`f_outras_inf`; bissecção |
| POST responde `404 Not Found` | campo que o procedure não declara (`f_jcr`, `f_inst_dout*`) ou falta `f_cod` | remover o campo / incluir `f_cod`; ver `gravacao-web.md` |
| Acento virou `Ã§` ao reler | corpo JSON/`URLSearchParams` em UTF-8 | reenviar com corpo percent-encoded em ISO-8859-1 |
| Item sumiu da lista após salvar | etapa 1 do wizard (`FORM2`) gravada sem privacidade/anos | reabrir pelo `f_seq`, refazer as duas etapas (`ORA-01407` no log) |
| Nome de curso não muda | `f_curso` é ignorado: vale o código do catálogo | criar curso novo (`prc_curso_outro`) e repontuar `f_cod_curso2` |
| `gridArea is undefined` em Áreas de atuação | bug da plataforma (a tela usa `areaGrid`) | não automatizar; chamado em `suporte@cnpq.br` |
| "Campo Instituição obrigatório" com valor na tela | campo `disabled` | `e.disabled = false` antes de setar `.value` |
| `F_TPO` vazio | select populado no `onclick` de `F_FORMA` | `.click()` no radio; forçar `selectedIndex`; conferir `value` |
| Instituição não achada | fora do registro do CNPq | cadastro manual (`gn_inst_outra`); buscar razão social |
| Redireciona para login | sessão SSO expirada | logar na aba; não copiar cookies para curl |
| Item duplicado na lista | "Produção sem título" ou retry | não selecionar sem título; deduplicar antes |

## Receitas

### Dialog travou o eval

```bash
firefox-cli reload
```

Depois reconfira o estado (lista ou passo) antes de continuar. Prevenção:
rodar `00-neutralize.js` antes de qualquer clique e neutralizar também
`iframe.contentWindow.alert/confirm`.

### Base64 corrompido

Sintoma: `atob` reclama de caractere inválido ou o XML descomprime truncado.
Causa: reload no meio, buffer antigo ou chunk faltando. Ação: reload, rodar
`00-neutralize.js`, todos os `10-upload-*.js` em ordem e só então o
`10-upload-final.js`. O final zera o buffer.

### "Ambiguous tab"

```bash
firefox-cli tab list
firefox-cli tab close id:<n>     # abas de DTD/ajuda
firefox-cli eval --tab id:2 '...'
```

Abas de DTD e ajuda abrem sozinhas em alguns cliques. Feche-as antes do próximo
eval.

### Solicitação pendente

Se o Importar abre direto no passo 2/3, existe solicitação em aberto. Ou
descarte (`f_ctr=D`) e recomece, ou confirme a pendente e confira o resultado.
Não há duas ao mesmo tempo.

### Item vermelho

Não confirme. O servidor responde com lista vazia e consome a solicitação.
Tire o item do lote (`plan_import.py` já faz isso quando o título existe) e
cadastre pelo formulário. Se for falso positivo (título igual a outro tipo de
produção), o formulário é o único caminho.

### Erro de DTD sem detalhe

1. `python3 scripts/dtd_validate.py editado.xml --dtd LMPLCurriculo.DTD`
2. compare o número/tipo de violações com o export original (baseline 7)
3. `python3 scripts/edit_xml.py check-order --xml editado.xml`
4. se persistir, importe em lotes menores (o erro é do item, não do arquivo)

### Item não entrou apesar de "sucesso"

1. abra a LISTA da seção (`pkg_evento.lista`, lista de artigos etc.)
2. rode `40-scrape-list.js` e salve `actual.json`
3. `python3 scripts/verify.py --expected expected.json --actual actual.json`
4. faltante: reenvie só ele (flakiness) ou formule
5. confira se o evento tem a própria pessoa em
   `PARTICIPANTE-DE-EVENTOS-CONGRESSOS`

### Formulário: campo obrigatório que "está preenchido"

Habilite o campo antes (`e.disabled = false`), use o **código** do lookup
(`f_cod_inst`/`f_cod_curso`) e leia a mensagem do `alerta()` customizado no DOM
após `check()`. O texto do erro costuma dizer o campo real.

### ORA-12899

O nome da coluna vem cortado. Reduza os campos livres ao mínimo, salve, e
reintroduza o texto em pedaços para descobrir o limite — ou deixe o detalhe em
`f_outras_inf` com menos caracteres.

### Sessão

Se qualquer requisição cair em `pkg_sec.logon` ou redirecionar para
`lattes.cnpq.br`, a sessão não está válida naquela aba. Faça login manualmente e
recomece do ponto seguro (export ou lista). Não tente reautenticar por script.
