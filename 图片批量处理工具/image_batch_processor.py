#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片批量处理工具 v1.0
功能：批量压缩、缩放、添加水印、格式转换、重命名、裁剪
适用场景：电商主图处理、产品图批量压缩、水印添加
作者：maiqiu@coze.email
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime
import json

try:
    from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
except ImportError:
    print("请先安装 Pillow 库：pip install Pillow")
    sys.exit(1)

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False
    print("建议安装 tqdm 显示进度条：pip install tqdm")

class ImageBatchProcessor:
    def __init__(self, input_dir, output_dir=None, log_file=None):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir) if output_dir else self.input_dir / "output"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = log_file or self.output_dir / "processing_log.txt"
        self.processed_count = 0
        self.skipped_count = 0
        self.error_count = 0
        self.errors = []
        self.supported_formats = ('.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp', '.tiff')

    def log(self, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_entry + '\n')
        print(log_entry)

    def get_images(self, recursive=False):
        images = []
        if recursive:
            for root, dirs, files in os.walk(self.input_dir):
                for f in files:
                    if f.lower().endswith(self.supported_formats):
                        images.append(Path(root) / f)
        else:
            for f in sorted(self.input_dir.iterdir()):
                if f.is_file() and f.suffix.lower() in self.supported_formats:
                    images.append(f)
        return sorted(images)

    def compress(self, quality=85, max_size=None, recursive=False):
        images = self.get_images(recursive)
        self.log(f"开始压缩：{len(images)} 个图片")
        iterator = tqdm(images) if HAS_TQDM else images
        for img_path in iterator:
            try:
                img = Image.open(img_path)
                if max_size:
                    img.thumbnail(max_size, Image.LANCZOS)
                output_path = self.output_dir / img_path.name
                if img_path.suffix.lower() in ('.jpg', '.jpeg'):
                    img.save(output_path, 'JPEG', quality=quality, optimize=True)
                elif img_path.suffix.lower() == '.png':
                    img.save(output_path, 'PNG', optimize=True)
                else:
                    img.save(output_path)
                self.processed_count += 1
            except Exception as e:
                self.error_count += 1
                self.errors.append(f"{img_path.name}: {e}")
        self.log(f"压缩完成：成功 {self.processed_count}，失败 {self.error_count}")

    def resize(self, width=None, height=None, ratio=None, recursive=False):
        images = self.get_images(recursive)
        self.log(f"开始缩放：{len(images)} 个图片")
        iterator = tqdm(images) if HAS_TQDM else images
        for img_path in iterator:
            try:
                img = Image.open(img_path)
                if ratio:
                    new_size = (int(img.width * ratio), int(img.height * ratio))
                elif width and height:
                    new_size = (width, height)
                elif width:
                    ratio_h = width / img.width
                    new_size = (width, int(img.height * ratio_h))
                elif height:
                    ratio_w = height / img.height
                    new_size = (int(img.width * ratio_w), height)
                else:
                    continue
                img_resized = img.resize(new_size, Image.LANCZOS)
                output_path = self.output_dir / img_path.name
                img_resized.save(output_path)
                self.processed_count += 1
            except Exception as e:
                self.error_count += 1
                self.errors.append(f"{img_path.name}: {e}")
        self.log(f"缩放完成：成功 {self.processed_count}，失败 {self.error_count}")

    def add_watermark(self, watermark_text, position='右下', opacity=128, font_size=36, recursive=False):
        images = self.get_images(recursive)
        self.log(f"开始添加水印：{len(images)} 个图片")
        try:
            font = ImageFont.load_default()
        except:
            font = None
        iterator = tqdm(images) if HAS_TQDM else images
        for img_path in iterator:
            try:
                img = Image.open(img_path).convert('RGBA')
                txt_layer = Image.new('RGBA', img.size, (255, 255, 255, 0))
                draw = ImageDraw.Draw(txt_layer)
                bbox = draw.textbbox((0, 0), watermark_text, font=font)
                tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
                margin = 20
                if position == '左上':
                    pos = (margin, margin)
                elif position == '右上':
                    pos = (img.width - tw - margin, margin)
                elif position == '左下':
                    pos = (margin, img.height - th - margin)
                else:
                    pos = (img.width - tw - margin, img.height - th - margin)
                draw.text(pos, watermark_text, fill=(255, 255, 255, opacity), font=font)
                watermarked = Image.alpha_composite(img, txt_layer)
                output_path = self.output_dir / img_path.name
                watermarked.convert('RGB').save(output_path)
                self.processed_count += 1
            except Exception as e:
                self.error_count += 1
                self.errors.append(f"{img_path.name}: {e}")
        self.log(f"水印添加完成：成功 {self.processed_count}，失败 {self.error_count}")

    def convert_format(self, target_format='PNG', recursive=False):
        images = self.get_images(recursive)
        self.log(f"开始格式转换：{len(images)} 个图片 → {target_format}")
        iterator = tqdm(images) if HAS_TQDM else images
        for img_path in iterator:
            try:
                img = Image.open(img_path)
                new_name = img_path.stem + f'.{target_format.lower()}'
                output_path = self.output_dir / new_name
                if target_format.upper() in ('JPG', 'JPEG'):
                    img = img.convert('RGB')
                img.save(output_path, target_format.upper())
                self.processed_count += 1
            except Exception as e:
                self.error_count += 1
                self.errors.append(f"{img_path.name}: {e}")
        self.log(f"格式转换完成：成功 {self.processed_count}，失败 {self.error_count}")

    def rename_sequence(self, prefix='img', start=1, digits=4, recursive=False):
        images = self.get_images(recursive)
        self.log(f"开始批量重命名：{len(images)} 个图片")
        for i, img_path in enumerate(images):
            try:
                new_name = f"{prefix}_{str(start + i).zfill(digits)}{img_path.suffix}"
                output_path = self.output_dir / new_name
                img = Image.open(img_path)
                img.save(output_path)
                self.processed_count += 1
            except Exception as e:
                self.error_count += 1
                self.errors.append(f"{img_path.name}: {e}")
        self.log(f"重命名完成：成功 {self.processed_count}，失败 {self.error_count}")

    def summary(self):
        print(f"\n{'='*50}")
        print(f"处理完成！")
        print(f"  成功: {self.processed_count}")
        print(f"  跳过: {self.skipped_count}")
        print(f"  失败: {self.error_count}")
        print(f"  输出目录: {self.output_dir}")
        if self.errors:
            print(f"\n错误详情:")
            for err in self.errors[:10]:
                print(f"  - {err}")
        print(f"{'='*50}")

