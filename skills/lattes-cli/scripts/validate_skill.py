#!/usr/bin/env python3
"""Valida a skill contra a especificação Agent Skills (sem dependências).

    python3 scripts/validate_skill.py skills/lattes-cli

Checa frontmatter (name/description/licença/compatibilidade), nome do diretório,
tamanho do SKILL.md e links relativos que apontam para arquivos inexistentes.
Use também no CI.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text
    raw = text[4:end]
    body = text[end + 4 :].lstrip("\n")

    data: dict[str, str] = {}
    key = None
    for line in raw.splitlines():
        if re.match(r"^[a-zA-Z0-9_-]+:", line):
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            if value in {">", "|", ">-", "|-"}:
                value = ""
            data[key] = value
        elif key and line.startswith((" ", "\t")):
            data[key] = (data[key] + " " + line.strip()).strip()
        elif key and not line.strip():
            continue
    return data, body


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_dir", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    root = args.skill_dir.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    skill_md = root / "SKILL.md"
    if not skill_md.exists():
        print(f"SKILL.md não encontrado em {root}", file=sys.stderr)
        return 2

    text = skill_md.read_text(encoding="utf-8")
    data, body = frontmatter(text)

    name = data.get("name", "")
    if not name:
        errors.append("frontmatter sem `name`")
    elif not NAME_RE.match(name):
        errors.append(f"name inválido: {name!r} (use a-z, 0-9 e hífen)")
    elif len(name) > 64:
        errors.append("name maior que 64 caracteres")
    elif name != root.name:
        errors.append(f"name ({name}) difere do diretório ({root.name})")

    description = data.get("description", "")
    if not description:
        errors.append("frontmatter sem `description`")
    elif len(description) > 1024:
        errors.append(f"description com {len(description)} caracteres (máx. 1024)")

    if not data.get("license"):
        warnings.append("sem `license` no frontmatter")
    compatibility = data.get("compatibility", "")
    if compatibility and len(compatibility) > 500:
        errors.append("compatibility maior que 500 caracteres")

    lines = text.splitlines()
    if len(lines) > 500:
        warnings.append(f"SKILL.md com {len(lines)} linhas (recomendado < 500)")

    for target in LINK_RE.findall(body):
        target = target.split("#", 1)[0].strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        if not (root / target).exists():
            errors.append(f"link relativo quebrado: {target}")

    if re.search(r"/home/[a-z]", body):
        warnings.append("caminho absoluto de máquina no corpo (use caminhos relativos)")

    report = {
        "skill": str(root),
        "name": name,
        "description_chars": len(description),
        "errors": errors,
        "warnings": warnings,
        "ok": not errors,
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Skill: {root.name}")
        print(f"  name: {name}")
        print(f"  description: {len(description)} caracteres")
        for error in errors:
            print(f"  ERRO: {error}")
        for warning in warnings:
            print(f"  aviso: {warning}")
        print("Resultado:", "OK" if not errors else "INVÁLIDA")

    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
