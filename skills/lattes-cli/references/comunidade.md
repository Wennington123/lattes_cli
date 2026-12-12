# Comunidade: o que existe e o que compor

Levantamento em dez/2026. A ideia não é competir com estas ferramentas: é
compor com elas e deixar para esta skill só o que ninguém mais faz — a sessão
real do Firefox, o arquivo mínimo de importação e a verificação na lista.

## Ferramentas de Lattes

| Projeto | O que faz | Como compor |
| --- | --- | --- |
| [`paladini/lattes-toolkit`](https://github.com/paladini/lattes-toolkit) | lê/edita o XML tipado, CLI, backup, allowlist | **dependência principal** da edição. Publica a skill `.cursor/skills/lattes-curriculum-edit/` com `fields.md`/`examples.md` — use como mapa de campos em vez de duplicar. |
| [`rlueder/lattes-editor`](https://github.com/rlueder/lattes-editor) | editor local + conector de importação | referência do **arquivo mínimo** (PR #73) e das tentativas de automatizar os passos 1–2. |
| [`rafatieppo/lucylattes`](https://github.com/rafatieppo/lucylattes) | extração/compilação de dados de currículos | use para **analisar** currículos (inclusive de terceiros); não para editar. |
| [`unifesp/prodmais`](https://github.com/unifesp/prodmais) | busca na produção científica a partir do Lattes | leitura/indexação; fora do fluxo de atualização. |
| [`mpds/lattes2pdf`](https://github.com/mpds/lattes2pdf), [`philkleer/curriculo-acad`](https://github.com/philkleer/curriculo-acad), [`gfsReboucas/Lattes2LaTeX`](https://github.com/gfsReboucas/Lattes2LaTeX), [`dcguim/lattes2bibtex`](https://github.com/dcguim/lattes2bibtex) | exportar para PDF/Typst/LaTeX/BibTeX | **depois** de atualizar: gere a versão de leitura com eles. |
| [`cecil-ia-labs/lattes2orcid`](https://github.com/cecil-ia-labs/lattes2orcid) | BibTeX do Lattes para ORCID | espelhar produção no ORCID; não substitui o Lattes. |
| [`FabricadeSoftwareUNIVILLE/ExtratorLattesCNPq`](https://github.com/FabricadeSoftwareUNIVILLE/ExtratorLattesCNPq), [`gustavorabello/pyLattes`](https://github.com/gustavorabello/pyLattes) | extratores/parsers (C#, Python) | referência de parsing e de campos; não precisam entrar no fluxo. |

## Skills vizinhas (skills.sh)

| Skill | Instalações (dez/2026) | Relação |
| --- | --- | --- |
| `devalissu/pesquisador-br-skill` | ~25 | pesquisa acadêmica BR (ABNT, Qualis, SciELO); cita Lattes, mas não edita. |
| `paramchoudhary/resumeskills/academic-cv-builder` | ~12k | CV acadêmico em documento; não mexe no Lattes. |
| `fittings-sh/fittings-orcid-researcher-profile` | ~16 | perfil ORCID. |
| `vercel-labs/agent-browser` | ~1,9M | referência de skill de navegador: sessão isolada, `--json`, `allowed-tools`, evals de seleção. |

O nicho "Lattes" tem pouquíssimas skills e nenhuma cobre o ciclo completo com
sessão real + importação verificada. É janela de oportunidade, não de
duplicação.

## O que vale copiar de cada padrão

- **`pesquisador-br-skill`**: layout `skills/<nome>/`, `agents/`, `scripts/`,
  `docs/`, `CHANGELOG`, CI e `.claude-plugin/marketplace.json`.
- **`manoagois/curriculo-skill`**: critérios "**Pronto quando**" em cada etapa e
  script determinístico (`gerar.js`) em vez de instrução solta.
- **`agent-browser`**: `allowed-tools` no frontmatter, sessão própria, saída
  `--json`, `evals/cases` com prompts e rubrica.
- **`lattes-toolkit`**: allowlist de paths para agente e backup automático.

## Fronteiras (o que esta skill não faz)

- Não raspa currículo de terceiros (captcha, LGPD, termos do CNPq).
- Não gera PDF/BibTeX/LaTeX — componha com `lattes2pdf`/`lattes2bibtex`.
- Não substitui o ORCID nem o Crossref.
- Não automatiza cadastro de instituição/curso/área (decisão do usuário).
- Não contorna captcha, 2FA ou SSO.

## Como contribuir de volta

Achou um comportamento novo da plataforma? Registre em
`references/limitacoes.md` com **data + reprodução + recuperação** e atualize
`metadata.last-verified` no `SKILL.md`. É o que mantém a skill útil depois que o
CNPq muda a tela.
