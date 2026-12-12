# Formulários web (o que a importação XML não cobre)

A importação cobre só produções. **Formação complementar, vínculos, projetos,
estágio, monitoria, idiomas e eventos bloqueados como duplicado-por-título**
entram por formulário. Todos são modal-iframe: valem as mesmas técnicas de
`importacao.md` — eval atravessando `document.querySelectorAll("iframe")`,
neutralizar `alert`/`confirm`, habilitar campos `disabled`.

**Capítulo de livro** tem um formulário próprio e um caso especial (autores via
`autorGrid`/`autorDP`, `f_serie` numérico, exclusão de registro vazio). Use
[`capitulos.md`](capitulos.md) quando o Importar criar o capítulo sem detalhe.

## Regra de ouro

Não automatize o que cria registro permanente sem revisão:

- **cadastro de instituição nova** (`gn_inst_outra`);
- **curso novo** (`prc_curso_outro`);
- **área do conhecimento** (árvore AJAX `prc_area_curso`).

São decisões de curadoria do usuário e o registro é compartilhado. Preencha até
onde dá, mostre o que falta e peça a escolha.

## Cursos de curta duração (Formação Complementar)

Lista: `pkg_formacao_compl.lista`.
Incluir: `PKG_FORMACAO_COMPL.form?f_cod=<f_cod>&f_tipo=FA`
(edição: `&f_seq=<n>`).

Passo 1: `f_nivel` (**F**=Curta Duração, **8**=Extensão Universitária,
**E**=MBA, **Y**=Outros), `f_inst`, `f_curso`, `f_carga`, `F_STATUS`
(**N**=em andamento, **S**=concluído, **I**=incompleto) → Avançar → passo 2
(anos).

**Armadilha dupla**:

1. `f_inst`/`f_curso` nascem `disabled`; habilite (`e.disabled = false`) antes
   de preencher, senão o POST sai sem o campo ("Campo Instituição obrigatório").
2. A instituição exige **código** do registro: `f_cod_inst` (`V<13 dígitos>` ou
   `D<...>`) e `f_inst_old` = mesmo texto.

### Lookup de instituição

`gn_inst_form?f_cod=<f_cod>&f_nivel=<nível>` — busca por parte do nome
(`f_nome`) + `f_local_inst` (Brasileira/Estrangeira). O resultado é um
`select[name=f_inst]` cujo value é o código:
`V390600000006=Instituto Federal do Sertão Pernambucano /PE`.
`selecionar()` copia `f_cod_inst = value` e limpa o curso.

- **Muitas empresas não existem no registro**: Alura, AOVS, DIO, Mimo, Canva não
  retornam nada. Há o botão "Cadastrar Nova Instituicao" (`gn_inst_outra`), mas
  o fluxo é manual.
