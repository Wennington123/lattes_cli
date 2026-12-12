#!/usr/bin/env python3
"""Operações estruturais no XML que o toolkit não cobre bem.

    assign-new    numera só os itens novos, contíguos, acima do maior número
    insert        insere um fragmento no contêiner certo (fim)
    check-order   confere a ordem dos contêineres exigida pelo DTD
    fix-encoding  regrava em ISO-8859-1 com xmlcharrefreplace

Toda escrita faz backup em .lattes-backup/. Prefira `lattes-toolkit set/patch`
para campo isolado; use este script para estrutura.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

import lattes  # noqa: E402


def find_container(root, tag: str):
    for node in root.iter():
        if node.tag == tag:
            return node
    return None


def assign_new(args: argparse.Namespace) -> int:
    original = lattes.load_xml(args.original)
    edited = lattes.load_xml(args.edited)
    delta = lattes.classify_delta(original, edited)

    maximum = 0
    for root in (original, edited):
        for node in root.iter():
            raw = node.attrib.get(lattes.SEQUENCE_ATTR)
            if raw and raw.isdigit():
                maximum = max(maximum, int(raw))
    next_seq = maximum + 1

    assigned = []
    for item in delta["new"]:
        element = item["element"]
        old = element.attrib.get(lattes.SEQUENCE_ATTR)
        element.set(lattes.SEQUENCE_ATTR, str(next_seq))
        assigned.append({"title": item["title"], "old": old, "new": next_seq})
        next_seq += 1

    if assigned and not args.dry_run:
        lattes.backup(args.edited)
        lattes.write_xml(edited, args.edited)

    for entry in assigned:
        print(f"  {entry['old'] or '(sem sequência)'} -> {entry['new']}  {entry['title'] or ''}")
    print(
        f"{len(assigned)} item(ns) renumerado(s); próximo livre: {next_seq}"
        + (" [dry-run]" if args.dry_run else "")
    )
    return 0


def insert(args: argparse.Namespace) -> int:
    root = lattes.load_xml(args.xml)
    container = find_container(root, args.container)
    if container is None:
        print(f"Contêiner não encontrado: {args.container}", file=sys.stderr)
        return 2

    fragment = lattes.load_xml(args.fragment)
    clone = fragment
    container.append(clone)

    if not args.dry_run:
        lattes.backup(args.xml)
        lattes.write_xml(root, args.xml)

    print(f"Inserido em {args.container}: {lattes.title_of(clone) or clone.tag}")
    if args.container in lattes.CONTAINER_ORDER:
        print(
            "Atenção: a ordem dos filhos desse contêiner é fixa no DTD. "
            "Rode `check-order` antes de importar."
        )
    return 0


def _order_index(tag: str, order: list[str]) -> int | None:
    for index, expected in enumerate(order):
        if tag == expected or tag.startswith(expected):
            return index
    return None


def check_order(args: argparse.Namespace) -> int:
    root = lattes.load_xml(args.xml)
    problems: list[str] = []

    for container in root.iter():
        if container.tag not in lattes.CONTAINER_ORDER:
            continue
        order = lattes.CONTAINER_ORDER[container.tag]
        last_index = -1
        last_tag = None
        for child in container:
            index = _order_index(child.tag, order)
            if index is None:
                continue
            if index < last_index:
                problems.append(
                    f"{container.tag}: {child.tag} veio depois de {last_tag} "
                    f"(ordem esperada: {', '.join(order)})"
                )
            last_index = max(last_index, index)
            last_tag = child.tag

    for container in root.iter():
        if container.tag not in lattes.PREFIX_ORDER:
            continue
        order = lattes.PREFIX_ORDER[container.tag]
        last_index = -1
        for child in container:
            index = _order_index(child.tag, order)
            if index is None:
                continue
            if index < last_index:
                problems.append(
                    f"{container.tag}: grupo fora de ordem em {child.tag} "
                    f"(esperado: {', '.join(order)})"
                )
            last_index = max(last_index, index)

    if problems:
        for problem in problems:
            print(f"  - {problem}")
        print(f"{len(problems)} problema(s) de ordem.")
        return 1
    print("Ordem dos contêineres conhecidos: OK")
    return 0


def fix_encoding(args: argparse.Namespace) -> int:
    root = lattes.load_xml(args.xml)
    if not args.dry_run:
        lattes.backup(args.xml)
        lattes.write_xml(root, args.xml, encoding=args.encoding)
    print(f"Regravado em {args.encoding}: {args.xml}" + (" [dry-run]" if args.dry_run else ""))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    assign = sub.add_parser("assign-new", help="numera apenas os itens novos")
    assign.add_argument("--original", type=Path, required=True)
    assign.add_argument("--edited", type=Path, required=True)
    assign.add_argument("--dry-run", action="store_true")
    assign.set_defaults(func=assign_new)

    ins = sub.add_parser("insert", help="insere fragmento no fim de um contêiner")
    ins.add_argument("--xml", type=Path, required=True)
    ins.add_argument("--container", required=True)
    ins.add_argument("--fragment", type=Path, required=True)
    ins.add_argument("--dry-run", action="store_true")
    ins.set_defaults(func=insert)

    order = sub.add_parser("check-order", help="confere ordem dos contêineres")
    order.add_argument("--xml", type=Path, required=True)
    order.set_defaults(func=check_order)

    encoding = sub.add_parser("fix-encoding", help="regrava em ISO-8859-1")
    encoding.add_argument("--xml", type=Path, required=True)
    encoding.add_argument("--encoding", default="iso-8859-1")
    encoding.add_argument("--dry-run", action="store_true")
    encoding.set_defaults(func=fix_encoding)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
