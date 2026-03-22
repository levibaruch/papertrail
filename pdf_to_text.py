#!/usr/bin/env python3
"""
pdf_to_text.py — Convert a folder of PDFs to plain text files.

Usage:
    python pdf_to_text.py <input_dir> [output_dir]

Arguments:
    input_dir   Folder containing PDF files (required)
    output_dir  Where to save .txt files (default: <input_dir>/plaintext)

Requirements:
    pip install pymupdf
"""

import sys
import pymupdf  # noqa: F401 — installs as pymupdf, imported as fitz
import fitz
from pathlib import Path


def convert(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(input_dir.glob("*.pdf"))

    if not pdfs:
        print(f"No PDFs found in: {input_dir}")
        return

    print(f"Found {len(pdfs)} PDFs → saving to: {output_dir}\n")
    errors = []

    for pdf_path in pdfs:
        out_path = output_dir / (pdf_path.stem + ".txt")
        try:
            doc = fitz.open(pdf_path)
            text = "\n".join(page.get_text() for page in doc)
            out_path.write_text(text, encoding="utf-8")
            print(f"  ✓  {pdf_path.name}")
        except Exception as e:
            print(f"  ✗  {pdf_path.name}: {e}")
            errors.append(pdf_path.name)

    print(f"\nDone. {len(pdfs) - len(errors)}/{len(pdfs)} converted.")
    if errors:
        print(f"Failed: {', '.join(errors)}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    input_dir = Path(sys.argv[1])
    if not input_dir.is_dir():
        print(f"Error: '{input_dir}' is not a directory.")
        sys.exit(1)

    output_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else input_dir / "plaintext"
    convert(input_dir, output_dir)
