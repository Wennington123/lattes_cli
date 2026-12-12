#!/usr/bin/env python3
"""Checa o ambiente antes de encostar no Lattes.

    python3 scripts/preflight.py            # completo (roda firefox-cli doctor)
    python3 scripts/preflight.py --offline  # sem tocar no navegador
    python3 scripts/preflight.py --json

Sai com 1 quando falta algo obrigatório (Firefox/firefox-cli/Node); o resto é
aviso.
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

REQUIRED = ("firefox-cli", "node", "npx")


def version_of(command: list[str]) -> str | None:
    result = lattes.run(command)
    if result.returncode != 0:
        return None
    return (result.stdout or result.stderr).strip().splitlines()[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="não roda firefox-cli doctor")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    checks: list[dict] = []

    def add(name: str, ok: bool, detail: str, required: bool = False) -> None:
        checks.append({"check": name, "ok": ok, "detail": detail, "required": required})

    python_ok = sys.version_info >= (3, 9)
    add(
        "python>=3.9",
        python_ok,
        f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        required=True,
    )

    node_version = version_of(["node", "-v"])
    node_ok = bool(node_version) and int(re.sub(r"\D", "", node_version)[:2] or 0) >= 18
    add("node>=18", node_ok, node_version or "não encontrado", required=not args.offline)

    for name in REQUIRED:
        path = shutil.which(name)
        add(
            name,
            bool(path),
            path or "não encontrado",
            required=name != "npx" and not args.offline,
        )

    firefox_doctor = None
    if not args.offline and shutil.which("firefox-cli"):
        result = lattes.run(["firefox-cli", "doctor"])
        firefox_doctor = {
            "returncode": result.returncode,
            "output": (result.stdout + result.stderr).strip()[-2000:],
        }
        add("firefox-cli doctor", result.returncode == 0, "ver saída abaixo")

    lxml = False
    try:
        import lxml  # noqa: F401

        lxml = True
    except ImportError:
        pass
    add(
        "lxml ou xmllint",
        lxml or bool(shutil.which("xmllint")),
        "lxml" if lxml else (shutil.which("xmllint") or "instale lxml"),
        required=True,
    )

    for name, required in (
        ("pdftotext", False),
        ("pdftoppm", False),
        ("tesseract", False),
        ("xmllint", False),
    ):
        path = shutil.which(name)
        add(name, bool(path), path or "não encontrado (opcional)")

    downloads = lattes.downloads_dir()
    add(
        "diretório de download",
        downloads.exists() and downloads.is_dir(),
        str(downloads),
    )

    toolkit = None
    if shutil.which("lattes-toolkit"):
        toolkit = shutil.which("lattes-toolkit")
    elif shutil.which("npx"):
        result = subprocess.run(
            ["npx", "--no-install", "lattes-toolkit", "--version"],
            text=True,
            capture_output=True,
            timeout=20,
        )
        output = (result.stdout + result.stderr).strip()
        if result.returncode == 0 and "npm error" not in output:
            toolkit = output.splitlines()[0] if output else "instalado"
    add("lattes-toolkit", bool(toolkit), toolkit or "npm i @paladini/lattes-toolkit")

    assets_ok = all(
        (lattes.assets_dir() / name).exists()
        for name in ("dtd-baseline.json", "js/neutralize.tpl.js")
    )
    add("assets da skill", assets_ok, str(lattes.assets_dir()), required=True)

    report = {
        "ok": all(check["ok"] for check in checks if check["required"]),
        "checks": checks,
        "firefox_doctor": firefox_doctor,
    }

    if args.json:
        lattes.print_json(report)
    else:
        for check in checks:
            mark = "OK " if check["ok"] else ("FALTA" if check["required"] else "aviso")
            print(f"[{mark}] {check['check']}: {check['detail']}")
        if firefox_doctor:
            print("\nfirefox-cli doctor:")
            print(firefox_doctor["output"])
        print("\nAmbiente:", "pronto" if report["ok"] else "incompleto")
        if not report["ok"]:
            print("Resolva os itens FALTA antes de continuar.")

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
