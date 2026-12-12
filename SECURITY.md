# Segurança e privacidade

## Escopo

Esta skill opera o Currículo Lattes **na sessão já autenticada do usuário**,
dentro do Firefox, via `firefox-cli`. Ela não faz login, não lida com senha, não
contorna captcha/2FA e não envia dados para servidor externo.

## Dados pessoais

O XML exportado contém CPF, RG, data de nascimento, endereço, filiação,
telefones e títulos. Trate como dado pessoal (LGPD):

- não commite `curriculo.xml`, `editado.xml`, `CV_*.zip`, `.lattes-backup/` nem
  `catalog.json` (o `.gitignore` cobre esses nomes);
- o **arquivo mínimo de importação** é montado por allowlist: raiz +
  `NOME-COMPLETO`, `NOME-EM-CITACOES-BIBLIOGRAFICAS`, `NACIONALIDADE`,
  `PERMISSAO-DE-DIVULGACAO` + itens novos. CPF, RG, nascimento, endereço,
  filiação e documentos não são copiados;
- logs e planos gerados (`import-plan.*`, `expected.json`) contêm títulos e anos,
  não documentos.

## Sessão e credenciais

- Nenhum cookie, token ou senha é lido, impresso ou armazenado pela skill.
- Não copie cookies (`imp`, `imp2`) para curl: além de não autenticar (SSO
  Keycloak), isso expõe a sessão.
- A extensão `firefox-cli` e o native host rodam com privilégios do usuário;
  instale apenas da origem oficial e mantenha atualizados.

## Automação responsável

- Não raspe currículos de terceiros (captcha, termos do CNPq e LGPD).
- Não automatize cadastro de instituição, curso ou área do conhecimento sem
  decisão explícita do usuário — o registro é compartilhado.
- Respeite o ritmo da plataforma: uma solicitação de importação por vez, sem
  retry em loop.
- Toda importação exige aprovação humana do `import-plan.md`. A skill não
  confirma sozinha.

## Relato de vulnerabilidade

Abra uma issue privada ou contate o mantenedor pelo perfil do GitHub. Não
publique XML, prints com dados pessoais ou detalhes de sessão em issue pública.
