#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据清洗工具 v1.0
功能：数据去重、空值处理、格式标准化、异常值检测、导出
适用场景：CSV/Excel 数据预处理、数据质量检查
作者：maiqiu@coze.email
"""

import os
import sys
import re
import argparse
from pathlib import Path
from datetime import datetime

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False
    print("请先安装 pandas：pip install pandas openpyxl")

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

class DataCleaner:
    def __init__(self, input_path, output_dir=None):
        self.input_path = Path(input_path)
        self.output_dir = Path(output_dir) if output_dir else self.input_path.parent / "cleaned_output"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.stats = {
            "total_rows": 0,
            "duplicates_removed": 0,
            "empty_rows_removed": 0,
            "nulls_filled": 0,
            "outliers_removed": 0,
            "format_fixed": 0,
        }

    def log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {message}")

    def load_data(self):
        ext = self.input_path.suffix.lower()
        self.log(f"加载数据: {self.input_path}")
        if ext == '.csv':
            encodings = ['utf-8', 'utf-8-sig', 'gbk', 'gb2312', 'latin-1']
            for enc in encodings:
                try:
                    df = pd.read_csv(self.input_path, encoding=enc)
                    self.log(f"读取CSV成功（编码：{enc}）")
                    break
                except (UnicodeDecodeError, Exception):
                    continue
            else:
                df = pd.read_csv(self.input_path, encoding='utf-8', errors='replace')
                self.log("使用 UTF-8 读取，部分字符可能被替换")
        elif ext in ('.xlsx', '.xls'):
            df = pd.read_excel(self.input_path, engine='openpyxl' if ext == '.xlsx' else 'xlrd')
        else:
            raise ValueError(f"不支持的文件格式：{ext}")
        self.stats["total_rows"] = len(df)
        self.log(f"加载数据：{len(df)} 行 × {len(df.columns)} 列")
        self.log(f"列名：{', '.join(df.columns.tolist())}")
        return df

    def remove_duplicates(self, df, subset=None, keep='first'):
        before = len(df)
        df = df.drop_duplicates(subset=subset, keep=keep)
        removed = before - len(df)
        self.stats["duplicates_removed"] = removed
        self.log(f"去重完成：移除 {removed} 条重复行")
        return df

    def remove_empty_rows(self, df, how='any', thresh=None):
        before = len(df)
        if thresh:
            df = df.dropna(thresh=thresh)
        else:
            df = df.dropna(how=how)
        removed = before - len(df)
        self.stats["empty_rows_removed"] = removed
        self.log(f"删除空行：移除 {removed} 行")
        return df

    def fill_nulls(self, df, strategy='auto', fill_value=None, columns=None):
        target_cols = columns if columns else df.columns
        null_counts = df[target_cols].isnull().sum()
        null_cols = null_counts[null_counts > 0]
        if len(null_cols) == 0:
            self.log("无缺失值需要填充")
            return df
        self.log(f"发现缺失值列：{null_cols.to_dict()}")
        for col in null_cols.index:
            if fill_value is not None:
                df[col] = df[col].fillna(fill_value)
            elif strategy == 'auto':
                if df[col].dtype in ('object', 'str'):
                    df[col] = df[col].fillna('未知')
                elif df[col].dtype in ('int64', 'float64'):
                    df[col] = df[col].fillna(df[col].median())
                elif df[col].dtype == 'datetime64[ns]':
                    df[col] = df[col].fillna(method='ffill')
                else:
                    df[col] = df[col].fillna(method='ffill')
            elif strategy == 'mean':
                df[col] = df[col].fillna(df[col].mean())
            elif strategy == 'median':
                df[col] = df[col].fillna(df[col].median())
            elif strategy == 'mode':
                df[col] = df[col].fillna(df[col].mode()[0] if len(df[col].mode()) > 0 else '')
            elif strategy == 'ffill':
                df[col] = df[col].fillna(method='ffill')
            elif strategy == 'bfill':
                df[col] = df[col].fillna(method='bfill')
        filled = null_counts.sum()
        self.stats["nulls_filled"] = filled
        self.log(f"填充缺失值：共填充 {filled} 个空值")
        return df

    def clean_whitespace(self, df, columns=None):
        target_cols = columns if columns else df.select_dtypes(include=['object']).columns
        count = 0
        for col in target_cols:
            if col in df.columns:
                df[col] = df[col].str.strip().str.replace(r'\s+', ' ', regex=True)
                count += 1
        self.log(f"清理 {count} 列的空格和特殊字符")
        return df

    def standardize_date(self, df, columns=None, date_format='%Y-%m-%d'):
        target_cols = columns if columns else df.select_dtypes(include=['datetime64', 'object']).columns
        fixed = 0
        for col in target_cols:
            if col in df.columns:
                try:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
                    if date_format:
                        df[col] = df[col].dt.strftime(date_format)
                    fixed += 1
                except:
                    pass
        self.stats["format_fixed"] += fixed
        self.log(f"标准化 {fixed} 列的日期格式")
        return df

    def standardize_number(self, df, columns=None):
        target_cols = columns if columns else df.select_dtypes(include=['object']).columns
        fixed = 0
        for col in target_cols:
            if col in df.columns:
                sample = df[col].dropna()
                if len(sample) > 0 and sample.iloc[0] and isinstance(sample.iloc[0], str):
                    if re.search(r'[¥$€￥,.\-]', sample.iloc[0]):
                        df[col] = df[col].astype(str).str.replace(r'[¥$€￥,，\s]', '', regex=True)
                        df[col] = pd.to_numeric(df[col], errors='coerce')
                        fixed += 1
        self.stats["format_fixed"] += fixed
        self.log(f"标准化 {fixed} 列的数字格式")
        return df

    def remove_outliers(self, df, columns=None, method='iqr', threshold=1.5):
        target_cols = columns if columns else df.select_dtypes(include=['float64', 'int64']).columns
        before = len(df)
        for col in target_cols:
            if col in df.columns:
                if method == 'iqr':
                    Q1 = df[col].quantile(0.25)
                    Q3 = df[col].quantile(0.75)
                    IQR = Q3 - Q1
                    lower = Q1 - threshold * IQR
                    upper = Q3 + threshold * IQR
                    df = df[(df[col] >= lower) & (df[col] <= upper)]
        removed = before - len(df)
        self.stats["outliers_removed"] = removed
        self.log(f"移除异常值：移除 {removed} 行（方法：{method}）")
        return df

    def split_column(self, df, column, delimiter=',', new_column_names=None):
        if column not in df.columns:
            self.log(f"列不存在：{column}")
            return df
        split_data = df[column].astype(str).str.split(delimiter, expand=True)
        if new_column_names:
            split_data.columns = new_column_names[:len(split_data.columns)]
        else:
            split_data.columns = [f"{column}_{i+1}" for i in range(split_data.columns)]
        df = pd.concat([df, split_data], axis=1)
        self.log(f"拆分列 '{column}' 为 {len(split_data.columns)} 列")
        return df

    def merge_columns(self, df, columns, new_column_name, delimiter=' ', drop_original=False):
        if all(col in df.columns for col in columns):
            df[new_column_name] = df[columns].astype(str).agg(delimiter.join, axis=1)
            if drop_original:
                df = df.drop(columns=columns)
            self.log(f"合并 {len(columns)} 列为 '{new_column_name}'")
        return df

    def filter_by_condition(self, df, condition_str):
        try:
            filtered = df.query(condition_str)
            self.log(f"筛选条件：{condition_str} → 保留 {len(filtered)} 行")
            return filtered
        except Exception as e:
            self.log(f"筛选失败：{e}")
            return df

    def sort_data(self, df, columns, ascending=True):
        df = df.sort_values(by=columns, ascending=ascending)
        self.log(f"按 {columns} 排序完成")
        return df

    def save_data(self, df, filename=None, format='csv'):
        if filename:
            output_path = self.output_dir / filename
        else:
            stem = self.input_path.stem
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.output_dir / f"{stem}_cleaned_{timestamp}.{format}"
        if format == 'csv':
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
        elif format == 'xlsx':
            df.to_excel(output_path, index=False, engine='openpyxl')
        elif format == 'json':
            df.to_json(output_path, orient='records', force_ascii=False, indent=2)
        self.log(f"保存完成：{output_path}（{len(df)} 行 × {len(df.columns)} 列）")
        return output_path

    def generate_report(self, df, output_path=None):
        if not output_path:
            output_path = self.output_dir / f"data_quality_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        report = []
        report.append("# 数据质量报告\n")
        report.append(f"**生成时间：** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        report.append(f"**源文件：** {self.input_path}\n")
        report.append(f"**数据规模：** {len(df)} 行 × {len(df.columns)} 列\n")
        report.append("---\n")
        report.append("## 1. 基本统计\n")
        report.append("| 指标 | 值 |")
        report.append("|------|-----|")
        report.append(f"| 总行数 | {len(df)} |")
        report.append(f"| 总列数 | {len(df.columns)} |")
        report.append(f"| 重复行数 | {self.stats['duplicates_removed']} |")
        report.append(f"| 空行移除 | {self.stats['empty_rows_removed']} |")
        report.append(f"| 缺失值填充 | {self.stats['nulls_filled']} |")
        report.append(f"| 异常值移除 | {self.stats['outliers_removed']} |")
        report.append(f"| 格式修复 | {self.stats['format_fixed']} |\n")
        report.append("## 2. 列信息\n")
        report.append("| 列名 | 类型 | 非空数 | 空值率 | 唯一值 | 样例值 |")
        report.append("|------|------|--------|--------|--------|--------|")
        for col in df.columns:
            non_null = df[col].count()
            null_rate = (1 - non_null / len(df)) * 100 if len(df) > 0 else 0
            unique = df[col].nunique()
            sample = str(df[col].iloc[0])[:30] if len(df) > 0 else ''
            report.append(f"| {col} | {df[col].dtype} | {non_null} | {null_rate:.1f}% | {unique} | {sample} |")
        report.append("")
        report.append("---\n")
        report.append("## 3. 清洗操作摘要\n")
        report.append(f"- **去重：** 移除 {self.stats['duplicates_removed']} 条重复行")
        report.append(f"- **空行处理：** 移除 {self.stats['empty_rows_removed']} 条空行")
        report.append(f"- **缺失值：** 填充 {self.stats['nulls_filled']} 个空值")
        report.append(f"- **异常值：** 移除 {self.stats['outliers_removed']} 条异常行")
        report.append(f"- **格式修复：** 修复 {self.stats['format_fixed']} 个格式问题\n")
        report.append("---\n")
        report.append("*报告由 DataCleaner 自动生成*\n")
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report))
        self.log(f"数据质量报告已生成：{output_path}")
        return output_path

def main():
    parser = argparse.ArgumentParser(
        description="数据清洗工具 - 去重/格式化/填充/标准化",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例：
  python data_cleaner.py data.csv --auto
  python data_cleaner.py data.csv --deduplicate --fill-nulls --fill-strategy median
  python data_cleaner.py data.xlsx --standardize-date --standardize-number
  python data_cleaner.py data.csv --filter "销量 > 100" --sort 销量
  python data_cleaner.py data.csv --auto --report
        """
    )
    parser.add_argument("input", help="输入文件路径（CSV/Excel）")
    parser.add_argument("-o", "--output", help="输出目录")
    parser.add_argument("--auto", action="store_true", help="全自动清洗模式")
    parser.add_argument("--deduplicate", action="store_true", help="去重")
    parser.add_argument("--dedup-subset", help="去重依据列（逗号分隔）")
    parser.add_argument("--remove-empty", action="store_true", help="删除空行")
    parser.add_argument("--fill-nulls", action="store_true", help="填充缺失值")
    parser.add_argument("--fill-strategy", default="auto", choices=["auto", "mean", "median", "mode", "ffill", "bfill"], help="填充策略")
    parser.add_argument("--fill-value", help="自定义填充值")
    parser.add_argument("--clean-whitespace", action="store_true", help="清理空格")
    parser.add_argument("--standardize-date", action="store_true", help="标准化日期")
    parser.add_argument("--standardize-number", action="store_true", help="标准化数字")
    parser.add_argument("--remove-outliers", action="store_true", help="移除异常值")
    parser.add_argument("--outlier-method", default="iqr", choices=["iqr", "zscore"], help="异常值检测方法")
    parser.add_argument("--filter", help="筛选条件（如：'销量 > 100'）")
    parser.add_argument("--sort", help="排序列名")
    parser.add_argument("--sort-asc", action="store_true", help="升序排序")
    parser.add_argument("--report", action="store_true", help="生成数据质量报告")
    parser.add_argument("--format", default="csv", choices=["csv", "xlsx", "json"], help="输出格式")

    args = parser.parse_args()
    if not os.path.exists(args.input):
        print(f"文件不存在：{args.input}")
        return

    cleaner = DataCleaner(args.input, args.output)
    df = cleaner.load_data()

    if args.auto:
        df = cleaner.remove_duplicates(df)
        df = cleaner.remove_empty_rows(df)
        df = cleaner.clean_whitespace(df)
        df = cleaner.fill_nulls(df, strategy='auto')
        df = cleaner.standardize_date(df)
        df = cleaner.standardize_number(df)
    else:
        if args.deduplicate:
            subset = args.dedup_subset.split(',') if args.dedup_subset else None
            df = cleaner.remove_duplicates(df, subset=subset)
        if args.remove_empty:
            df = cleaner.remove_empty_rows(df)
        if args.fill_nulls:
            df = cleaner.fill_nulls(df, strategy=args.fill_strategy, fill_value=args.fill_value)
        if args.clean_whitespace:
            df = cleaner.clean_whitespace(df)
        if args.standardize_date:
            df = cleaner.standardize_date(df)
        if args.standardize_number:
            df = cleaner.standardize_number(df)
        if args.remove_outliers:
            df = cleaner.remove_outliers(df, method=args.outlier_method)
        if args.filter:
            df = cleaner.filter_by_condition(df, args.filter)
        if args.sort:
            df = cleaner.sort_data(df, args.sort, ascending=args.sort_asc)

    output_path = cleaner.save_data(df, format=args.format)
    if args.report:
        cleaner.generate_report(df, output_path.with_suffix('.md'))
    print(f"\n清洗完成！输出文件：{output_path}")
    print(f"原始数据：{cleaner.stats['total_rows']} 行 → 清洗后：{len(df)} 行")

if __name__ == "__main__":
    main()
