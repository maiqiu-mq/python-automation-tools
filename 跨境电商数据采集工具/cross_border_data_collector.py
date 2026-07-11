#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
跨境电商数据采集工具 v1.0
=========================
支持多平台商品数据采集、清洗、比价、导出
适用场景：选品调研、竞品监控、价格跟踪

使用方法：
 python cross_border_scraper.py

依赖：pip install requests pandas openpyxl beautifulsoup4 lxml
作者：maiqiu@coze.email
"""

import requests
import pandas as pd
import json
import time
import re
import os
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup
from typing import List, Dict, Optional

class CrossBorderScraper:
    def __init__(self, output_dir: str = "./output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/125.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })
        self.request_delay = 2.0

    def search_1688(self, keyword: str, max_pages: int = 3) -> List[Dict]:
        print(f"正在搜索1688: 「{keyword}」...")
        products = []
        for page in range(1, max_pages + 1):
            try:
                url = "https://s.1688.com/selloffer/offer_search.htm"
                params = {"keywords": keyword, "beginPage": page, "pageSize": 30, "sortType": "sale_quantity_desc"}
                resp = self.session.get(url, params=params, timeout=15)
                resp.encoding = "utf-8"
                soup = BeautifulSoup(resp.text, "lxml")
                items = soup.select("div[class*='offer-list'] > div[class*='offer-item']")
                if not items:
                    items = soup.select("div.normal-offer-item")
                for item in items:
                    try:
                        title_el = item.select_one("a[title]")
                        title = title_el.get("title", "") if title_el else ""
                        price_el = item.select_one("span[class*='price']")
                        price = price_el.text.strip() if price_el else "面议"
                        link = ""
                        if title_el:
                            href = title_el.get("href", "")
                            link = "https:" + href if href.startswith("//") else href
                        shop_el = item.select_one("a[class*='company']")
                        products.append({
                            "平台": "1688",
                            "标题": title,
                            "价格": price,
                            "店铺": shop_el.text.strip() if shop_el else "",
                            "链接": link,
                            "采集时间": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        })
                    except Exception:
                        continue
                print(f" 第{page}页: 采集到 {len(items)} 个商品")
                time.sleep(self.request_delay)
            except Exception as e:
                print(f" 第{page}页采集失败: {e}")
                continue
        print(f" 1688采集完成，共 {len(products)} 个商品")
        return products

    def clean_data(self, products: List[Dict]) -> pd.DataFrame:
        if not products:
            return pd.DataFrame()
        df = pd.DataFrame(products)
        def extract_price(price_str):
            if not price_str or price_str == "面议":
                return None
            nums = re.findall(r"[\d.]+", price_str.replace(",", ""))
            if nums:
                return float(nums[0])
            return None
        if "价格" in df.columns:
            df["价格(元)"] = df["价格"].apply(extract_price)
        df = df.drop_duplicates(subset=["标题"], keep="first")
        if "价格(元)" in df.columns:
            df = df.sort_values("价格(元)", ascending=True)
        return df

    def export_to_excel(self, df: pd.DataFrame, filename: str = "选品数据") -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = self.output_dir / f"{filename}_{timestamp}.xlsx"
        with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="商品数据", index=False)
            summary = pd.DataFrame([
                ["商品总数", len(df)],
                ["有价格商品", df["价格(元)"].notna().sum() if "价格(元)" in df.columns else 0],
                ["最低价", df["价格(元)"].min() if "价格(元)" in df.columns and not df["价格(元)"].isna().all() else "N/A"],
                ["最高价", df["价格(元)"].max() if "价格(元)" in df.columns and not df["价格(元)"].isna().all() else "N/A"],
                ["采集时间", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
            ], columns=["指标", "数值"])
            summary.to_excel(writer, sheet_name="统计摘要", index=False)
        print(f"已导出: {filepath}")
        return str(filepath)

    def export_to_csv(self, df: pd.DataFrame, filename: str = "选品数据") -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = self.output_dir / f"{filename}_{timestamp}.csv"
        df.to_csv(filepath, index=False, encoding="utf-8-sig")
        print(f"已导出: {filepath}")
        return str(filepath)

    def batch_search(self, keywords: List[str], max_pages: int = 2) -> pd.DataFrame:
        all_products = []
        for keyword in keywords:
            print(f"\n{'='*50}")
            print(f"关键词: {keyword}")
            print(f"{'='*50}")
            products = self.search_1688(keyword, max_pages=max_pages)
            all_products.extend(products)
        df = self.clean_data(all_products)
        print(f"\n汇总: 共采集 {len(all_products)} 条，去重后 {len(df)} 条")
        return df

def main():
    print("""
 ╔══════════════════════════════════════════╗
 ║ 跨境电商数据采集工具 v1.0                ║
 ║ 支持 1688 商品搜索 · 数据清洗 · 导出     ║
 ╚══════════════════════════════════════════╝
    """)
    scraper = CrossBorderScraper()
    default_keywords = ["桌面收纳盒 跨境", "便携蓝牙音箱 批发", "手机支架 创意 跨境"]
    print("默认采集关键词（可跳过直接回车使用默认）：")
    for i, kw in enumerate(default_keywords, 1):
        print(f" {i}. {kw}")
    user_input = input("\n输入关键词（逗号分隔，直接回车用默认）: ").strip()
    keywords = [k.strip() for k in user_input.split(",")] if user_input else default_keywords
    df = scraper.batch_search(keywords, max_pages=2)
    if df.empty:
        print("\n未采集到数据，请检查网络或更换关键词")
        return
    print("\n导出数据...")
    excel_path = scraper.export_to_excel(df, "跨境选品数据")
    csv_path = scraper.export_to_csv(df, "跨境选品数据")
    print(f"\n{'='*60}")
    print("数据预览（前10条）：")
    print(f"{'='*60}")
    preview_cols = [c for c in ["标题", "价格", "店铺", "价格(元)"] if c in df.columns]
    print(df[preview_cols].head(10).to_string(index=False))
    if "价格(元)" in df.columns and not df["价格(元)"].isna().all():
        prices = df["价格(元)"].dropna()
        print(f"\n价格区间: ¥{prices.min():.2f} ~ ¥{prices.max():.2f}")
        print(f"平均价格: ¥{prices.mean():.2f}")
    print(f"\n采集完成！文件保存在: {scraper.output_dir}/")
    print(f" Excel: {excel_path}")
    print(f" CSV: {csv_path}")

if __name__ == "__main__":
    main()
