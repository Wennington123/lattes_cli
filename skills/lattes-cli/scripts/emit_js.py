#!/usr/bin/env python3
"""Gera os scripts JS que o firefox-cli executa na aba logada.

O eval tem limite de ~100 KB por script. O upload é comprimido (gzip) e
fatiado em vários arquivos; a ordem importa e um reload no meio zera a memória.

    python3 scripts/emit_js.py all --xml import-minimal.xml --out js/
    python3 scripts/emit_js.py upload --xml import-minimal.xml --out js/
    python3 scripts/emit_js.py select --indices 0,3,5 --out js/

Cada arquivo é impresso pelo script junto do comando sugerido. Se a sua versão
do firefox-cli não aceitar "$(cat arquivo)", passe o conteúdo por stdin ou pela
opção equivalente.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

import lattes  # noqa: E402


def templates_dir() -> Path:
    return lattes.assets_dir() / "js"


def render(template: str, **values: str) -> str:
    text = (templates_dir() / template).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace(f"__{key}__", value)
    return text


def write(out: Path, name: str, content: str) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    path = out / name
    path.write_text(content.rstrip() + "\n", encoding="utf-8")
    return path


def command(path: Path, tab: str | None) -> str:
    prefix = "firefox-cli eval"
    if tab:
        prefix += f" --tab {tab}"
    return f'{prefix} "$(cat {path})"'


def show(files: list[tuple[Path, str]], tab: str | None) -> None:
    print("\nArquivos gerados:")
    for path, purpose in files:
        print(f"  {path}  — {purpose}")
    print("\nRode nesta ordem, na aba logada do Lattes:")
    for path, _ in files:
        print(f"  {command(path, tab)}")
    print(
        "\nSe a aba estiver ambígua, passe --tab id:N (firefox-cli tab list). "
        "Não recarregue a página no meio do upload."
    )


def do_neutralize(out: Path, tab: str | None) -> list[tuple[Path, str]]:
    path = write(out, "00-neutralize.js", render("neutralize.tpl.js"))
    return [(path, "neutraliza alert/confirm (top + iframes)")]


def do_upload(xml: Path, out: Path, chunk_size: int, tab: str | None) -> list[tuple[Path, str]]:
    data = xml.read_bytes()
    compressed = gzip.compress(data, 9)
    payload = base64.b64encode(compressed).decode("ascii")
    chunks = [payload[index : index + chunk_size] for index in range(0, len(payload), chunk_size)]
    if not chunks:
        raise SystemExit("Payload vazio.")

    for stale in out.glob("10-upload-*.js"):
        stale.unlink()

    files: list[tuple[Path, str]] = []
    for index, chunk in enumerate(chunks, start=1):
        path = write(
            out,
            f"10-upload-{index - 1:03d}.js",
            render(
                "upload-chunk.tpl.js",
                CHUNK=chunk,
                INDEX=str(index),
                TOTAL=str(len(chunks)),
                FIRST="true" if index == 1 else "false",
            ),
        )
        files.append((path, f"chunk {index}/{len(chunks)} do XML comprimido"))
    final = write(
        out,
        "10-upload-final.js",
        render("upload-final.tpl.js", TOTAL=str(len(chunks))),
    )
    files.append((final, f"monta o File e dispara o upload ({len(data)} bytes)"))
    print(
        f"XML {xml} ({len(data)} bytes) -> gzip {len(compressed)} bytes -> "
        f"base64 {len(payload)} chars em {len(chunks)} chunk(s)."
    )
    return files


def do_modules(out: Path, tab: str | None) -> list[tuple[Path, str]]:
    path = write(out, "20-modules.js", render("modules.tpl.js"))
    return [(path, "marca os 17 módulos e escolhe o menor ano")]


def do_scrape(out: Path, tab: str | None) -> list[tuple[Path, str]]:
    path = write(out, "30-scrape.js", render("scrape.tpl.js"))
    return [(path, "lista os itens do passo 3 (verde/vermelho + índice)")]


def do_export(out: Path, tab: str | None) -> list[tuple[Path, str]]:
    path = write(out, "05-export.js", render("export.tpl.js"))
    return [(path, "dispara o Exportar XML na aba logada")]


def do_select(indices: list[int], out: Path, tab: str | None) -> list[tuple[Path, str]]:
    path = write(
        out,
        "31-select.js",
        render("select.tpl.js", INDICES=json.dumps(indices)),
    )
    return [(path, f"marca somente os índices {indices}")]


def do_submit(out: Path, tab: str | None) -> list[tuple[Path, str]]:
    path = write(out, "32-submit.js", render("submit.tpl.js"))
    return [(path, "confirma a importação (f_ctr=I)")]


def do_verify(out: Path, tab: str | None) -> list[tuple[Path, str]]:
    path = write(out, "40-scrape-list.js", render("scrape-list.tpl.js"))
    return [(path, "raspa a lista da seção para o verify.py")]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=["all", "neutralize", "export", "upload", "modules", "scrape", "select", "submit", "verify"],
    )
    parser.add_argument("--xml", type=Path)
    parser.add_argument("--out", type=Path, default=Path("js"))
    parser.add_argument("--chunk-size", type=int, default=60000)
    parser.add_argument("--indices", help="índices separados por vírgula (passo 3)")
    parser.add_argument("--tab", default="id:2", help='ex.: "id:2"; vazio desliga')
    args = parser.parse_args()

    tab = args.tab or None
    files: list[tuple[Path, str]] = []

    if args.command in {"all", "upload"} and not args.xml:
        parser.error("--xml é obrigatório para upload/all")
    if args.chunk_size < 100:
        parser.error("--chunk-size deve ser >= 100")

    if args.command == "neutralize":
        files = do_neutralize(args.out, tab)
    elif args.command == "export":
        files = do_neutralize(args.out, tab) + do_export(args.out, tab)
    elif args.command == "upload":
        files = do_neutralize(args.out, tab) + do_upload(
            args.xml, args.out, args.chunk_size, tab  # type: ignore[arg-type]
        )
    elif args.command == "modules":
        files = do_modules(args.out, tab)
    elif args.command == "scrape":
        files = do_scrape(args.out, tab)
    elif args.command == "select":
        if not args.indices:
            parser.error("--indices é obrigatório para select")
        indices = [int(value) for value in re.findall(r"\d+", args.indices)]
        files = do_select(indices, args.out, tab) + do_submit(args.out, tab)
    elif args.command == "submit":
        files = do_submit(args.out, tab)
    elif args.command == "verify":
        files = do_verify(args.out, tab)
    elif args.command == "all":
        files += do_neutralize(args.out, tab)
        files += do_upload(args.xml, args.out, args.chunk_size, tab)  # type: ignore[arg-type]
        files += do_modules(args.out, tab)
        files += do_scrape(args.out, tab)
        files += do_verify(args.out, tab)
        print("\n32-submit.js não é gerado no 'all': confirme o lote antes.")

    manifest = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "command": args.command,
        "xml": str(args.xml) if args.xml else None,
        "files": [
            {"path": str(path), "purpose": purpose} for path, purpose in files
        ],
    }
    args.out.mkdir(parents=True, exist_ok=True)
    lattes.dump_json(args.out / "manifest.json", manifest)
    show(files, tab)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
