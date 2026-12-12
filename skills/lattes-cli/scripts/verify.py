#!/usr/bin/env python3
"""Confere o resultado da importação contra o que o plano esperava.

O Importar pode responder "sucesso" e não inserir o item. A única prova é a
LISTA da seção. Rode `emit_js.py verify`, cole a saída em actual.json e compare:

    python3 scripts/verify.py --expected expected.json --actual actual.json

Aceita a saída do 40-scrape-list.js, do 30-scrape.js ou uma lista simples de
títulos. Casa por título normalizado (contido no texto da linha) e, se preciso,
por similaridade.
"""

from __future__ import annotations

import argparse
import difflib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

import lattes  # noqa: E402


def actual_texts(data) -> list[str]:
    if isinstance(data, list):
        rows = data
    elif isinstance(data, dict):
        rows = data.get("rows") or data.get("items") or data.get("documents") or []
    else:
        return []

    texts: list[str] = []
    for row in rows:
        if isinstance(row, str):
            texts.append(row)
        elif isinstance(row, dict):
            value = (
                row.get("text")
                or row.get("title")
                or row.get("titulo")
                or row.get("name")
            )
            if value:
                texts.append(str(value))
    return texts


def matches(norm: str, texts: list[str], threshold: float) -> bool:
    for text in texts:
        if norm and norm in lattes.norm_title(text):
            return True
    for text in texts:
        score = difflib.SequenceMatcher(None, norm, lattes.norm_title(text)).ratio()
        if score >= threshold:
            return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", type=Path, required=True)
    parser.add_argument("--actual", type=Path, nargs="+", required=True)
    parser.add_argument("--threshold", type=float, default=0.9)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    expected = lattes.load_json(args.expected, default={}).get("items", [])
    texts: list[str] = []
    for path in args.actual:
        texts.extend(actual_texts(lattes.load_json(path, default=[])))

    if not texts:
        print(
            "Nenhum texto encontrado no(s) actual(s). Rode o scrape na lista da seção.",
            file=sys.stderr,
        )
        return 2

    found = []
    missing = []
    for item in expected:
        norm = item.get("norm") or lattes.norm_title(item.get("title"))
        if matches(norm, texts, args.threshold):
            found.append(item)
        else:
            missing.append(item)

    report = {
        "expected": len(expected),
        "actual_lines": len(texts),
        "found": len(found),
        "missing": [
            {"title": item.get("title"), "container": item.get("container")} for item in missing
        ],
    }

    if args.json:
        lattes.print_json(report)
    else:
        print(f"Esperados: {len(expected)}  |  encontrados: {len(found)}  |  faltando: {len(missing)}")
        for item in missing:
            print(f"  FALTA: {item.get('container')} — {item.get('title')}")
        if missing:
            print(
                "\nReenvie só os faltantes (a importação é flaky) ou cadastre pelo "
                "formulário se o título colidir com outro item."
            )
        else:
            print("Todos os itens do lote apareceram na lista.")

    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
