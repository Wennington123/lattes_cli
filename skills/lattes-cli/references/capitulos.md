# Capítulo de livro pelo formulário (fallback do Importar)

Use quando o Importar criar o capítulo **sem detalhe** (aparece na lista, mas o
formulário abre em branco, `f_ctr=I`) ou recusar o arquivo com um capítulo só.
Aconteceu em teste real (dez/2026) com capítulos da série “Caminhos para a
Diversidade”: o importador criou 3 cabeçalhos vazios e só gravou detalhe de 1.

## Quando usar

- O item está na lista `pkg_lvr_cap.lista`, mas ao abrir `f_seq` o formulário vem
  vazio / `f_ctr=I`.
- O passo 1 recusa um XML com um único capítulo novo (erro genérico de DTD).
- Você precisa corrigir autor/ordem/páginas de um capítulo já criado.

## Antes de cadastrar

1. Confirme o `f_cod` curto no menu (ex.: `K1133568T3`), não o `f_cod` longo da URL.
2. Delete o registro vazio, se existir:
   - abra `PKG_LVR_CAP.FORM_CAP?...&f_seq=<seq>`;
   - o link **Excluir** chama `del()` → `f_ctr="E"`;
   - por fetch: monte o body com os campos do form e troque `f_ctr` para `E`.
3. Leia os autores disponíveis em `window.autorDP` (topo do menu) e guarde
   `l` (nome), `t` (citação) e `c` (código). O seu `c` é negativo (`-1`, `-2`, …).

## Campos do formulário

`PKG_LVR_CAP.FORM_CAP?f_cod=<f_cod>` (novo) ou `...&f_seq=<seq>` (edição).

| Campo | Conteúdo |
| --- | --- |
| `f_titulo_cap` | título do capítulo, como no PDF |
| `f_ano` | ano (4 dígitos) |
| `f_meio` | `D` para digital |
| `f_homepage` | URL do livro/leitor |
| `f_titulo` | título do livro |
| `f_organizadores` | nomes separados por `; ` |
| `f_volume_c` | número do volume (`3`, `4`, …) |
| `f_pag_ini` / `f_pag_fim` | páginas (obrigatórias; final > inicial) |
| `f_edicao` | `1` |
| `f_serie` | **só números** (ex.: `3`); texto dá “Série inválida” |
| `f_isbn` | só dígitos (10 ou 13); o form valida o dígito |
| `f_cidade_ed` | cidade como na capa (ex.: `Belém - PA`) |
| `f_editora` | editora (ex.: `Editora IFPA`) |
| `f_titulo_cap_en` / `f_ref_en` | opcionais |

`f_serie` é “Número da série”, não o nome da série. Se não houver número, deixe
vazio — nunca coloque “Caminhos para a Diversidade”.

## Autores

O form exige que o dono do currículo esteja na lista
(`checkIncluiUsuarioComoAutor`). O grid usa `autorGrid` e serializa em
`f_autores_l` no submit. Cada registro:

```js
{ l: "Nome Completo", t: "SOBRENOME, N. C.", c: "12", editable: false, deletable: true }
```

`c` é o código em `window.autorDP`; para o próprio usuário é negativo e escolhe
a variante de citação (`-1` para “SILVA, W. D. S.”, por exemplo). A ordem do
array é a ordem de autoria. Termine com um `{}` (linha vazia do grid).

## Script de cadastro

Rode na aba do menu (a que tem `modalCV1`/`modalCV2`), via `firefox-cli eval`.
Troque `__F_COD__` e os dados.

```js
(async () => {
  const data = {
    tituloCap: 'Título do capítulo',
    ano: '2026',
    meio: 'D',
    homepage: 'https://…',
    tituloLivro: 'Título do livro',
    organizadores: 'Nome 1; Nome 2',
    volume: '3',
    pagIni: '245',
    pagFim: '255',
    edicao: '1',
    serie: '3',
    isbn: '9786558151517',
    cidade: 'São Luís - MA',
    editora: 'Editora IFMA',
    autores: [
      { l: 'Thiago Coelho de Santana', t: 'SANTANA, T. C.', c: '12' },
      { l: 'Wennington Dias Aquino', t: 'SILVA, W. D. S.', c: '-1' },
    ],
  };

  modalCV2.setarUrl('PKG_LVR_CAP.FORM_CAP?f_cod=__F_COD__', true);
  await new Promise(r => setTimeout(r, 3000));

  const w = modalCV2.iframe.contentWindow;
  const d = modalCV2.iframe.contentDocument;
  const set = (n, v) => { const e = d.querySelector(`[name=${n}]`); if (e) e.value = v; };

  set('f_titulo_cap', data.tituloCap);
  set('f_ano', data.ano);
  set('f_meio', data.meio);
  set('f_homepage', data.homepage);
  set('f_titulo', data.tituloLivro);
  set('f_organizadores', data.organizadores);
  set('f_volume_c', data.volume);
  set('f_pag_ini', data.pagIni);
  set('f_pag_fim', data.pagFim);
  set('f_edicao', data.edicao);
  set('f_serie', data.serie);
  set('f_isbn', data.isbn);
  set('f_cidade_ed', data.cidade);
  set('f_editora', data.editora);

  w.autorGrid.setProvider([
    ...data.autores.map(a => ({ ...a, editable: false, deletable: true })),
    {},
  ]);

  [...d.querySelectorAll('a')].find(a => /salvar/i.test(a.textContent || '')).click();
  await new Promise(r => setTimeout(r, 4000));
  return (d.body?.innerText || '').slice(0, 200);
})()
```

Se o formulário ainda estiver aberto, leia a mensagem: os erros de campo usam
`alerta()` customizado (div), não `window.alert`. `input-error` marca o campo.

## Verificação (sempre)

1. `pkg_lvr_cap.lista?f_cod=<f_cod>` com **`cache: "no-store"`** (a lista cacheia).
2. Abra `PKG_LVR_CAP.FORM_CAP?...&f_seq=<seq>`.
3. Confirme:
   - `f_ctr=U` (edição com dados), não `I`;
   - título do capítulo, livro, ISBN, páginas, cidade/editora;
   - `autorProvider` (ou `autorGrid.getProvider()`) com os autores na ordem certa.

`f_ctr=I` com campos vazios = registro fantasma; exclua e refaça pelo formulário.

## Armadilhas observadas

- **`f_serie` só aceita número.** “Caminhos para a Diversidade” dá “Série inválida”.
- **ISBN** precisa passar no dígito verificador; use só dígitos.
- **Páginas** são obrigatórias; final maior que inicial.
- **Autor obrigatório**: sem o dono do CV em `autorGrid`, o Salvar não envia.
- **Códigos de autor** são do `autorDP` da sessão; não invente. Leia antes.
- **Cidade/editora** devem seguir a capa/ficha (Vol. IV de “Caminhos” é Belém – PA /
  Editora IFPA, não Salvador/IFBA).
- **`modalCV2` em branco**: aguarde o `setarUrl` carregar (≈3 s) e confirme que a
  aba é a do menu logado, não a de outro site.
- **Uma coisa por vez**: salve um capítulo, confira, siga para o próximo.
