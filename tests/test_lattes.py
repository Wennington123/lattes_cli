from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "lattes-cli"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(SKILL / "scripts" / "lib"))

import lattes  # noqa: E402


class LattesLibTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fixtures = ROOT / "tests" / "fixtures"
        cls.original = lattes.load_xml(cls.fixtures / "original.xml")
        cls.edited = lattes.load_xml(cls.fixtures / "edited.xml")

    def test_extract_items(self) -> None:
        original = lattes.extract_items(self.original)
        self.assertEqual(len(original), 3)
        self.assertEqual(
            [item["title"] for item in original],
            ["Um artigo antigo", "Trabalho antigo", "Evento antigo"],
        )
        self.assertEqual(original[0]["seq"], 1)
        self.assertEqual(original[0]["year"], 2020)

    def test_norm_title(self) -> None:
        self.assertEqual(
            lattes.norm_title("Um Artigo Antigo!"),
            lattes.norm_title("um artigo   antigo"),
        )
        self.assertEqual(lattes.norm_title("Ação e Educação"), "acao e educacao")

    def test_classify_delta(self) -> None:
        delta = lattes.classify_delta(self.original, self.edited)
        self.assertEqual(len(delta["new"]), 2)
        self.assertEqual(len(delta["modified"]), 1)
        self.assertEqual(len(delta["removed"]), 1)
        self.assertEqual(len(delta["duplicate"]), 1)
        self.assertEqual(len(delta["unchanged"]), 1)
        self.assertEqual(
            sorted(item["title"] for item in delta["new"]),
            ["Artigo novo", "Evento novo"],
        )

    def test_title_collision_across_years_is_duplicate(self) -> None:
        def cv(title: str, year: int, seq: int):
            root = lattes.ET.Element("CURRICULO-VITAE")
            pub = lattes.ET.SubElement(root, "PRODUCAO-BIBLIOGRAFICA")
            container = lattes.ET.SubElement(pub, "ARTIGOS-PUBLICADOS")
            item = lattes.ET.SubElement(
                container, "ARTIGO-PUBLICADO", {lattes.SEQUENCE_ATTR: str(seq)}
            )
            lattes.ET.SubElement(
                item,
                "DADOS-BASICOS-DO-ARTIGO",
                {"TITULO-DO-ARTIGO": title, "ANO-DO-ARTIGO": str(year)},
            )
            return root

        delta = lattes.classify_delta(cv("Mesmo título", 2020, 1), cv("Mesmo título", 2025, 2))
        self.assertEqual(len(delta["new"]), 0)
        self.assertEqual(len(delta["duplicate"]), 1)

    def test_minimal_keeps_nested_container(self) -> None:
        def cv(titles):
            root = lattes.ET.Element("CURRICULO-VITAE")
            section = lattes.ET.SubElement(root, "PRODUCAO-BIBLIOGRAFICA")
            wrapper = lattes.ET.SubElement(section, "LIVROS-E-CAPITULOS")
            container = lattes.ET.SubElement(wrapper, "CAPITULOS-DE-LIVROS-PUBLICADOS")
            for seq, title in titles:
                item = lattes.ET.SubElement(
                    container,
                    "CAPITULO-DE-LIVRO-PUBLICADO",
                    {lattes.SEQUENCE_ATTR: str(seq)},
                )
                lattes.ET.SubElement(
                    item,
                    "DADOS-BASICOS-DO-CAPITULO",
                    {"TITULO-DO-CAPITULO-DO-LIVRO": title, "ANO": "2026"},
                )
            return root

        original = cv([(1, "Existente")])
        edited = cv([(1, "Existente"), (2, "Novo")])
        delta = lattes.classify_delta(original, edited)
        minimal, assigned, _ = lattes.build_minimal_import(original, edited, delta["new"])
        self.assertEqual(assigned, 1)
        path = minimal.find("PRODUCAO-BIBLIOGRAFICA/LIVROS-E-CAPITULOS/CAPITULOS-DE-LIVROS-PUBLICADOS")
        self.assertIsNotNone(path)
        self.assertEqual(
            path.find("CAPITULO-DE-LIVRO-PUBLICADO").attrib[lattes.SEQUENCE_ATTR], "1"
        )

    def test_minimal_import(self) -> None:
        delta = lattes.classify_delta(self.original, self.edited)
        minimal, assigned, seq_by_id = lattes.build_minimal_import(
            self.original, self.edited, delta["new"]
        )
        self.assertEqual(assigned, 2)
        self.assertEqual(sorted(seq_by_id.values()), ["1", "2"])

        dados = minimal.find(lattes.DADOS_GERAIS)
        self.assertIsNotNone(dados)
        self.assertEqual(dados.attrib.get("NOME-COMPLETO"), "Pessoa Teste")
        self.assertEqual(dados.attrib.get("SEXO"), "M")
        self.assertNotIn("CPF", dados.attrib)
        self.assertNotIn("ORCID-ID", dados.attrib)
        self.assertIsNone(dados.find("ENDERECO"))

        containers = [node.tag for node in minimal.iter()]
        self.assertNotIn("TRABALHOS-EM-EVENTOS", containers)
        self.assertNotIn("FORMACAO-COMPLEMENTAR", containers)
        self.assertEqual(containers.count("ARTIGO-PUBLICADO"), 1)
        self.assertEqual(containers.count("PARTICIPACAO-EM-CONGRESSO"), 1)

        rendered = lattes.xml_bytes(minimal).decode("iso-8859-1")
        self.assertIn("xsi:schemaLocation", rendered)
        self.assertNotIn("ns0:", rendered)

    def test_roundtrip_iso8859(self) -> None:
        original = lattes.load_xml(self.fixtures / "original.xml")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "out.xml"
            lattes.write_xml(original, path)
            self.assertTrue(lattes.is_iso8859(path))
            self.assertEqual(len(lattes.extract_items(lattes.load_xml(path))), 3)

        root = lattes.ET.Element("CURRICULO-VITAE")
        latte = lattes.ET.SubElement(root, "DADOS-GERAIS", {"NOME-COMPLETO": "Ação"})
        raw = lattes.xml_bytes(root)
        self.assertIn(b"\xe7", raw)  # ç em ISO-8859-1
        self.assertEqual(lattes.load_xml_bytes(raw).find("DADOS-GERAIS").attrib["NOME-COMPLETO"], "Ação")


if __name__ == "__main__":
    unittest.main()
