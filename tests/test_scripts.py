from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "lattes-cli"
SCRIPTS = SKILL / "scripts"
FIXTURES = ROOT / "tests" / "fixtures"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "lib"))

import dtd_validate  # noqa: E402
import lattes  # noqa: E402


def run(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        text=True,
        capture_output=True,
    )


class ScriptsTest(unittest.TestCase):
    def test_plan_import(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            result = run(
                "plan_import.py",
                "--original",
                str(FIXTURES / "original.xml"),
                "--edited",
                str(FIXTURES / "edited.xml"),
                "--out-dir",
                str(out),
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertTrue((out / "import-minimal.xml").exists())
            self.assertTrue((out / "import-plan.md").exists())
            plan = json.loads((out / "import-plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["counts"]["new"], 2)
            self.assertEqual(plan["counts"]["modified"], 1)
            self.assertEqual(plan["counts"]["removed"], 1)
            expected = json.loads((out / "expected.json").read_text(encoding="utf-8"))
            self.assertEqual(len(expected["items"]), 2)

    def test_plan_strict_exit_code(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            result = run(
                "plan_import.py",
                "--original",
                str(FIXTURES / "original.xml"),
                "--edited",
                str(FIXTURES / "edited.xml"),
                "--out-dir",
                folder,
                "--strict",
            )
            self.assertEqual(result.returncode, 2)

    def test_assign_new(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            edited = Path(folder) / "edited.xml"
            shutil.copy(FIXTURES / "edited.xml", edited)
            result = run(
                "edit_xml.py",
                "assign-new",
                "--original",
                str(FIXTURES / "original.xml"),
                "--edited",
                str(edited),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            titles = {
                item["title"]: item["seq"]
                for item in lattes.extract_items(lattes.load_xml(edited))
            }
            self.assertEqual(titles["Artigo novo"], 7)
            self.assertEqual(titles["Evento novo"], 8)

    def test_check_order(self) -> None:
        result = run(
            "edit_xml.py",
            "check-order",
            "--xml",
            str(FIXTURES / "original.xml"),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_dedupe_blocks_normalized_title(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            candidates = Path(folder) / "candidates.json"
            candidates.write_text(
                json.dumps(
                    [
                        {"title": "UM ARTIGO ANTIGO"},
                        {"title": "Título inédito sobre grafos"},
                    ]
                ),
                encoding="utf-8",
            )
            result = run(
                "dedupe.py",
                "--export",
                str(FIXTURES / "original.xml"),
                "--candidates",
                str(candidates),
            )
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertIn("BLOQUEADO", result.stdout)
            self.assertIn("livre", result.stdout)

    def test_verify_ok_and_missing(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            expected = Path(folder) / "expected.json"
            expected.write_text(
                json.dumps(
                    {
                        "items": [
                            {"title": "Artigo novo", "norm": "artigo novo", "container": "ARTIGOS-PUBLICADOS"}
                        ]
                    }
                ),
                encoding="utf-8",
            )
            actual = Path(folder) / "actual.json"
            actual.write_text(
                json.dumps({"rows": [{"text": "Artigo novo - 2026 - Revista X"}]}),
                encoding="utf-8",
            )
            result = run(
                "verify.py",
                "--expected",
                str(expected),
                "--actual",
                str(actual),
            )
            self.assertEqual(result.returncode, 0, result.stdout)

            actual.write_text(json.dumps({"rows": [{"text": "Outra coisa"}]}), encoding="utf-8")
            result = run(
                "verify.py",
                "--expected",
                str(expected),
                "--actual",
                str(actual),
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("FALTA", result.stdout)

    def test_emit_js_upload_chunks(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "js"
            result = run(
                "emit_js.py",
                "upload",
                "--xml",
                str(FIXTURES / "edited.xml"),
                "--out",
                str(out),
                "--chunk-size",
                "200",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            files = sorted(out.glob("10-upload-*.js"))
            self.assertGreater(len(files), 2)
            self.assertIn("__LATTES_GZ", (out / "10-upload-000.js").read_text(encoding="utf-8"))

    def test_validate_skill_frontmatter(self) -> None:
        result = run("validate_skill.py", str(SKILL))
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_dtd_classify(self) -> None:
        benign = dtd_validate.baseline_attributes()
        self.assertEqual(len(benign), 7)
        message = "No declaration for attribute ORCID-ID of element DADOS-GERAIS"
        self.assertEqual(dtd_validate.classify(message, benign)[0], "benign")
        fatal = "Element 'X': This element is not expected."
        self.assertEqual(dtd_validate.classify(fatal, benign)[0], "fatal")

    def test_dtd_integration(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            folder_path = Path(folder)
            (folder_path / "mini.dtd").write_text(
                "<!ELEMENT CURRICULO-VITAE (DADOS-GERAIS)>\n"
                "<!ELEMENT DADOS-GERAIS EMPTY>\n"
                "<!ATTLIST DADOS-GERAIS NOME-COMPLETO CDATA #IMPLIED>\n",
                encoding="utf-8",
            )
            xml = folder_path / "mini.xml"
            xml.write_text(
                '<?xml version="1.0" encoding="ISO-8859-1"?>\n'
                '<CURRICULO-VITAE><DADOS-GERAIS NOME-COMPLETO="X" ORCID-ID="1"/>'
                "</CURRICULO-VITAE>",
                encoding="utf-8",
            )
            result = run(
                "dtd_validate.py",
                str(xml),
                "--dtd",
                str(folder_path / "mini.dtd"),
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("benignas (baseline): 1", result.stdout)

            xml.write_text(
                '<?xml version="1.0" encoding="ISO-8859-1"?>\n'
                '<CURRICULO-VITAE><DADOS-GERAIS NOME-COMPLETO="X" INVENTADO="1"/>'
                "</CURRICULO-VITAE>",
                encoding="utf-8",
            )
            result = run(
                "dtd_validate.py",
                str(xml),
                "--dtd",
                str(folder_path / "mini.dtd"),
            )
            self.assertEqual(result.returncode, 1)


class CatalogHeuristicsTest(unittest.TestCase):
    def test_extract_fields(self) -> None:
        import catalog

        text = (
            "CERTIFICADO\n"
            "Certificamos que Pessoa Teste concluiu o curso de Extensão em Grafos, "
            "com carga horária de 40 horas, em 12/03/2024.\n"
            "Universidade Federal de Teste\n"
        )
        titles = catalog.guess_title_candidates(text)
        self.assertTrue(any("Grafos" in title for title in titles))
        self.assertEqual(catalog.guess_year(text), 2024)
        self.assertEqual(catalog.guess_hours(text), 40)
        self.assertEqual(catalog.guess_kind(text), "extensao")
        self.assertIn("Universidade", catalog.guess_institution(text) or "")


if __name__ == "__main__":
    unittest.main()
