import re
import sys
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright


# 你可以直接改这里的URL
URL = "https://mp.weixin.qq.com/s/1fPT7B4j840w4if_-uLpqQ"

# 输出文件名（不含扩展名）；为空则用默认 wechat_article
OUT_BASENAME = "wechat_article"


def clean_text(s: str) -> str:
    s = s.replace("\u200b", "")  # zero-width
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{2,}", "\n", s)
    return s.strip()


def normalize_newlines(s: str) -> str:
    if s is None:
        return ""
    s = str(s).replace("\r\n", "\n").replace("\r", "\n")
    return s.strip()


def fetch_rendered_html(url: str) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            )
        )
        page.goto(url, wait_until="domcontentloaded", timeout=60000)

        # 给正文一点渲染时间（微信有时会延迟填充 #js_content）
        page.wait_for_timeout(2000)

        # 滚动触发懒加载（图片/内容）
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(1200)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)

        html = page.content()
        browser.close()
        return html


def extract_article_to_df(html: str, url: str) -> pd.DataFrame:
    soup = BeautifulSoup(html, "lxml")

    # 标题
    title_el = soup.select_one("#activity-name")
    title = clean_text(title_el.get_text("\n")) if title_el else ""

    # 作者（兼容多个位置）
    author = ""
    author_el = soup.select_one("#js_name") or soup.select_one(".profile_nickname") or soup.select_one(".rich_media_meta_text")
    if author_el:
        author = clean_text(author_el.get_text("\n"))

    # 发布时间
    publish_time = ""
    pt_el = soup.select_one("#publish_time")
    if pt_el:
        publish_time = clean_text(pt_el.get_text("\n"))

    # 正文
    content_el = soup.select_one("#js_content")
    if not content_el:
        # 可能被风控/空内容，仍输出元信息
        return pd.DataFrame([{
            "url": url,
            "title": title,
            "author": author,
            "publish_time": publish_time,
            "block_index": 0,
            "block_type": "meta_only",
            "text": "",
            "img_url": "",
        }])

    rows = []
    block_index = 0

    for node in content_el.descendants:
        if getattr(node, "name", None) is None:
            continue

        name = node.name.lower()

        if name in ["h1", "h2", "h3", "h4"]:
            text = clean_text(node.get_text("\n"))
            if text:
                rows.append({
                    "url": url, "title": title, "author": author, "publish_time": publish_time,
                    "block_index": block_index, "block_type": "heading",
                    "text": text, "img_url": "",
                })
                block_index += 1

        elif name == "blockquote":
            text = clean_text(node.get_text("\n"))
            if text:
                rows.append({
                    "url": url, "title": title, "author": author, "publish_time": publish_time,
                    "block_index": block_index, "block_type": "quote",
                    "text": text, "img_url": "",
                })
                block_index += 1

        elif name in ["p", "section"]:
            # 避免重复抽取容器
            if node.select_one("p, section") is not None:
                continue
            text = clean_text(node.get_text("\n"))
            if text:
                rows.append({
                    "url": url, "title": title, "author": author, "publish_time": publish_time,
                    "block_index": block_index, "block_type": "paragraph",
                    "text": text, "img_url": "",
                })
                block_index += 1

        elif name in ["ul", "ol"]:
            items = [clean_text(li.get_text("\n")) for li in node.select("li")]
            items = [x for x in items if x]
            if items:
                rows.append({
                    "url": url, "title": title, "author": author, "publish_time": publish_time,
                    "block_index": block_index, "block_type": "list",
                    "text": "\n".join(items), "img_url": "",
                })
                block_index += 1

        elif name == "img":
            img_url = (node.get("data-src") or node.get("src") or "").strip()
            if img_url:
                rows.append({
                    "url": url, "title": title, "author": author, "publish_time": publish_time,
                    "block_index": block_index, "block_type": "image",
                    "text": "", "img_url": img_url,
                })
                block_index += 1

    if not rows:
        rows = [{
            "url": url,
            "title": title,
            "author": author,
            "publish_time": publish_time,
            "block_index": 0,
            "block_type": "empty",
            "text": "",
            "img_url": "",
        }]

    return pd.DataFrame(rows)


def df_to_pretty_txt(df: pd.DataFrame, out_txt_path: str) -> None:
    # 列兜底
    for col in ["block_index", "block_type", "text", "img_url", "title", "author", "publish_time", "url"]:
        if col not in df.columns:
            df[col] = ""

    # 排序
    def to_int(x):
        try:
            return int(float(x))
        except Exception:
            return 10**18

    df = df.copy()
    df["_block_index_int"] = df["block_index"].apply(to_int)
    df = df.sort_values(["_block_index_int"]).drop(columns=["_block_index_int"])

    title = normalize_newlines(df["title"].iloc[0]) if len(df) else ""
    author = normalize_newlines(df["author"].iloc[0]) if len(df) else ""
    publish_time = normalize_newlines(df["publish_time"].iloc[0]) if len(df) else ""
    url = normalize_newlines(df["url"].iloc[0]) if len(df) else ""

    lines = []

    # 头部信息
    if title:
        lines.append(title)
        lines.append("=" * max(10, min(80, len(title) * 2)))
    if author or publish_time:
        meta = " | ".join([x for x in [author, publish_time] if x])
        lines.append(meta)
    if url:
        lines.append(url)
    if title or author or publish_time or url:
        lines.append("")

    # 正文
    for _, row in df.iterrows():
        btype = str(row.get("block_type", "")).strip().lower()
        text = normalize_newlines(row.get("text", ""))
        img_url = normalize_newlines(row.get("img_url", ""))

        if btype == "heading":
            if text:
                lines.append(text)
                lines.append("")

        elif btype == "paragraph":
            if text:
                lines.append(text)
                lines.append("")

        elif btype == "quote":
            if text:
                for ln in text.split("\n"):
                    ln = ln.strip()
                    if ln:
                        lines.append("> " + ln)
                lines.append("")

        elif btype == "list":
            if text:
                for item in text.split("\n"):
                    item = item.strip()
                    if item:
                        lines.append("- " + item)
                lines.append("")

        elif btype == "image":
            if img_url:
                lines.append(f"[图片] {img_url}")
                lines.append("")

        else:
            # 兜底
            if text:
                lines.append(text)
                lines.append("")

    Path(out_txt_path).write_text("\n".join(lines).strip() + "\n", encoding="utf-8")


def main():
    url = URL
    out_base = OUT_BASENAME

    # 允许命令行传参：
    # python wechat_to_csv_and_txt.py <url> [out_basename]
    if len(sys.argv) >= 2:
        url = sys.argv[1].strip()
    if len(sys.argv) >= 3:
        out_base = sys.argv[2].strip()

    out_csv = f"{out_base}.csv"
    out_txt = f"{out_base}.txt"

    html = fetch_rendered_html(url)
    df = extract_article_to_df(html, url)

    df.to_csv(out_csv, index=False, encoding="utf-8-sig")
    df_to_pretty_txt(df, out_txt)

    print(f"Saved CSV: {Path(out_csv).resolve()}   rows={len(df)}")
    print(f"Saved TXT: {Path(out_txt).resolve()}")


if __name__ == "__main__":
    main()
