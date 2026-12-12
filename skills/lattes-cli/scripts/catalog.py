#!/usr/bin/env python3
"""Cataloga certificados e documentos locais (PDF/imagem) em JSON.

Extrai texto com pdftotext; PDF sem camada de texto cai para pdftoppm + tesseract
(OCR). O resultado é insumo para dedupe.py e para a conferência manual — não
decide sozinho o que entra no currículo.

Uso:
    python3 scripts/catalog.py ~/Documentos/certificados --out catalog.json
    python3 scripts/catalog.py ./docs --limit 20 --json
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

import lattes  # noqa: E402

SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".bmp"}

TITLE_PATTERNS = (
    re.compile(
        r"(?:concluiu|participou|realizou|cursou|concluiu\s+com\s+aproveitamento)\s+"
        r"(?:o|a|do|da|no|na)?\s*"
        r"(?:curso|oficina|palestra|minicurso|treinamento|evento|seminário|seminario)?\s*"
        r"(?:de|em|:)?\s*(.{8,140})",
        re.IGNORECASE,
    ),
    re.compile(r"certific(?:a|amos)[^.]{0,80}?(.{8,140})", re.IGNORECASE),
)

BAD_LINE = re.compile(
    r"(cpf|cnpj|rg\b|declaramos|para os devidos fins|carga hor[aá]ria|"
    r"assinatura|www\.|https?://|@|telefone|whatsapp)",
    re.IGNORECASE,
)

INSTITUTION = re.compile(
    r"(universidade|instituto|faculdade|escola|centro universit[aá]rio|"
    r"senai|senac|sebrae|alura|dio|mimo|canva|udemy|coursera)",
    re.IGNORECASE,
)

KIND_HINTS = (
    ("mba", "mba"),
    ("aperfei", "aperfeicoamento"),
    ("extens", "extensao"),
    ("minicurso", "minicurso"),
    ("palestra", "palestra"),
    ("semin", "seminario"),
    ("congress", "congresso"),
    ("oficina", "oficina"),
    ("monitor", "monitoria"),
    ("idioma|ingl[eê]s|espanhol", "idioma"),
)


def run_text(cmd: list[str], timeout: int = 90) -> str:
    try:
        result = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)
        return result.stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def pdf_text(path: Path, pages: int) -> str:
    if shutil.which("pdftotext") is None:
        return ""
    return run_text(["pdftotext", "-layout", "-l", str(pages), str(path), "-"])


def tesseract_text(image: Path) -> str:
    text = run_text(["tesseract", str(image), "stdout", "-l", "por"], timeout=120)
    if len(lattes.clean_text(text)) < 20:
        text = run_text(["tesseract", str(image), "stdout"], timeout=120)
    return text


def ocr_pdf(path: Path, pages: int) -> str:
    if not shutil.which("pdftoppm") or not shutil.which("tesseract"):
        return ""
    chunks: list[str] = []
    with tempfile.TemporaryDirectory(prefix="lattes-ocr-") as folder:
        prefix = Path(folder) / "page"
        run_text(
            [
                "pdftoppm",
                "-r",
                "150",
                "-png",
                "-f",
                "1",
                "-l",
                str(pages),
                str(path),
                str(prefix),
            ]
        )
        for image in sorted(Path(folder).glob("page*.png")):
            chunks.append(tesseract_text(image))
    return "\n".join(chunks)


def ocr_image(path: Path) -> str:
    if not shutil.which("tesseract"):
        return ""
    return tesseract_text(path)


def guess_title_candidates(text: str) -> list[str]:
    candidates: list[str] = []
    for pattern in TITLE_PATTERNS:
        for match in pattern.finditer(text):
            value = lattes.clean_text(match.group(1))
            value = re.split(
                r"\b(com carga|com dura|no per[ií]odo|entre|durante|promovido|realizado)\b",
                value,
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0].strip(" .,-:;")
            if 8 <= len(value) <= 140 and value.lower() not in candidates:
                candidates.append(value)

    lines = [lattes.clean_text(line) for line in text.splitlines()]
    lines = [line for line in lines if 8 <= len(line) <= 160 and not BAD_LINE.search(line)]
    for line in lines[:25]:
        if line.lower() in {"certificado", "declaração", "declaracao", "certificamos que"}:
            continue
        if line not in candidates:
            candidates.append(line)
    return candidates[:5]


def guess_year(text: str) -> int | None:
    current = dt.date.today().year
    years = [
        int(match.group(1))
        for match in re.finditer(r"\b(19\d{2}|20\d{2})\b", text)
    ]
    years = [year for year in years if 1950 <= year <= current + 1]
    return max(years) if years else None


def guess_hours(text: str) -> int | None:
    match = re.search(r"(\d{1,3})\s*(?:h\b|hs\b|horas?)", text, re.IGNORECASE)
    return int(match.group(1)) if match else None


def guess_kind(text: str) -> str:
    lowered = text.lower()
    for needle, kind in KIND_HINTS:
        if re.search(needle, lowered):
            return kind
    return "outro"


def guess_institution(text: str) -> str | None:
    for line in text.splitlines():
        line = lattes.clean_text(line)
        if 8 <= len(line) <= 120 and INSTITUTION.search(line):
            return line
    return None


def extract(path: Path, pages: int) -> dict:
    suffix = path.suffix.lower()
    text = ""
    engine = "none"
    if suffix == ".pdf":
        text = pdf_text(path, pages)
        engine = "pdftotext"
        if len(lattes.clean_text(text)) < 40:
            text = ocr_pdf(path, pages)
            engine = "ocr"
    elif suffix in SUFFIXES:
        text = ocr_image(path)
        engine = "ocr"

    compact = lattes.clean_text(text)
    titles = guess_title_candidates(text)
    return {
        "file": str(path),
        "kind": suffix.lstrip("."),
        "engine": engine,
        "text_chars": len(compact),
        "title": titles[0] if titles else None,
        "title_candidates": titles,
        "year": guess_year(text),
        "hours": guess_hours(text),
        "kind_guess": guess_kind(text),
        "institution": guess_institution(text),
        "needs_review": engine == "none" or not titles,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="pasta (ou arquivo) de certificados")
    parser.add_argument("--out", type=Path, default=Path("catalog.json"))
    parser.add_argument("--pages", type=int, default=3, help="páginas lidas por PDF")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.path.is_dir():
        files = sorted(
            path
            for path in args.path.rglob("*")
            if path.is_file() and path.suffix.lower() in SUFFIXES
        )
    else:
        files = [args.path]
    if args.limit:
        files = files[: args.limit]

    documents = [extract(path, args.pages) for path in files]
    report = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "root": str(args.path),
        "documents": documents,
        "summary": {
            "files": len(documents),
            "with_text": sum(1 for doc in documents if doc["text_chars"] >= 40),
            "ocr": sum(1 for doc in documents if doc["engine"] == "ocr"),
            "needs_review": sum(1 for doc in documents if doc["needs_review"]),
        },
    }

    lattes.dump_json(args.out, report)
    if args.json:
        lattes.print_json(report)
    else:
        print(
            f"{len(documents)} arquivo(s)  |  com texto: {report['summary']['with_text']}"
            f"  |  OCR: {report['summary']['ocr']}"
            f"  |  revisar: {report['summary']['needs_review']}"
        )
        for doc in documents:
            print(
                f"  [{doc['engine'] or 'sem texto'}] {Path(doc['file']).name}"
                f" — {doc['title'] or '(título não detectado)'}"
                f" {doc['year'] or ''}"
            )
        print(f"\nJSON: {args.out}")
        if report["summary"]["needs_review"]:
            print("Revise os marcados: OCR/PDF sem texto não é confiável.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