- Busque pela **razão social** (Alura = AOVS Sistemas de Informática S.A.) e
  pelo nome completo ("Instituto Federal de Educação, Ciência e Tecnologia do
  Sul de Minas" acha IFSULDEMINAS; "IFSULDEMINAS" não acha).

### Lookup de curso + área

`prc_curso_form?f_cod=<f_cod>&f_pgm=FORM&f_nivel=<n>&f_inst=<código>` —
`select[name=f_curso]` com os cursos já registrados (value `D90000042`).

Curso novo: `novocurso()` → `prc_curso_outro?...&f_sta_area=S` →
`f_dsc_curso` (nome) + `f_area` (árvore `prc_area_curso`, expansão AJAX nível a
nível) → Confirmar gera o código.

Só depois volte ao form e submeta com `f_cod_curso` (sem código: "Campo Curso
obrigatório não informado").

**Renomear curso é outro fluxo**: `f_curso` é ignorado quando há código. Crie
outro curso em `prc_curso_outro` com o nome certo (≤ 75 caracteres) e aponte o
item para o código novo. Detalhes e a armadilha da etapa 1 do wizard em
[`gravacao-web.md`](gravacao-web.md).

**Pronto quando**: curso aparece na lista `pkg_formacao_compl.lista` com anos e
carga corretos.

## Eventos (quando o import bloqueia por título duplicado)

Item vermelho não entra mais. Cadastre no form:
`PKG_EVENTO.form?f_cod=<f_cod>&F_STA_DIVULGACAO_CIENTIFICA=`.

- `F_FORMA` radios: **38**=Convidado, **39**=Participante, **40**=Ouvinte —
  **clique (`.click()`), não só `.checked`**: o `select[name=F_TPO]` é populado
  no `onclick` (Participante: Poster/Painel, Apresentação oral, Outras formas).
  Depois force `sel.selectedIndex` e confira `sel.value` antes de salvar.
- `f_classif`: **I**=Internacional, **N**=Nacional, **R**=Regional, **L**=Local.
- `F_COD_PROD`: **A31**=Congresso, **A32**=Seminário, **A33**=Simpósio,
  **A34**=Oficina, **A35**=Encontro, **A36**=Olimpíada, **A37**=Feira.
- Campos: `f_nme_evento`, `f_ano`, `f_cidade`, `f_pais` (ISO-3), `f_homepage`,
  `f_titulo` (título da apresentação/trabalho).
- Instituição promotora e participantes ficam em etapa posterior; o cadastro
  básico salva sem ela ("body vazio" no POST = sucesso). Confira
  `pkg_evento.lista` e complete o que faltar pela UI.

**Pronto quando**: o evento aparece na lista com o **próprio nome** em
`PARTICIPANTE-DE-EVENTOS-CONGRESSOS` — sem isso o registro é descartado.

## Vínculos (PIBID, estágio, monitoria, bolsas)

Atuação profissional: `pkg_ativ.lista` → linha da instituição (`onclick` carrega
`PKG_ATIV.cargos_vinculos?f_cod=...&f_codinst=V<código>&f_seq_ativ=<n>`).
Incluir: `PKG_ATIV.vinculos?...`.

Campos: `f_vinc` (tipo do vínculo, ex. "Bolsista PIBID"), `f_stavinc` (0=Não /
1=Sim — vínculo empregatício), `f_enqua` (enquadramento, ex. "Monitor" /
"Estagiário" / "Pesquisador" — **obrigatório**), `f_carga` (horas semanais),
`f_regime` (checkbox dedicação exclusiva), `f_mes_ini`/`f_ano_ini`/
`f_mes_fim`/`f_ano_fim`, `f_status` (**N**=Anterior finalizado, **S**=Atual),
`f_outras_inf` (textarea).

- Monitoria costuma ser vínculo "Monitor" por período; a disciplina cabe em
  `f_outras_inf`.
- `ORA-12899 ... demasiado grande para a coluna` = algum campo estourou o limite
  do Oracle; reduza `f_vinc`/`f_outras_inf` ao mínimo e reenvie (bissecção).
- Aceita N vínculos por instituição (um por período/cargo).

**Pronto quando**: `pkg_ativ.cargos_vinculos` mostra o vínculo com período e
enquadramento.

## Erros de validação

A validação usa um `alerta()` **customizado** (div na página), não
`window.alert`. Neutralizar `window.alert` não esconde a mensagem — dá para
**ler do DOM** depois de `check()`. Aproveite para validar antes de salvar.

## Conferência final (sempre)

Para cada seção mexida, abra a LISTA (`pkg_evento.lista`,
`pkg_formacao_compl.lista`, `pkg_ativ.cargos_vinculos...`) e compare com o que
deveria entrar. Mensagem de sucesso não é conferência; o Exportar mostra a
versão publicada, não a atual.

## Checklist de formulário

- [ ] Sei qual seção e qual item estou criando
- [ ] Habilitei os `disabled` (`f_inst`, `f_curso`, …)
- [ ] Usei o código da instituição/curso, não só o texto
- [ ] Preenchi o obrigatório que o erro opaco não mostra
- [ ] Não criei instituição/curso/área sem o usuário decidir
- [ ] Conferi na LISTA da seção
