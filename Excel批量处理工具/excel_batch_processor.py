#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Excel批量处理工具 v1.0
功能：多Excel文件合并 + 数据清洗 + 汇总报告
"""
import os
import pandas as pd
from pathlib import Path

def merge_excel_files(input_dir, output_file, file_pattern="*.xlsx"):
    files = list(Path(input_dir).glob(file_pattern))
    if not files:
        return "未找到匹配的Excel文件"
    dfs = []
    for f in files:
        df = pd.read_excel(f)
        df['来源文件'] = f.name
        dfs.append(df)
    result = pd.concat(dfs, ignore_index=True)
    result.to_excel(output_file, index=False)
    return f"合并完成，共处理 {{len(files)}} 个文件，输出到 {{output_file}}"

if __name__ == "__main__":
    import sys
    input_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    output_file = sys.argv[2] if len(sys.argv) > 2 else "merged_output.xlsx"
    print(merge_excel_files(input_dir, output_file))
