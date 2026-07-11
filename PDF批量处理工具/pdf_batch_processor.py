#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF批量处理工具 v1.0
功能：批量提取PDF文本、合并多个PDF、拆分PDF、提取表格
依赖：pip install PyMuPDF pdfplumber
作者：maiqiu@coze.email
"""

import os
import sys
import argparse
from pathlib import Path

try:
    import fitz # PyMuPDF
except ImportError:
    print("请先安装依赖：pip install PyMuPDF pdfplumber")
    sys.exit(1)

def extract_text(input_dir, output_dir=None):
    """批量提取PDF文本"""
    if output_dir is None:
        output_dir = os.path.join(input_dir, "提取文本")
    os.makedirs(output_dir, exist_ok=True)

    pdf_files = list(Path(input_dir).glob("*.pdf"))
    if not pdf_files:
        print(f"未在 {input_dir} 中找到PDF文件")
        return

    for pdf_path in pdf_files:
        try:
            doc = fitz.open(str(pdf_path))
            text = ""
            for page in doc:
                text += page.get_text()
            doc.close()

            output_file = os.path.join(output_dir, pdf_path.stem + ".txt")
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"✓ 已提取：{pdf_path.name} → {output_file} ({len(text)}字符)")
        except Exception as e:
            print(f"✗ 提取失败 {pdf_path.name}：{e}")

def merge_pdfs(input_dir, output_file=None):
    """合并多个PDF为一个"""
    if output_file is None:
        output_file = os.path.join(input_dir, "合并结果.pdf")

    pdf_files = sorted(Path(input_dir).glob("*.pdf"))
    if not pdf_files:
        print(f"未在 {input_dir} 中找到PDF文件")
        return

    merged = fitz.open()
    for pdf_path in pdf_files:
        try:
            doc = fitz.open(str(pdf_path))
            merged.insert_pdf(doc)
            doc.close()
            print(f"✓ 已合并：{pdf_path.name}")
        except Exception as e:
            print(f"✗ 合并失败 {pdf_path.name}：{e}")

    merged.save(output_file)
    merged.close()
    print(f"\n✅ 合并完成，共 {len(pdf_files)} 个文件 → {output_file}")

def split_pdf(input_file, output_dir=None, pages_per_file=None):
    """拆分PDF为多个小文件"""
    if output_dir is None:
        output_dir = os.path.join(os.path.dirname(input_file), "拆分结果")
    os.makedirs(output_dir, exist_ok=True)

    try:
        doc = fitz.open(input_file)
        total = len(doc)

        if pages_per_file:
            part = 1
            for start in range(0, total, pages_per_file):
                end = min(start + pages_per_file, total)
                new_doc = fitz.open()
                new_doc.insert_pdf(doc, from_page=start, to_page=end-1)
                output_file = os.path.join(output_dir, f"{Path(input_file).stem}_第{part}部分.pdf")
                new_doc.save(output_file)
                new_doc.close()
                print(f"✓ 已拆分：第{start+1}-{end}页 → {output_file}")
                part += 1
        else:
            for i in range(total):
                new_doc = fitz.open()
                new_doc.insert_pdf(doc, from_page=i, to_page=i)
                output_file = os.path.join(output_dir, f"{Path(input_file).stem}_第{i+1}页.pdf")
                new_doc.save(output_file)
                new_doc.close()
                print(f"✓ 已拆分：第{i+1}页 → {output_file}")

        doc.close()
        print(f"\n✅ 拆分完成，共 {total} 页")
    except Exception as e:
        print(f"✗ 拆分失败：{e}")

def extract_tables(input_dir, output_dir=None):
    try:
        import pdfplumber
    except ImportError:
        print("提取表格需要安装 pdfplumber：pip install pdfplumber")
        return

    if output_dir is None:
        output_dir = os.path.join(input_dir, "提取表格")
    os.makedirs(output_dir, exist_ok=True)

    import csv
    pdf_files = list(Path(input_dir).glob("*.pdf"))
    if not pdf_files:
        print(f"未在 {input_dir} 中找到PDF文件")
        return

    for pdf_path in pdf_files:
        try:
            with pdfplumber.open(str(pdf_path)) as pdf:
                tables_found = 0
                for page_num, page in enumerate(pdf.pages, 1):
                    tables = page.extract_tables()
                    for table_num, table in enumerate(tables, 1):
                        csv_file = os.path.join(output_dir, f"{pdf_path.stem}_第{page_num}页_表{table_num}.csv")
                        with open(csv_file, "w", newline="", encoding="utf-8-sig") as f:
                            writer = csv.writer(f)
                            for row in table:
                                writer.writerow(row)
                        tables_found += 1
                print(f"✓ {pdf_path.name}：提取到 {tables_found} 个表格")
        except Exception as e:
            print(f"✗ 提取失败 {pdf_path.name}：{e}")

def main():
    parser = argparse.ArgumentParser(description="PDF批量处理工具")
    parser.add_argument("command", choices=["text", "merge", "split", "tables"],
                        help="操作：text=提取文本, merge=合并, split=拆分, tables=提取表格")
    parser.add_argument("-i", "--input", required=True, help="输入文件或目录")
    parser.add_argument("-o", "--output", help="输出目录或文件")
    parser.add_argument("-p", "--pages", type=int, help="拆分时每份页数")
    args = parser.parse_args()

    if args.command == "text":
        extract_text(args.input, args.output)
    elif args.command == "merge":
        merge_pdfs(args.input, args.output)
    elif args.command == "split":
        split_pdf(args.input, args.output, args.pages)
    elif args.command == "tables":
        extract_tables(args.input, args.output)

if __name__ == "__main__":
    main()