def main():
    parser = argparse.ArgumentParser(description="图片批量处理工具")
    parser.add_argument("input_dir", help="输入图片目录")
    parser.add_argument("-o", "--output", help="输出目录")
    parser.add_argument("--compress", action="store_true", help="压缩图片")
    parser.add_argument("--quality", type=int, default=85, help="压缩质量(1-100)")
    parser.add_argument("--resize", nargs=2, type=int, metavar=("W", "H"), help="缩放到指定尺寸")
    parser.add_argument("--ratio", type=float, help="缩放比例")
    parser.add_argument("--watermark", type=str, help="添加水印文字")
    parser.add_argument("--convert", type=str, choices=["PNG", "JPG", "WEBP", "BMP"], help="格式转换")
    parser.add_argument("--rename", type=str, metavar="PREFIX", help="按序列重命名")
    parser.add_argument("--recursive", action="store_true", help="递归处理子目录")
    args = parser.parse_args()

    if not os.path.isdir(args.input_dir):
        print(f"目录不存在：{args.input_dir}")
        return

    processor = ImageBatchProcessor(args.input_dir, args.output)

    if args.compress:
        processor.compress(quality=args.quality, recursive=args.recursive)
    if args.resize:
        processor.resize(width=args.resize[0], height=args.resize[1], recursive=args.recursive)
    if args.ratio:
        processor.resize(ratio=args.ratio, recursive=args.recursive)
    if args.watermark:
        processor.add_watermark(args.watermark, recursive=args.recursive)
    if args.convert:
        processor.convert_format(args.convert, recursive=args.recursive)
    if args.rename:
        processor.rename_sequence(prefix=args.rename, recursive=args.recursive)

    if not any([args.compress, args.resize, args.ratio, args.watermark, args.convert, args.rename]):
        print("请指定操作：--compress / --resize / --watermark / --convert / --rename")
        parser.print_help()

    processor.summary()

if __name__ == "__main__":
    main()
