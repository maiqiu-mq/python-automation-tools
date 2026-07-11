#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用网页数据采集工具 v1.0
功能：批量抓取网页数据、自动提取结构化信息、导出CSV/Excel
依赖：pip install requests beautifulsoup4 lxml
作者：maiqiu@coze.email
"""

import os
import sys
import json
import csv
import time
import random
import argparse
from pathlib import Path
from urllib.parse import urljoin, urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("请先安装依赖：pip install requests beautifulsoup4 lxml")
    sys.exit(1)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/119.0",
]

class WebScraper:
    def __init__(self, delay=2, timeout=30):
        self.session = requests.Session()
        self.delay = delay
        self.timeout = timeout

    def _get_headers(self):
        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }

    def fetch_page(self, url, params=None):
        time.sleep(self.delay + random.uniform(0, 1))
        try:
            resp = self.session.get(url, headers=self._get_headers(), params=params, timeout=self.timeout)
            resp.raise_for_status()
            resp.encoding = resp.apparent_encoding or "utf-8"
            return resp.text
        except requests.RequestException as e:
            print(f"请求失败 {url}：{e}")
            return None

    def extract_by_css(self, html, css_rules):
        soup = BeautifulSoup(html, "lxml")
        result = {}
        for key, rule in css_rules.items():
            if isinstance(rule, tuple):
                selector, attr = rule
                elements = soup.select(selector)
                if attr:
                    result[key] = [elem.get(attr, "") for elem in elements]
                else:
                    result[key] = [elem.get_text(strip=True) for elem in elements]
            else:
                elem = soup.select_one(rule)
                result[key] = elem.get_text(strip=True) if elem else ""
        return result

    def extract_by_xpath_like(self, html, tag, attrs=None, class_name=None, extract="text", limit=None):
        soup = BeautifulSoup(html, "lxml")
        elements = soup.find_all(tag, attrs=attrs, class_=class_name, limit=limit)
        results = []
        for elem in elements:
            if extract == "text":
                results.append(elem.get_text(strip=True))
            elif extract == "html":
                results.append(str(elem))
            elif extract == "href":
                results.append(elem.get("href", ""))
            elif extract == "src":
                results.append(elem.get("src", ""))
            elif extract == "all":
                results.append({"text": elem.get_text(strip=True), "html": str(elem)[:200], "attrs": elem.attrs})
        return results

    def crawl_links(self, start_url, link_selector, max_pages=10, link_attr="href", same_domain=True):
        base_domain = urlparse(start_url).netloc
        visited = set()
        results = []
        html = self.fetch_page(start_url)
        if not html:
            return results
        soup = BeautifulSoup(html, "lxml")
        links = soup.select(link_selector)
        urls_to_visit = []
        for link in links:
            href = link.get(link_attr, "")
            if not href:
                continue
            full_url = urljoin(start_url, href)
            if same_domain and urlparse(full_url).netloc != base_domain:
                continue
            if full_url not in visited:
                urls_to_visit.append(full_url)
                visited.add(full_url)
        urls_to_visit = urls_to_visit[:max_pages]
        print(f"找到 {len(urls_to_visit)} 个链接，开始抓取...")
        for i, url in enumerate(urls_to_visit, 1):
            print(f"[{i}/{len(urls_to_visit)}] 抓取: {url}")
            page_html = self.fetch_page(url)
            if page_html:
                results.append({"url": url, "html": page_html, "fetched_at": time.strftime("%Y-%m-%d %H:%M:%S")})
        return results

    def export_csv(self, data, output_file):
        if not data:
            print("没有数据可导出")
            return
        os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
        if isinstance(data, dict):
            data = [data]
        if isinstance(data, list) and len(data) > 0:
            if isinstance(data[0], dict):
                fieldnames = list(data[0].keys())
                with open(output_file, "w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(data)
                print(f"已导出 {len(data)} 条数据到 {output_file}")
            else:
                with open(output_file, "w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f)
                    for row in data:
                        writer.writerow([row] if not isinstance(row, (list, tuple)) else row)
                print(f"已导出 {len(data)} 条数据到 {output_file}")

    def export_json(self, data, output_file):
        os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"已导出到 {output_file}")

def main():
    parser = argparse.ArgumentParser(description="通用网页数据采集工具")
    parser.add_argument("url", help="目标网址")
    parser.add_argument("--selector", "-s", help="CSS选择器，如 'div.item h2 a'")
    parser.add_argument("--extract", "-e", choices=["text", "href", "src", "html"], default="text", help="提取内容类型")
    parser.add_argument("--output", "-o", default="output.csv", help="输出文件")
    parser.add_argument("--format", "-f", choices=["csv", "json"], default="csv", help="输出格式")
    parser.add_argument("--delay", "-d", type=int, default=2, help="请求间隔(秒)")
    parser.add_argument("--limit", "-l", type=int, default=0, help="最大提取数量")
    args = parser.parse_args()

    scraper = WebScraper(delay=args.delay)
    print(f"抓取: {args.url}")
    html = scraper.fetch_page(args.url)
    if not html:
        print("抓取失败")
        return

    if args.selector:
        soup = BeautifulSoup(html, "lxml")
        elements = soup.select(args.selector)
        results = []
        for elem in elements[:args.limit] if args.limit else elements:
            if args.extract == "text":
                results.append(elem.get_text(strip=True))
            elif args.extract == "href":
                results.append(elem.get("href", ""))
            elif args.extract == "src":
                results.append(elem.get("src", ""))
            elif args.extract == "html":
                results.append(str(elem))
        print(f"提取到 {len(results)} 条数据")
        if args.format == "csv":
            scraper.export_csv(results, args.output)
        else:
            scraper.export_json(results, args.output)
    else:
        soup = BeautifulSoup(html, "lxml")
        text = soup.get_text(separator="\n", strip=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"已保存页面文本到 {args.output} ({len(text)}字符)")

if __name__ == "__main__":
    main()
