#!/usr/bin/env python3
"""Procura títulos que já existem no export antes de montar o lote.

O passo 3 do Importar marca como vermelho o item cujo **título** casa com algo
já cadastrado — inclusive outro tipo de produção (um resumo x uma participação
em evento). Vermelho bloqueia a solicitação inteira. Este script aplica a mesma
ideia localmente, com normalização de acento/pontuação e uma segunda camada
difusa para pegar variações.

Uso:
    python3 scripts/dedupe.py --export curriculo.xml --candidates catalog.json
    python3 scripts/dedupe.py --export curriculo.xml --candidates-xml editado.xml
"""

from __future__ import annotations

import argparse
import difflib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

import lattes  # noqa: E402


def candidate_titles(path: Path) -> list[str]:
    data = lattes.load_json(path, default=[])
    titles: list[str] = []
    for entry in data if isinstance(data, list) else data.get("documents", []):
        if isinstance(entry, str):
            titles.append(entry)
            continue
        title = entry.get("title") or entry.get("titulo")
        if not title:
            candidates = entry.get("title_candidates") or []
            title = candidates[0] if candidates else None
        if title:
            titles.append(lattes.clean_text(title))
    return titles


def tokens(value: str) -> set[str]:
    return {token for token in value.split() if len(token) > 2}


def matches(
    title: str,
    existing: list[dict],
    threshold: float,
) -> list[dict]:
    normalized = lattes.norm_title(title)
    if not normalized:
        return []
    results: list[dict] = []
    for item in existing:
        norm = lattes.norm_title(item["title"])
        if not norm:
            continue
        if norm == normalized:
            results.append({"kind": "blocked", "score": 1.0, "item": item})
            continue
        score = difflib.SequenceMatcher(None, normalized, norm).ratio()
        if score >= threshold:
            results.append({"kind": "review", "score": round(score, 3), "item": item})
            continue
        left, right = tokens(normalized), tokens(norm)
        if len(left) >= 4 and len(right) >= 4:
            overlap = len(left & right) / min(len(left), len(right))
            if overlap >= 0.9:
                results.append(
                    {"kind": "review", "score": round(overlap, 3), "item": item}
                )
    results.sort(key=lambda entry: entry["score"], reverse=True)
    return results[:5]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--candidates", type=Path, help="JSON do catalog.py ou lista de títulos")
    source.add_argument("--candidates-xml", type=Path, help="XML editado com os itens novos")
    parser.add_argument("--threshold", type=float, default=0.92)
    parser.add_argument("--fail-on-review", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    export = lattes.load_xml(args.export)
    existing = [item for item in lattes.extract_items(export) if item["title"]]

    if args.candidates:
        titles = candidate_titles(args.candidates)
    else:
        titles = [
            item["title"]
            for item in lattes.extract_items(lattes.load_xml(args.candidates_xml))
            if item["title"]
        ]

    report = []
    blocked = review = 0
    for title in titles:
        hits = matches(title, existing, args.threshold)
        if any(hit["kind"] == "blocked" for hit in hits):
            blocked += 1
        elif hits:
            review += 1
        report.append(
            {
                "title": title,
                "norm": lattes.norm_title(title),
                "status": "blocked" if any(h["kind"] == "blocked" for h in hits) else ("review" if hits else "free"),
                "matches": [
                    {
                        "kind": hit["kind"],
                        "score": hit["score"],
                        "title": hit["item"]["title"],
                        "container": hit["item"]["container"],
                        "year": hit["item"]["year"],
                    }
                    for hit in hits
                ],
            }
        )

    summary = {
        "export": str(args.export),
        "candidates": len(titles),
        "blocked": blocked,
        "review": review,
        "free": len(titles) - blocked - review,
        "items": report,
    }

    if args.json:
        lattes.print_json(summary)
    else:
        print(f"Candidatos: {len(titles)}  |  bloqueados: {blocked}  |  revisar: {review}  |  livres: {len(titles) - blocked - review}")
        for entry in report:
            label = {"blocked": "BLOQUEADO", "review": "REVISAR", "free": "livre"}[entry["status"]]
            print(f"\n[{label}] {entry['title']}")
            for hit in entry["matches"][:3]:
                print(
                    f"    {hit['score']:.2f}  {hit['container']}  "
                    f"{hit['year'] or 's/ano'}  {hit['title']}"
                )

    if blocked:
        return 2
    if args.fail_on_review and review:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
