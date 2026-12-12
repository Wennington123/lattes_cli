#!/usr/bin/env python3
"""Núcleo compartilhado dos scripts do lattes-cli.

Só stdlib. O parsing usa xml.etree; a validação de DTD (lxml/xmllint) fica em
``dtd_validate.py`` e é opcional para o resto.

Convenções:
- item       = elemento de produção/evento/banca/orientação dentro de um contêiner
- container  = pai do item (ex.: ARTIGOS-PUBLICADOS)
- section    = filho direto de CURRICULO-VITAE (ex.: PRODUCAO-BIBLIOGRAFICA)
"""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Iterable

SEQUENCE_ATTR = "SEQUENCIA-PRODUCAO"
ROOT_TAG = "CURRICULO-VITAE"
DADOS_GERAIS = "DADOS-GERAIS"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"

# O importador não precisa de CPF, RG, nascimento, endereço, filiação nem
# documentos. Só estes atributos vão para o arquivo mínimo.
KEEP_DADOS_GERAIS_ATTRS = (
    "NOME-COMPLETO",
    "NOME-EM-CITACOES-BIBLIOGRAFICAS",
    "NACIONALIDADE",
    "PERMISSAO-DE-DIVULGACAO",
    "SEXO",
)

# Itens que não têm SEQUENCIA-PRODUCAO nem filho DADOS-BASICOS-*.
ITEM_TAGS = frozenset(
    {
        "PARTICIPACAO-EM-CONGRESSO",
        "PARTICIPACAO-EM-FEIRA",
        "PARTICIPACAO-EM-SEMINARIO",
        "PARTICIPACAO-EM-SIMPOSIO",
        "PARTICIPACAO-EM-OFICINA",
        "PARTICIPACAO-EM-ENCONTRO",
        "PARTICIPACAO-EM-EXPOSICAO",
        "PARTICIPACAO-EM-OLIMPIADA",
        "OUTRAS-PARTICIPACOES-EM-EVENTOS-CONGRESSOS",
        "PARTICIPACAO-EM-BANCA-DE-MESTRADO",
        "PARTICIPACAO-EM-BANCA-DE-DOUTORADO",
        "PARTICIPACAO-EM-BANCA-DE-EXAME-QUALIFICACAO",
        "PARTICIPACAO-EM-BANCA-DE-APERFEICOAMENTO-ESPECIALIZACAO",
        "PARTICIPACAO-EM-BANCA-DE-GRADUACAO",
        "PARTICIPACAO-EM-BANCA-DE-OUTROS",
        "OUTRAS-PARTICIPACOES-EM-BANCAS",
    }
)
ITEM_PREFIXES = (
    "ORIENTACAO-CONCLUIDA",
    "ORIENTACAO-EM-ANDAMENTO",
    "PARTICIPACAO-EM-BANCA-",
)

# Ordem de contêineres documentada (usada só por edit_xml.py check-order).
CONTAINER_ORDER: dict[str, list[str]] = {
    "PARTICIPACAO-EM-EVENTOS-CONGRESSOS": [
        "CONGRESSO",
        "FEIRA",
        "SEMINARIO",
        "SIMPOSIO",
        "OFICINA",
        "ENCONTRO",
        "EXPOSICAO",
        "OLIMPIADA",
        "OUTRAS-PARTICIPACOES-EM-EVENTOS-CONGRESSOS",
    ],
    "ATUACAO-PROFISSIONAL": [
        "VINCULOS",
        "ATIVIDADES-DE-DIRECAO-E-ADMINISTRACAO",
        "PESQUISA-E-DESENVOLVIMENTO",
        "ATIVIDADES-DE-ENSINO",
        "ATIVIDADES-DE-ESTAGIO",
        "ATIVIDADES-DE-SERVICO-TECNICO",
        "ATIVIDADES-DE-EXTENSAO-UNIVERSITARIA",
        "ATIVIDADES-DE-TREINAMENTO",
        "OUTRAS-ATIVIDADES-TECNICO-CIENTIFICA",
        "CONSELHO-CURADOR",
        "PARTICIPACAO-EM-PROJETO",
    ],
    "DADOS-COMPLEMENTARES": [
        "FORMACAO-COMPLEMENTAR",
        "PARTICIPACAO-EM-BANCA-TRABALHOS-CONCLUSAO",
        "PARTICIPACAO-EM-BANCA-JULGADORA",
        "PARTICIPACAO-EM-EVENTOS-CONGRESSOS",
        "ORIENTACOES-CONCLUIDAS",
        "ORIENTACOES-EM-ANDAMENTO",
        "INFORMACOES-ADICIONAIS",
        "OUTRAS-INFORMACOES",
    ],
}

