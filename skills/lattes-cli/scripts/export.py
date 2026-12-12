#!/usr/bin/env python3
"""Espera o ZIP do Exportar e extrai o XML.

O download do Lattes cai como ``CV_<id>.zip`` no diretório de download do
Firefox (respeita XDG). Este script espera um ZIP novo, extrai o XML, confere
que parseia e grava no caminho pedido.

    python3 scripts/export.py --wait 90 --out curriculo.xml
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

import lattes  # noqa: E402


def find_new(downloads: Path, before: set[Path]) -> Path | None:
    candidates = [
        path
        for path in downloads.glob("CV_*.zip")
        if path.is_file() and path not in before
    ]
    if not candidates:
        candidates = [
            path
            for path in downloads.glob("*.zip")
            if path.is_file()
            and path not in before
            and path.stat().st_size > 1024
        ]
    if not candidates:
        return None
    return max(candidates, key=lambda path: path.stat().st_mtime)


def extract(zip_path: Path, out: Path) -> Path:
    with zipfile.ZipFile(zip_path) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith(".xml")]
        if not members:
            raise SystemExit(f"ZIP sem XML: {zip_path}")
        member = max(members, key=lambda name: archive.getinfo(name).file_size)
        data = archive.read(member)

    root = lattes.load_xml_bytes(data)
    if root.tag != lattes.ROOT_TAG:
        raise SystemExit(f"XML inesperado em {zip_path}: raiz {root.tag}")

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--downloads", type=Path, default=lattes.downloads_dir())
    parser.add_argument("--out", type=Path, default=Path("curriculo.xml"))
    parser.add_argument("--wait", type=int, default=90, help="segundos de espera")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    before = set(args.downloads.glob("*.zip"))
    deadline = time.time() + args.wait
    found = None
    while time.time() < deadline:
        found = find_new(args.downloads, before)
        if found:
            break
        time.sleep(2)

    if not found:
        print(
            f"Nenhum ZIP novo em {args.downloads} em {args.wait}s. "
            "Confira se o Exportar foi disparado na aba certa.",
            file=sys.stderr,
        )
        return 1

    last_error: Exception | None = None
    path = None
    for _ in range(5):
        try:
            path = extract(found, args.out)
            break
        except (zipfile.BadZipFile, EOFError, OSError) as exc:
            last_error = exc
            time.sleep(2)

    if path is None:
        print(f"ZIP inválido/incompleto: {found} ({last_error})", file=sys.stderr)
        return 1
    report = {
        "zip": str(found),
        "xml": str(path),
        "bytes": path.stat().st_size,
        "iso_8859_1": lattes.is_iso8859(path),
        "items": len(lattes.extract_items(lattes.load_xml(path))),
    }
    if args.json:
        lattes.print_json(report)
    else:
        print(f"ZIP: {found}")
        print(f"XML: {path} ({report['bytes']} bytes, {report['items']} itens)")
        print("Guardado fora de repositório; não commite este arquivo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
