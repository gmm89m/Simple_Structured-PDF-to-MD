#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
PDF to Markdown using pymupdf4llm (with optional OCR via Tesseract).
Extracts headings, tables, lists, and preserves structure.
"""

import os
import sys
import tempfile
from typing import List, Optional

import fitz  # PyMuPDF
import pymupdf4llm

# ------------------------------------------------------------
# 1. PDF helpers
# ------------------------------------------------------------

def get_pdf_page_count(pdf_path: str) -> int:
    try:
        doc = fitz.open(pdf_path)
        count = len(doc)
        doc.close()
        return count
    except Exception as e:
        print(f"PDF error: {e}")
        sys.exit(1)

def extract_pages_to_temp_pdf(pdf_path: str, page_indices: List[int]) -> str:
    src_doc = fitz.open(pdf_path)
    temp_doc = fitz.open()
    for idx in sorted(page_indices):
        temp_doc.insert_pdf(src_doc, from_page=idx, to_page=idx)
    fd, temp_path = tempfile.mkstemp(suffix=".pdf", prefix="pymupdf_extract_")
    os.close(fd)
    temp_doc.save(temp_path)
    temp_doc.close()
    src_doc.close()
    return temp_path

# ------------------------------------------------------------
# 2. Конвертация через pymupdf4llm
# ------------------------------------------------------------

def convert_pdf_to_md(
    pdf_path: str,
    output_md_path: str,
    page_indices: Optional[List[int]] = None,
    use_ocr: bool = False,
) -> None:
    total_pages = get_pdf_page_count(pdf_path)

    if page_indices is not None and len(page_indices) < total_pages:
        temp_pdf = extract_pages_to_temp_pdf(pdf_path, page_indices)
        own_temp = True
    else:
        temp_pdf = pdf_path
        own_temp = False

    try:
        print("Converting via pymupdf4llm...")
        # Параметры:
        # - page_chunks=False – возвращаем единый текст, а не список по страницам
        # - write_images=False – не сохраняем изображения отдельно
        # - dpi=200 – разрешение для OCR (если используется)
        # - ocr=use_ocr – включает OCR через Tesseract (если установлен)
        md_text = pymupdf4llm.to_markdown(
            temp_pdf,
            page_chunks=False,
            write_images=False,
            dpi=200,
            ocr=use_ocr,
        )

        # Проверяем тип возвращаемого значения
        if isinstance(md_text, list):
            # Если всё-таки вернулся список, объединяем
            md_text = "\n\n".join(md_text)

        with open(output_md_path, "w", encoding="utf-8") as f:
            f.write(md_text)

        print(f"Markdown is saved at {output_md_path}")
    except Exception as e:
        print(f"Error while converting: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        if own_temp and os.path.exists(temp_pdf):
            os.remove(temp_pdf)

# ------------------------------------------------------------
# 3. Интерактивный ввод
# ------------------------------------------------------------

def get_user_input() -> dict:
    print("=== PDF to Markdown (pymupdf4llm) ===\n")

    pdf_path = input("Path to PDF: ").strip()
    if not os.path.isfile(pdf_path):
        print(f"File is not found: {pdf_path}")
        sys.exit(1)

    total_pages = get_pdf_page_count(pdf_path)
    print(f"Total pages: {total_pages}")

    while True:
        choice = input("Select pages (e.g. 5, 12-15, all): ").strip().lower()
        if choice == "all":
            page_indices = None
            break
        else:
            selected = set()
            parts = choice.split(",")
            valid = True
            for part in parts:
                part = part.strip()
                if "-" in part:
                    try:
                        start, end = part.split("-")
                        start = int(start.strip()) - 1
                        end = int(end.strip()) - 1
                        if start < 0 or end >= total_pages or start > end:
                            print(f"Incorrect range: {part}")
                            valid = False
                            break
                        for i in range(start, end + 1):
                            selected.add(i)
                    except ValueError:
                        print(f"Incorrect range: {part}")
                        valid = False
                        break
                else:
                    try:
                        num = int(part) - 1
                        if num < 0 or num >= total_pages:
                            print(f"Page {num+1} is out of allowed range (1-{total_pages})")
                            valid = False
                            break
                        selected.add(num)
                    except ValueError:
                        print(f"Incorrect number: {part}")
                        valid = False
                        break
            if valid and selected:
                page_indices = sorted(selected)
                break
            else:
                print("Try again.")

    output_path = input("Path to save .md file: ").strip()
    if not output_path:
        output_path = "pymupdf_result.md"
    elif not output_path.endswith(".md"):
        output_path += ".md"

    use_ocr_input = input("Use OCR for converting scans? (y/n, default n): ").strip().lower()
    use_ocr = use_ocr_input == 'y'

    return {
        "pdf_path": pdf_path,
        "page_indices": page_indices,
        "output_path": output_path,
        "use_ocr": use_ocr,
    }

# ------------------------------------------------------------
# 4. Главная функция
# ------------------------------------------------------------

def main():
    params = get_user_input()
    convert_pdf_to_md(
        pdf_path=params["pdf_path"],
        output_md_path=params["output_path"],
        page_indices=params["page_indices"],
        use_ocr=params["use_ocr"],
    )

if __name__ == "__main__":
    main()