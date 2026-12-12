#!/usr/bin/env python3
"""Valida o XML contra o DTD 2004 (o que o Importar usa) e o XSD 2022 (opcional).

O export oficial do CNPq viola o DTD 2004 em 7 atributos que o próprio
importador aceita. Eles são baseline; qualquer outra violação derruba o arquivo
inteiro no passo 1. Este script separa as duas coisas e sai com código != 0
quando há violação nova.

Uso:
    python3 scripts/dtd_validate.py curriculo.xml --dtd LMPLCurriculo.dtd
    python3 scripts/dtd_validate.py minimo.xml --dtd LMPLCurriculo.dtd --json
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

import lattes  # noqa: E402

ATTR_RE = re.compile(r"No declaration for attribute ([\w:.-]+) of element ([\w:.-]+)")


def baseline_attributes() -> set[str]:
    data = lattes.load_json(
        lattes.assets_dir() / "dtd-baseline.json", {"attributes": []}
    )
    return set(data.get("attributes", []))


def classify(message: str, benign: set[str]) -> tuple[str, str | None, str | None]:
    """Retorna (kind, attribute, element); kind é 'benign' ou 'fatal'."""
    match = ATTR_RE.search(message)
    if match and match.group(1) in benign:
        return "benign", match.group(1), match.group(2)
    return "fatal", None, None


def validate_with_lxml(xml: Path, dtd: Path) -> list[str]:
    from lxml import etree  # type: ignore

    parser = etree.XMLParser(load_dtd=True, no_network=True, resolve_entities=False)
    document = etree.parse(str(xml), parser)
    validator = etree.DTD(str(dtd))
    validator.validate(document)
    return [entry.message for entry in validator.error_log]


def validate_with_xmllint(xml: Path, dtd: Path) -> list[str]:
    result = subprocess.run(
        ["xmllint", "--noout", "--dtdvalid", str(dtd), str(xml)],
        text=True,
        capture_output=True,
    )
    messages = []
    for line in result.stderr.splitlines():
        line = line.strip()
        if not line:
            continue
        if (
            "validity error" in line
            or "No declaration" in line
            or "failed to load external entity" in line
        ):
            messages.append(line)
    if result.returncode != 0 and not messages:
        messages.append(result.stderr.strip() or "xmllint falhou sem mensagem")
    return messages


def validate_xsd(xml: Path, xsd: Path) -> list[str]:
    try:
        from lxml import etree  # type: ignore
    except ImportError:
        result = subprocess.run(
            ["xmllint", "--noout", "--schema", str(xsd), str(xml)],
            text=True,
            capture_output=True,
        )
        return [line for line in result.stderr.splitlines() if line.strip()]

    schema = etree.XMLSchema(etree.parse(str(xsd)))
    document = etree.parse(str(xml))
    if schema.validate(document):
        return []
    return [entry.message for entry in schema.error_log]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path)
    parser.add_argument("--dtd", type=Path, help="LMPLCurriculo.DTD (o do Importar)")
    parser.add_argument("--xsd", type=Path, help="XSD 2022 (opcional)")
    parser.add_argument(
        "--no-baseline",
        action="store_true",
        help="trata os 7 atributos benignos como erro",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if not args.xml.exists():
        print(f"XML não encontrado: {args.xml}", file=sys.stderr)
        return 2

    benign = set() if args.no_baseline else baseline_attributes()
    report: dict[str, object] = {
        "xml": str(args.xml),
        "dtd": str(args.dtd) if args.dtd else None,
        "ok": True,
        "benign": [],
        "fatal": [],
        "xsd_errors": [],
    }

    if args.dtd:
        if not args.dtd.exists():
            print(f"DTD não encontrado: {args.dtd}", file=sys.stderr)
            return 2
        if shutil.which("xmllint") is None:
            try:
                import lxml  # noqa: F401
            except ImportError:
                print(
                    "Instale lxml (pip install lxml) ou xmllint para validar o DTD.",
                    file=sys.stderr,
                )
                return 2

        try:
            messages = validate_with_lxml(args.xml, args.dtd)
        except ImportError:
            messages = validate_with_xmllint(args.xml, args.dtd)

        for message in messages:
            kind, attribute, element = classify(message, benign)
            if kind == "benign":
                report["benign"].append(  # type: ignore[union-attr]
                    {"attribute": attribute, "element": element, "message": message}
                )
            else:
                report["fatal"].append(message)  # type: ignore[union-attr]

    if args.xsd:
        report["xsd_errors"] = validate_xsd(args.xml, args.xsd)

    report["ok"] = not report["fatal"] and not report["xsd_errors"]

    if args.json:
        lattes.print_json(report)
    else:
        print(f"XML: {args.xml}")
        if args.dtd:
            print(f"DTD: {args.dtd}")
            print(f"  benignas (baseline): {len(report['benign'])}")
            for entry in report["benign"]:  # type: ignore[union-attr]
                print(f"    - {entry['attribute']} em {entry['element']}")
            print(f"  fatais: {len(report['fatal'])}")
            for message in report["fatal"]:  # type: ignore[union-attr]
                print(f"    - {message}")
        if args.xsd:
            print(f"  erros de XSD: {len(report['xsd_errors'])}")
            for message in report["xsd_errors"]:  # type: ignore[union-attr]
                print(f"    - {message}")
        print("RESULTADO:", "OK" if report["ok"] else "RECUSADO PELO IMPORTADOR")
        print(
            "Lembrete: o importador usa o DTD 2004; o XSD 2022 é só conferência "
            "de formato."
        )

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
