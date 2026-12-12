#!/usr/bin/env python3
"""Analisa o delta entre o export e o XML editado e monta o lote de importação.

O Importar do Lattes **só adiciona** produções. Item já existente fica vermelho
e bloqueia a solicitação; item removido no XML não é removido na plataforma.
Por isso este script separa:

    novos      -> vão para o arquivo mínimo
    iguais     -> ficam de fora
    alterados  -> NÃO são importáveis; precisam de formulário
    removidos  -> NÃO são removidos; confira se foi engano
    duplicados -> ficariam vermelhos; ficam de fora

Uso:
    python3 scripts/plan_import.py --original export.xml --edited editado.xml
    python3 scripts/plan_import.py ... --dtd LMPLCurriculo.dtd --strict
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

import lattes  # noqa: E402

DISPLAY_COLUMNS = ("section", "container", "title", "year", "seq")


def dedupe_new(items: list[dict]) -> tuple[list[dict], list[dict]]:
    """Remove repetidos dentro do próprio lote (mesmo título/ano ou mesmo hash)."""
    seen: dict[str, dict] = {}
    kept: list[dict] = []
    duplicates: list[dict] = []
    for item in items:
        if item["title"]:
            key = lattes.norm_title(item["title"])
        else:
            key = item["signature"] or f"digest:{item['digest']}"
        if key in seen:
            item["duplicate_of"] = lattes.item_summary(seen[key])
            duplicates.append(item)
        else:
            seen[key] = item
            kept.append(item)
    return kept, duplicates


def rows_for(items: list[dict]) -> list[list[str]]:
    rows = []
    for item in items:
        rows.append(
            [
                item["section"],
                item["container"],
                item["title"] or "(sem título)",
                str(item["year"] or ""),
                str(item["seq"] or ""),
            ]
        )
    return rows


def markdown_plan(
    original_path: Path,
    edited_path: Path,
    delta: dict[str, list[dict]],
    minimal_items: list[dict],
    assigned: int,
    dtd_report: dict | None,
    warnings: list[str],
    original_count: int,
) -> str:
    lines: list[str] = []
    lines.append(f"# Plano de importação — {dt.date.today().isoformat()}")
    lines.append("")
    lines.append(f"- Export: `{original_path}`")
    lines.append(f"- Editado: `{edited_path}`")
    lines.append(f"- Itens no export: **{original_count}**")
    lines.append(f"- Itens no lote: **{len(minimal_items)}**")
    lines.append("")

    lines.append("## Vai subir")
    lines.append("")
    if minimal_items:
        lines.append("| Seção | Contêiner | Título | Ano | Seq |")
        lines.append("| --- | --- | --- | --- | --- |")
        for item in minimal_items:
            title = (item["title"] or "(sem título)").replace("|", "\\|")
            lines.append(
                f"| {item['section']} | {item['container']} | {title} | "
                f"{item['year'] or ''} | {item.get('planned_seq') or item['seq'] or ''} |"
            )
    else:
        lines.append("_Nenhum item novo._")
    lines.append("")

    def section(title: str, items: list[dict], note: str) -> None:
        lines.append(f"## {title} ({len(items)})")
        lines.append("")
        lines.append(note)
        lines.append("")
        for item in items:
            lines.append(
                f"- `{item['container']}` — {item['title'] or '(sem título)'} "
                f"({item['year'] or 's/ ano'})"
            )
        if items:
            lines.append("")

    section(
        "Alterados",
        delta["modified"],
        "A importação **não atualiza** item existente (ele fica vermelho). "
        "Esses itens precisam ser corrigidos no formulário da plataforma.",
    )
    section(
        "Removidos no XML",
        delta["removed"],
        "A importação **não remove** itens da plataforma. Se a remoção não foi "
        "intencional, restaure o item antes de continuar.",
    )
    section(
        "Duplicados",
        delta["duplicate"],
        "Já existem no export (ou repetem dentro do lote). Ficariam vermelhos "
        "no passo 3; foram deixados de fora.",
    )

    lines.append("## Checagens automáticas")
    lines.append("")
    if dtd_report:
        status = "OK" if dtd_report.get("ok") else "RECUSADO"
        lines.append(
            f"- DTD: **{status}** — {len(dtd_report.get('benign', []))} benignas, "
            f"{len(dtd_report.get('fatal', []))} fatais"
        )
        for message in dtd_report.get("fatal", []):
            lines.append(f"  - {message}")
    else:
        lines.append("- DTD: não validado (passe `--dtd LMPLCurriculo.DTD`)")
    lines.append(f"- Sequências novas atribuídas: {assigned}")
    for warning in warnings:
        lines.append(f"- ATENÇÃO: {warning}")
    lines.append("")

    lines.append("## Aprovação humana (obrigatória)")
    lines.append("")
    lines.append("- [ ] Conferi títulos, anos e instituições do lote")
    lines.append("- [ ] Conferi que nenhum item existente foi alterado")
    lines.append("- [ ] Sei que o Importar só adiciona e que o resultado será conferido na lista")
    lines.append("")
    return "\n".join(lines)


def run_dtd(xml: Path, dtd: Path) -> dict | None:
    script = Path(__file__).resolve().parent / "dtd_validate.py"
    result = subprocess.run(
        [sys.executable, str(script), str(xml), "--dtd", str(dtd), "--json"],
        text=True,
        capture_output=True,
    )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return {"ok": False, "benign": [], "fatal": [result.stderr.strip() or "falha"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, required=True, help="export do Lattes")
    parser.add_argument("--edited", type=Path, required=True, help="XML depois da edição")
    parser.add_argument("--out-dir", type=Path, default=Path("."))
    parser.add_argument("--minimal", type=Path, help="caminho do XML mínimo")
    parser.add_argument("--dtd", type=Path, help="valida o XML mínimo contra o DTD 2004")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="sai com 2 quando há alterados/removidos/duplicados",
    )
    parser.add_argument("--no-write", action="store_true", help="só analisa, não grava")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    original = lattes.load_xml(args.original)
    edited = lattes.load_xml(args.edited)
    original_count = len(lattes.extract_items(original))
    delta = lattes.classify_delta(original, edited)

    new_items, repeated = dedupe_new(delta["new"])
    delta["duplicate"].extend(repeated)

    minimal, assigned, seq_by_id = lattes.build_minimal_import(original, edited, new_items)

    for item in new_items:
        item["planned_seq"] = seq_by_id.get(id(item["element"]))

    warnings: list[str] = []
    missing_dados = [
        key
        for key in ("NACIONALIDADE", "PERMISSAO-DE-DIVULGACAO", "SEXO")
        if minimal.find(lattes.DADOS_GERAIS) is not None
        and key not in minimal.find(lattes.DADOS_GERAIS).attrib  # type: ignore[union-attr]
    ]
    if missing_dados:
        warnings.append(
            "DADOS-GERAIS mínimo sem " + ", ".join(missing_dados) + " — o XSD exige."
        )
    untitled = [item for item in new_items if not item["title"]]
    if untitled:
        warnings.append(
            f"{len(untitled)} item(ns) sem título: não é possível deduplicar por título."
        )
    if delta["modified"]:
        warnings.append(
            f"{len(delta['modified'])} item(ns) existente(s) alterado(s): a importação "
            "não atualiza; use o formulário."
        )
    if delta["removed"]:
        warnings.append(
            f"{len(delta['removed'])} item(ns) desapareceram do XML: a importação "
            "não remove nada da plataforma."
        )

    dtd_report = None
    if args.dtd:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        minimal_path = args.minimal or args.out_dir / "import-minimal.xml"
        lattes.write_xml(minimal, minimal_path, indent=True)
        dtd_report = run_dtd(minimal_path, args.dtd)
        if dtd_report and not dtd_report.get("ok"):
            warnings.append("DTD recusou o arquivo mínimo — veja as mensagens fatais.")

    summary = {
        "original": str(args.original),
        "edited": str(args.edited),
        "counts": {
            key: len(value)
            for key, value in delta.items()
        },
        "batch": len(new_items),
        "assigned_sequences": assigned,
        "dtd": dtd_report,
        "warnings": warnings,
        "new": [lattes.item_summary(item) | {"planned_seq": item.get("planned_seq")} for item in new_items],
        "modified": [lattes.item_summary(item) for item in delta["modified"]],
        "removed": [lattes.item_summary(item) for item in delta["removed"]],
        "duplicates": [lattes.item_summary(item) for item in delta["duplicate"]],
        "minimal": str(args.minimal or args.out_dir / "import-minimal.xml"),
    }

    if not args.no_write:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        minimal_path = args.minimal or args.out_dir / "import-minimal.xml"
        lattes.write_xml(minimal, minimal_path, indent=True)
        lattes.dump_json(args.out_dir / "import-plan.json", summary)
        (args.out_dir / "import-plan.md").write_text(
            markdown_plan(
                args.original,
                args.edited,
                delta,
                new_items,
                assigned,
                dtd_report,
                warnings,
                original_count,
            ),
            encoding="utf-8",
        )
        expected = {
            "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
            "items": [
                {
                    "container": item["container"],
                    "tag": item["tag"],
                    "title": item["title"],
                    "norm": lattes.norm_title(item["title"]),
                    "year": item["year"],
                }
                for item in new_items
                if item["title"]
            ],
        }
        lattes.dump_json(args.out_dir / "expected.json", expected)

    if args.json:
        lattes.print_json(summary)
    else:
        print(f"Export: {args.original} ({len(lattes.extract_items(original))} itens)")
        print(f"Editado: {args.edited} ({len(lattes.extract_items(edited))} itens)")
        print(f"Lote de importação: {len(new_items)} item(ns)")
        for key, items in delta.items():
            print(f"  {key}: {len(items)}")
        if dtd_report:
            print(
                "DTD:",
                "OK" if dtd_report.get("ok") else "RECUSADO",
                f"({len(dtd_report.get('benign', []))} benignas, "
                f"{len(dtd_report.get('fatal', []))} fatais)",
            )
        for warning in warnings:
            print(f"  ATENÇÃO: {warning}")
        if not args.no_write:
            print(f"Plano: {args.out_dir / 'import-plan.md'}")
            print(f"XML mínimo: {args.minimal or args.out_dir / 'import-minimal.xml'}")
            print(f"Esperado: {args.out_dir / 'expected.json'}")

    if dtd_report and not dtd_report.get("ok"):
        return 3
    if args.strict and (delta["modified"] or delta["removed"] or delta["duplicate"]):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