# Grupos com ordem relativa por prefixo (formação complementar).
PREFIX_ORDER: dict[str, list[str]] = {
    "FORMACAO-COMPLEMENTAR": [
        "DE-EXTENSAO-UNIVERSITARIA",
        "MBA",
        "CURSO-DE-CURTA-DURACAO",
        "OUTROS",
    ],
}


# --------------------------------------------------------------------------
# Caminhos
# --------------------------------------------------------------------------


def skill_root() -> Path:
    """Raiz da skill (…/skills/lattes-cli)."""
    return Path(__file__).resolve().parents[2]


def assets_dir() -> Path:
    return skill_root() / "assets"


def load_json(path: str | Path, default: Any = None) -> Any:
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def dump_json(path: str | Path, data: Any) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# XML
# --------------------------------------------------------------------------


def load_xml(path: str | Path) -> ET.Element:
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"XML não encontrado: {p}")
    data = p.read_bytes()
    try:
        return ET.fromstring(data)
    except ET.ParseError as exc:
        raise SystemExit(f"XML inválido ({p}): {exc}") from exc


def load_xml_bytes(data: bytes) -> ET.Element:
    return ET.fromstring(data)


def xml_bytes(root: ET.Element, encoding: str = "iso-8859-1") -> bytes:
    """Serializa preservando a declaração e degradando caracteres fora do charset."""
    ET.register_namespace("xsi", XSI_NS)
    body = ET.tostring(root, encoding="unicode")
    declaration = f'<?xml version="1.0" encoding="{encoding.upper()}"?>\n'
    return (declaration + body).encode(encoding, errors="xmlcharrefreplace")


def write_xml(
    root: ET.Element,
    path: str | Path,
    encoding: str = "iso-8859-1",
    indent: bool = False,
) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if indent:
        try:
            ET.indent(root, space="  ")
        except AttributeError:  # Python < 3.9
            pass
    p.write_bytes(xml_bytes(root, encoding))
    return p


def copy_tree(path: str | Path) -> ET.Element:
    return copy.deepcopy(load_xml(path))


def backup(path: str | Path) -> Path:
    """Cópia em .lattes-backup/ antes de qualquer escrita."""
    p = Path(path)
    folder = p.parent / ".lattes-backup"
    folder.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = folder / f"{p.stem}.{stamp}{p.suffix}"
    shutil.copy2(p, dest)
    return dest


def is_iso8859(path: str | Path) -> bool:
    head = Path(path).read_bytes()[:200].lower()
    return b"iso-8859-1" in head or b"iso8859-1" in head


# --------------------------------------------------------------------------
# Texto, títulos, anos
# --------------------------------------------------------------------------


def clean_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def norm_title(value: str | None) -> str:
    """Normaliza para comparação: sem acento, pontuação, caixa ou espaço duplo."""
    text = unicodedata.normalize("NFKD", value or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9]+", " ", text.lower())
    return " ".join(text.split())


def title_of(element: ET.Element) -> str | None:
    """Primeiro atributo/elemento TITULO* com texto, em ordem de documento."""
    for node in element.iter():
        for key, value in node.attrib.items():
            if key.upper().startswith("TITULO") and clean_text(value):
                return clean_text(value)
        if node.tag.upper().startswith("TITULO") and clean_text(node.text):
            return clean_text(node.text or "")
    return None


def year_of(element: ET.Element) -> int | None:
    for node in element.iter():
        for key, value in node.attrib.items():
            if key.upper().startswith("ANO"):
                value = clean_text(value)
                if re.fullmatch(r"\d{4}", value):
                    return int(value)
        if node.tag.upper().startswith("ANO") and re.fullmatch(r"\d{4}", clean_text(node.text)):
            return int(clean_text(node.text))
    for node in element.iter():
        for value in node.attrib.values():
            match = re.search(r"\b(19\d{2}|20\d{2})\b", value or "")
            if match:
                return int(match.group(1))
    return None


def seq_of(element: ET.Element) -> int | None:
    raw = element.attrib.get(SEQUENCE_ATTR)
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def canonical(element: ET.Element) -> str:
    """Assinatura estável do conteúdo, ignorando SEQUENCIA-PRODUCAO e ordem de atributos."""

    def walk(node: ET.Element) -> str:
        attrs = sorted(
            (key, value) for key, value in node.attrib.items() if key != SEQUENCE_ATTR
        )
        children = "".join(walk(child) for child in node)
        return (
            f"<{node.tag} {attrs!r}>"
            f"{(node.text or '').strip()}{children}"
            f"</{node.tag}>"
        )

    return walk(element)


