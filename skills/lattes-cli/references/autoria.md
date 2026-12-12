# Autoria: checklist por tipo de item

Use quando o item **não existe** no export e vai ser criado (XML ou formulário).
O importador valida estrutura, não semântica: campo errado entra e só aparece
depois, na avaliação ou na busca. Confirme nomes de campo no formulário atual —
o Lattes muda detalhes sem avisar.

## Princípios

1. **Um item = uma produção.** Não junte artigo e apresentação no mesmo
   registro; não use "Outras produções" como gaveta.
2. **Título exato e estável.** É a chave do dedupe e do marcador vermelho.
   Corrija acento/pontuação antes de importar.
3. **Ano de publicação ≠ ano do evento.** Use o ano que a plataforma pede no
   campo (`ANO-DO-ARTIGO`, `ANO-DO-TRABALHO`, `ANO`).
4. **Autores na ordem do documento**, com o próprio nome como está no
   `DADOS-GERAIS`.
5. **DOI/ISSN quando existir** — melhora dedupe e evita duplicata com variação.
6. **Idioma**: título no idioma original; tradução só se o formulário pedir.

## Onde cada tipo vai

| Tipo | Seção / contêiner | Campos que costumam faltar |
| --- | --- | --- |
| Artigo publicado | `PRODUCAO-BIBLIOGRAFICA` › `ARTIGOS-PUBLICADOS` | periódico, ISSN, volume, páginas, DOI |
| Livro organizado | `LIVROS-E-CAPITULOS` › `LIVRO-PUBLICADO-OU-ORGANIZADO` | editora, ISBN, cidade, organizadores |
| Capítulo | `LIVROS-E-CAPITULOS` › `CAPITULO-DE-LIVRO-PUBLICADO` | título do livro, ISBN, páginas, organizadores |
| Trabalho em anais | `TRABALHOS-EM-EVENTOS` › `TRABALHO-EM-EVENTOS` | evento, cidade, páginas, DOI |
| Participação em evento | `DADOS-COMPLEMENTARES` › `PARTICIPACAO-EM-EVENTOS-CONGRESSOS` | tipo, título, ano, cidade, participante |
| Banca | `DADOS-COMPLEMENTARES` › `PARTICIPACAO-EM-BANCA-*` | candidato, título do trabalho, instituição, ano |
| Orientação concluída | `DADOS-COMPLEMENTARES` › `ORIENTACOES-CONCLUIDAS` | orientado, título, instituição, ano |
| Software/produto | `PRODUCAO-TECNICA` › `SOFTWARE`/`PRODUTO-TECNOLOGICO` | finalidade, plataforma, disponibilidade |
| Curso de curta duração | `DADOS-COMPLEMENTARES` › `FORMACAO-COMPLEMENTAR` | instituição (código), curso (código), carga, status |
| Vínculo | `ATUACAO-PROFISSIONAL` › `VINCULOS` | enquadramento, período, carga |
| Projeto | `PARTICIPACAO-EM-PROJETO` › `PROJETO-DE-PESQUISA` | natureza, período, financiador |

## Checklist por tipo

### Artigo

- [ ] título idêntico ao PDF
- [ ] periódico, ISSN, volume, número, páginas
- [ ] DOI (se houver)
- [ ] ano de publicação
- [ ] autores na ordem, com afiliação quando pedido
- [ ] não é resumo em anais nem capítulo

### Livro / capítulo

- [ ] ISBN e editora
- [ ] cidade e ano
- [ ] organizadores (livro) / autores do capítulo
- [ ] páginas inicial–final
- [ ] título do livro no campo do livro, não no título do capítulo

### Trabalho em evento

- [ ] nome do evento, ano e cidade
- [ ] título do trabalho (não o nome do evento)
- [ ] natureza do evento (congresso, simpósio, oficina…)
- [ ] páginas/DOI dos anais, se houver
- [ ] distinto de "participação em evento" (ouvinte/apresentação)

### Participação em evento

- [ ] tipo (congresso, feira, seminário…)
- [ ] título da participação/apresentação
- [ ] ano, cidade, país
- [ ] **o próprio nome em `PARTICIPANTE-DE-EVENTOS-CONGRESSOS`**
- [ ] `TIPO-PARTICIPACAO` coerente (ouvinte, apresentação oral, pôster)

### Banca

- [ ] tipo (mestrado, doutorado, qualificação, graduação)
- [ ] candidato e título do trabalho
- [ ] instituição e programa
- [ ] ano e papel (presidente, membro)

### Orientação

- [ ] orientado, título, nível, instituição, ano
- [ ] concluída x em andamento (listas diferentes)
- [ ] bolsa/financiador, se houver

### Software / produto / processo

- [ ] nome e finalidade
- [ ] plataforma/ambiente
- [ ] disponibilidade (aberto, restrito, registro)
- [ ] autores
- [ ] não duplicar como "outra produção técnica"

### Curso / formação complementar

- [ ] nível correto (curta duração, extensão, MBA, outros)
- [ ] instituição pelo **código** do registro
- [ ] curso pelo **código** (ou cadastro manual)
- [ ] carga horária e status (concluído/andamento/incompleto)
- [ ] ano de início/fim

### Vínculo

- [ ] instituição correta
- [ ] enquadramento obrigatório (Monitor, Estagiário, Pesquisador…)
- [ ] período e status (atual/anterior)
- [ ] carga horária e regime
- [ ] detalhe em `f_outras_inf` sem estourar o Oracle

### Projeto

- [ ] nome, natureza (`PESQUISA`/`EXTENSAO`/`DESENVOLVIMENTO`/`OUTRA` — nunca
      `ENSINO`)
- [ ] período, financiador, valor (se público)
- [ ] participantes
- [ ] PIBID/PIBIC como extensão/pesquisa, conforme o caso

## Depois de criar

1. `dtd_validate.py` (XML) ou conferir a mensagem do formulário
2. `dedupe.py` contra o export atualizado
3. `plan_import.py` para ver se entrou como novo e não como alteração
4. conferir na LISTA da seção
