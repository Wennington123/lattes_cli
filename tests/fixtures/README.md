# Fixtures

XMLs sintéticos, sem dados reais. Servem para testar parsing, delta, arquivo
mínimo e ordenação sem tocar em currículo de ninguém.

- `original.xml`: 1 artigo, 1 trabalho em evento, 1 participação em evento e
  1 curso (ignorado pelo importador).
- `edited.xml`: artigo alterado (DOI), artigo novo, duplicata por título,
  trabalho removido e evento novo.

Os números e títulos são inventados. Se precisar de um caso real, **higienize**
antes de commitar (sem CPF, nome, instituição ou e-mail).
