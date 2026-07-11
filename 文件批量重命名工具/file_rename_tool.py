#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件批量重命名工具 v1.0
功能：批量重命名文件（添加前缀/后缀/替换文字/编号）
作者：maiqiu@coze.email
适用：照片整理、文档归档、素材管理等场景
"""

import os
import re
import sys
from datetime import datetime

def batch_rename(folder_path=".", prefix="", suffix="",
                 old_text="", new_text="", add_number=False,
                 start_num=1, digits=3, ext_filter=None,
                 preview=True):
    print(f"扫描目录: {os.path.abspath(folder_path)}")
    files = os.listdir(folder_path)
    target_files = []
    for f in files:
        full_path = os.path.join(folder_path, f)
        if os.path.isfile(full_path):
            if ext_filter:
                ext = os.path.splitext(f)[1].lower()
                if ext not in ext_filter:
                    continue
            target_files.append(f)
    if not target_files:
        print("未找到符合条件的文件")
        return []
    target_files.sort()
    print(f"找到 {len(target_files)} 个文件")
    rename_plan = []
    for i, filename in enumerate(target_files):
        name, ext = os.path.splitext(filename)
        new_name = name
        if old_text and new_text is not None:
            new_name = new_name.replace(old_text, new_text)
        if prefix:
            new_name = prefix + new_name
        if suffix:
            new_name = new_name + suffix
        if add_number:
            num = start_num + i
            new_name = f"{new_name}_{str(num).zfill(digits)}"
        new_filename = new_name + ext
        rename_plan.append({'old': filename, 'new': new_filename, 'path': os.path.join(folder_path, new_filename)})
    if preview:
        print(f"\n预览（共 {len(rename_plan)} 个文件将重命名）：")
        for item in rename_plan[:10]:
            print(f"  {item['old']} → {item['new']}")
        if len(rename_plan) > 10:
            print(f"  ... 还有 {len(rename_plan)-10} 个文件")
        print(f"\n执行命令：batch_rename(preview=False) 执行重命名")
    else:
        success = 0
        errors = []
        for item in rename_plan:
            try:
                old_path = os.path.join(folder_path, item['old'])
                new_path = item['path']
                if os.path.exists(new_path):
                    base, ext = os.path.splitext(new_path)
                    counter = 1
                    while os.path.exists(f"{base}_{counter}{ext}"):
                        counter += 1
                    new_path = f"{base}_{counter}{ext}"
                    item['new'] = os.path.basename(new_path)
                os.rename(old_path, new_path)
                success += 1
                print(f"  {item['old']} → {item['new']}")
            except Exception as e:
                errors.append(f"{item['old']}: {e}")
                print(f"  {item['old']}: {e}")
        print(f"\n重命名完成！成功 {success}/{len(rename_plan)} 个文件")
        if errors:
            print(f"失败 {len(errors)} 个：")
            for err in errors:
                print(f"  {err}")
    return rename_plan

def add_date_prefix(folder_path=".", date_format="%Y%m%d", ext_filter=None, preview=True):
    print(f"按日期重命名: {os.path.abspath(folder_path)}")
    files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
    if ext_filter:
        files = [f for f in files if os.path.splitext(f)[1].lower() in ext_filter]
    files.sort()
    print(f"找到 {len(files)} 个文件")
    rename_plan = []
    for filename in files:
        full_path = os.path.join(folder_path, filename)
        mtime = os.path.getmtime(full_path)
        date_str = datetime.fromtimestamp(mtime).strftime(date_format)
        name, ext = os.path.splitext(filename)
        new_name = f"{date_str}_{name}{ext}"
        rename_plan.append({'old': filename, 'new': new_name})
    if preview:
        print(f"\n预览：")
        for item in rename_plan[:10]:
            print(f"  {item['old']} → {item['new']}")
        if len(rename_plan) > 10:
            print(f"  ... 还有 {len(rename_plan)-10} 个文件")
    else:
        success = 0
        for item in rename_plan:
            try:
                old_path = os.path.join(folder_path, item['old'])
                new_path = os.path.join(folder_path, item['new'])
                os.rename(old_path, new_path)
                success += 1
            except Exception as e:
                print(f"  {item['old']}: {e}")
        print(f"\n完成！成功 {success}/{len(files)} 个文件")
    return rename_plan

def remove_spaces(folder_path=".", replacement="_", ext_filter=None, preview=True):
    print(f"移除空格: {os.path.abspath(folder_path)}")
    files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
    if ext_filter:
        files = [f for f in files if os.path.splitext(f)[1].lower() in ext_filter]
    files.sort()
    rename_plan = []
    for filename in files:
        new_name = filename.replace(" ", replacement)
        if new_name != filename:
            rename_plan.append({'old': filename, 'new': new_name})
    if not rename_plan:
        print("没有包含空格的文件")
        return []
    print(f"找到 {len(rename_plan)} 个包含空格的文件")
    if preview:
        print(f"\n预览：")
        for item in rename_plan[:10]:
            print(f"  {item['old']} → {item['new']}")
        if len(rename_plan) > 10:
            print(f"  ... 还有 {len(rename_plan)-10} 个文件")
    else:
        success = 0
        for item in rename_plan:
            try:
                os.rename(os.path.join(folder_path, item['old']), os.path.join(folder_path, item['new']))
                success += 1
            except Exception as e:
                print(f"  {item['old']}: {e}")
        print(f"\n完成！成功 {success}/{len(rename_plan)} 个文件")
    return rename_plan

def main():
    print("=" * 50)
    print("文件批量重命名工具 v1.0")
    print("=" * 50)
    print()
    print("可用功能：")
    print(" 1. 批量重命名（添加前缀/后缀/替换/编号）")
    print(" 2. 按日期添加前缀")
    print(" 3. 移除文件名中的空格")
    print()
    print("使用示例：")
    print(" batch_rename(add_number=True, ext_filter=['.jpg', '.png'])")
    print(" batch_rename(old_text='旧文字', new_text='新文字')")
    print(" add_date_prefix(ext_filter=['.jpg', '.png'])")
    print()
    print("定制需求请联系: maiqiu@coze.email")

if __name__ == "__main__":
    main()