def digest(element: ET.Element) -> str:
    return hashlib.sha1(canonical(element).encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------
# Inventário de itens
# --------------------------------------------------------------------------


def is_item(element: ET.Element) -> bool:
    if element.tag in ITEM_TAGS:
        return True
    if element.tag.startswith(ITEM_PREFIXES):
        return True
    if SEQUENCE_ATTR in element.attrib:
        return True
    for child in element:
        if child.tag.startswith("DADOS-BASICOS"):
            return True
    return False


def _make_item(element: ET.Element, ancestors: list[ET.Element]) -> dict[str, Any]:
    title = title_of(element)
    year = year_of(element)
    section = ancestors[0]
    container = ancestors[-1]
    container_tag = container.tag
    return {
        "element": element,
        "tag": element.tag,
        "container": container_tag,
        "section": section.tag,
        "path": [node.tag for node in ancestors],
        "title": title,
        "year": year,
        "seq": seq_of(element),
        "digest": digest(element),
        "signature": f"{container_tag}|{norm_title(title)}|{year or ''}" if title else None,
        "ancestors": ancestors,
    }


def extract_items(root: ET.Element) -> list[dict[str, Any]]:
    """Itens na ordem do documento, com caminho de contêineres."""
    items: list[dict[str, Any]] = []

    def visit(node: ET.Element, chain: list[ET.Element]) -> None:
        for child in node:
            if child.tag == DADOS_GERAIS:
                continue
            if is_item(child) and chain:
                items.append(_make_item(child, chain))
                continue
            visit(child, chain + [child])

    visit(root, [])
    return items


def item_summary(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "container": item["container"],
        "tag": item["tag"],
        "title": item["title"],
        "year": item["year"],
        "seq": item["seq"],
        "signature": item["signature"],
    }


def group_counts(items: Iterable[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        counts[item["container"]] = counts.get(item["container"], 0) + 1
    return dict(sorted(counts.items()))


# --------------------------------------------------------------------------
# Delta entre export original e XML editado
# --------------------------------------------------------------------------


def classify_delta(
    original: ET.Element, edited: ET.Element
) -> dict[str, list[dict[str, Any]]]:
    """Classifica itens do editado contra o original.

    - new:        não existe no original (importável)
    - unchanged:  idêntico (fora a sequência)
    - modified:   mesma sequência, conteúdo diferente (NÃO é importável)
    - duplicate:  título/ano iguais a um item existente (vira vermelho no passo 3)
    - removed:    existia no original e sumiu do editado (perigoso)
    """
    orig_items = extract_items(original)
    edit_items = extract_items(edited)

    by_seq = {item["seq"]: item for item in orig_items if item["seq"] is not None}
    by_sig = {item["signature"]: item for item in orig_items if item["signature"]}
    by_title: dict[str, dict[str, Any]] = {}
    for item in orig_items:
        if item["title"]:
            by_title.setdefault(norm_title(item["title"]), item)

    result: dict[str, list[dict[str, Any]]] = {
        "new": [],
        "unchanged": [],
        "modified": [],
        "duplicate": [],
        "removed": [],
    }
    paired_seq: set[int] = set()
    paired_sig: set[str] = set()

    for item in edit_items:
        seq = item["seq"]
        sig = item["signature"]

        if seq is not None and seq in by_seq:
            original_item = by_seq[seq]
            paired_seq.add(seq)
            if original_item["signature"]:
                paired_sig.add(original_item["signature"])
            if item["digest"] == original_item["digest"]:
                result["unchanged"].append(item)
            else:
                item["original"] = item_summary(original_item)
                result["modified"].append(item)
            continue

        if sig and sig in by_sig:
            original_item = by_sig[sig]
            if original_item["seq"] is not None:
                paired_seq.add(original_item["seq"])
            paired_sig.add(sig)
            result["duplicate"].append(item)
            continue

        # O Importar casa por TÍTULO, inclusive entre tipos e anos diferentes.
        norm = norm_title(item["title"])
        if norm and norm in by_title:
            original_item = by_title[norm]
            if original_item["seq"] is not None:
                paired_seq.add(original_item["seq"])
            if original_item["signature"]:
                paired_sig.add(original_item["signature"])
            result["duplicate"].append(item)
            continue

        result["new"].append(item)

    for item in orig_items:
        if item["seq"] is not None and item["seq"] in paired_seq:
            continue
        if item["signature"] and item["signature"] in paired_sig:
            continue
        result["removed"].append(item)

    return result


# --------------------------------------------------------------------------
# Arquivo mínimo de importação
# --------------------------------------------------------------------------


def _max_sequence(*roots: ET.Element) -> int:
    maximum = 0
    for root in roots:
        for node in root.iter():
            raw = node.attrib.get(SEQUENCE_ATTR)
            if raw is None:
                continue
            try:
                maximum = max(maximum, int(raw))
            except ValueError:
                continue
    return maximum


def _containers_using_sequence(*roots: ET.Element) -> set[str]:
    used: set[str] = set()
    for root in roots:
        for item in extract_items(root):
            if item["seq"] is not None:
                used.add(item["container"])
    return used


def build_minimal_import(
    original: ET.Element,
    edited: ET.Element,
    items: list[dict[str, Any]],
) -> tuple[ET.Element, int, dict[int, str]]:
    """Monta o XML que sobe no Importar: raiz + DADOS-GERAIS mínimo + itens novos.

    Copia a ordem de seções/contêineres do XML editado (que preserva a ordem do
    export) e renumera só os itens novos, contíguos, acima do maior número dos
    dois arquivos.
    """
    minimal = ET.Element(edited.tag, dict(edited.attrib))

    dados_gerais_src = edited.find(DADOS_GERAIS)
    if dados_gerais_src is None:
        dados_gerais_src = original.find(DADOS_GERAIS)
    dados_gerais = ET.SubElement(minimal, DADOS_GERAIS)
    if dados_gerais_src is not None:
        for key in KEEP_DADOS_GERAIS_ATTRS:
            if key in dados_gerais_src.attrib:
                dados_gerais.set(key, dados_gerais_src.attrib[key])

    # No arquivo mínimo não existe o histórico 1..N do export: a sequência
    # precisa ser contígua a partir de 1, senão o servidor descarta o item.
    next_seq = 1
    seq_containers = _containers_using_sequence(original, edited)
    assigned = 0
    seq_by_id: dict[int, str] = {}

    for section in edited:
        if section.tag == DADOS_GERAIS:
            continue
        section_items = [item for item in items if item["section"] == section.tag]
        if not section_items:
            continue
        minimal_section = ET.SubElement(minimal, section.tag, dict(section.attrib))
        for item in section_items:
            parent = minimal_section
            # Reconstrói o caminho real (ex.: LIVROS-E-CAPITULOS >
            # CAPITULOS-DE-LIVROS-PUBLICADOS), preservando atributos dos níveis.
            for ancestor in item["ancestors"][1:]:
                existing = next(
                    (child for child in parent if child.tag == ancestor.tag), None
                )
                if existing is None:
                    existing = ET.SubElement(
                        parent, ancestor.tag, dict(ancestor.attrib)
                    )
                parent = existing

            clone = copy.deepcopy(item["element"])
            if item["container"] in seq_containers or SEQUENCE_ATTR in clone.attrib:
                clone.set(SEQUENCE_ATTR, str(next_seq))
                seq_by_id[id(item["element"])] = str(next_seq)
                next_seq += 1
                assigned += 1
            parent.append(clone)

    minimal.set("DATA-ATUALIZACAO", dt.date.today().strftime("%d%m%Y"))
    minimal.set("HORA-ATUALIZACAO", dt.datetime.now().strftime("%H%M%S"))
    return minimal, assigned, seq_by_id


# --------------------------------------------------------------------------
# Saída
# --------------------------------------------------------------------------


def print_json(data: Any) -> None:
    json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def table(rows: list[list[str]], headers: list[str]) -> str:
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))
    lines = [
        "  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)),
        "  ".join("-" * width for width in widths),
    ]
    for row in rows:
        lines.append(
            "  ".join(str(cell).ljust(widths[index]) for index, cell in enumerate(row))
        )
    return "\n".join(lines)


def run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, text=True, capture_output=True, **kwargs)


def which_all(names: Iterable[str]) -> dict[str, str | None]:
    return {name: shutil.which(name) for name in names}


def downloads_dir() -> Path:
    """Respeita XDG (o diretório pode estar localizado)."""
    if shutil.which("xdg-user-dir"):
        result = run(["xdg-user-dir", "DOWNLOAD"])
        if result.returncode == 0 and result.stdout.strip():
            return Path(result.stdout.strip())
    return Path(os.path.expanduser("~/Downloads"))
