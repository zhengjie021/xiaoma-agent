#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🐜 可灵B路下载去重 — 收债员
============================
功能：进可灵资产页面 → 翻已生成的作品 → 提取[SKU:xxx] → 下载JPG
      没写款号的乱图/实验图 → 跳过不下

双模式：
  local  (默认)  → 连本地可见Chrome CDP
  server          → headless启动 + 注入Cookie（4号服务器用）

用法：
  # 本地跑
  python3 B下载去重.py --limit 20

  # 4号服务器跑
  KLING_MODE=server python3 B下载去重.py --limit 50
"""
import json, time, os, sys
import requests as req
from io import BytesIO
from PIL import Image

from kling_config import (
    MODE, CDP, OUTPUT_DIR, COOKIE_FILE, OMNI_URL, ASSETS_URL,
    B_SEEN_FILE, B_OUTPUT_DIR,
    info as config_info, log as klog, ensure_dirs
)
from playwright.sync_api import sync_playwright

# ===== 配置 =====
LIMIT = 999  # 默认全量
LOG_FILE = os.path.join(os.path.dirname(OUTPUT_DIR), "B_download.log")

def log(msg):
    klog(msg, file=LOG_FILE)

# ===== 工具 =====
def load_seen():
    if os.path.exists(B_SEEN_FILE):
        return set(json.load(open(B_SEEN_FILE)))
    return set()

def save_seen(seen):
    json.dump(list(seen), open(B_SEEN_FILE, "w"), ensure_ascii=False)
    log("已记录%dsku" % len(seen))

def download_jpg(img_url, sku, output_dir):
    """下载单张图片，返回文件大小KB"""
    fname = "%s.jpg" % sku
    path = os.path.join(output_dir, fname)
    if os.path.exists(path):
        return os.path.getsize(path) // 1024, "已存在"
    try:
        r = req.get(img_url, timeout=30, headers={
            "Referer": "https://klingai.com/",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        })
        if len(r.content) < 5120:  # 小于5KB的不要
            return 0, "太小(%dB)" % len(r.content)
        img = Image.open(BytesIO(r.content)).convert("RGB")
        img.save(path, "JPEG", quality=90)
        kb = os.path.getsize(path) // 1024
        return kb, "OK"
    except Exception as e:
        return 0, str(e)[:50]

# ===== 浏览器连接（复用kling_config的connect逻辑） =====
def connect_browser(pw):
    if MODE == "local":
        log("🔗 连接本地CDP: %s" % CDP)
        browser = pw.chromium.connect_over_cdp(CDP)
        ctx = browser.contexts[0]
        return browser, ctx
    else:  # server
        log("🚀 headless启动Chrome...")
        browser = pw.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        )
        # 注入Cookie
        if not os.path.exists(COOKIE_FILE):
            log("❌ Cookie文件不存在: %s" % COOKIE_FILE)
            log("   请先: python3 主力出图_omni.py --export-cookies")
            log("   然后: bash cookie-sync.sh")
            return None, None
        cookies = json.load(open(COOKIE_FILE))
        ctx.add_cookies(cookies)
        log("✅ Cookie已注入: %d个" % len(cookies))
        return browser, ctx

# ===== 从页面提取作品数据 =====
EXTRACT_JS = """() => {
    const results = [];
    document.querySelectorAll('.virtual-item').forEach(el => {
        const text = el.textContent || '';
        // 找SKU标签
        const m = text.match(/\\[SKU:([^\\]]+)\\]/);
        if (!m) return;  // 没SKU的直接跳过
        const sku = m[1];
        const prompt = text.replace(/\\[SKU:[^\\]]+\\]/, '').trim();
        // 找图片
        const imgs = [];
        el.querySelectorAll('img').forEach(img => {
            if (img.naturalWidth >= 300) {
                let url = img.src.split('x-oss-process')[0].split('?')[0];
                if (url && !imgs.includes(url)) imgs.push(url);
            }
        });
        results.push({sku, prompt: prompt.slice(0,200), images: imgs});
    });
    // 去重合并（同一SKU可能出现多次）
    const merged = {};
    results.forEach(r => {
        if (!merged[r.sku]) merged[r.sku] = {sku: r.sku, prompt: r.prompt, images: []};
        r.images.forEach(u => { if (!merged[r.sku].images.includes(u)) merged[r.sku].images.push(u); });
    });
    return Object.values(merged);
}"""

def browse_and_download(page):
    """翻作品列表，提取SKU，下载图片"""
    seen = load_seen()
    log("已下载SKU: %d个" % len(seen))

    # 滚动到底加载全部
    log("滚动加载全部历史作品...")
    prev = 0
    for i in range(50):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(1.5)
        curr = page.evaluate("() => document.querySelectorAll('.virtual-item').length")
        if curr == prev and i > 5:
            break
        prev = curr
        if i % 5 == 0:
            log("  已加载 %d 项" % curr)

    log("加载完成: %d 项" % prev)

    # 提取数据
    log("提取SKU数据...")
    items = page.evaluate(EXTRACT_JS)
    log("提取到 %d 个有SKU的作品" % len(items))

    if not items:
        log("⚠️ 没有提取到SKU数据")
        return 0, 0

    # 下载
    new_sku = 0
    new_img = 0
    skipped = 0
    for item in items:
        sku = item["sku"]
        if sku in seen:
            continue
        if new_sku >= LIMIT:
            log("已达限额%d" % LIMIT)
            break

        img_count = len(item["images"])
        log("  下载: %s (%d张图)..." % (sku, img_count))
        downloaded = 0
        for i, img_url in enumerate(item["images"]):
            if i >= 4:  # 最多4张
                break
            kb, status = download_jpg(img_url, sku + ["_c","_s1","_s2","_s3"][i], B_OUTPUT_DIR)
            if kb > 0:
                downloaded += 1
                new_img += 1
                log("    ✅ %s%s.jpg (%dKB)" % (sku, ["_c","_s1","_s2","_s3"][i], kb))
            else:
                skipped += 1

        if downloaded > 0:
            new_sku += 1
            seen.add(sku)
            save_seen(seen)

    log("\n📊 B路完成: 新下载%d个SKU, %d张图, 跳过%d张, 累计%dSKU" %
        (new_sku, new_img, skipped, len(seen)))
    return new_sku, new_img

def run():
    config_info()
    ensure_dirs()

    log("=" * 50)
    log("🐜 B路下载去重 | MODE=%s | 限额=%d" % (MODE, LIMIT))
    log("  输出目录: %s" % B_OUTPUT_DIR)
    log("  已见文件: %s" % B_SEEN_FILE)
    log("=" * 50)

    with sync_playwright() as pw:
        browser, ctx = connect_browser(pw)
        if browser is None:
            return

        if MODE == "local":
            page = ctx.pages[0]
        else:
            page = ctx.new_page()

        # 导航到资产页面
        log("导航到资产页: %s" % ASSETS_URL)
        page.goto(ASSETS_URL, timeout=30000, wait_until="domcontentloaded")
        time.sleep(4)

        # 检查登录状态
        title = page.title()
        body_len = len(page.evaluate("document.body.innerText"))
        items_count = page.evaluate("document.querySelectorAll('.virtual-item').length")
        log("标题:%s 文长:%d 作品数:%d" % (title, body_len, items_count))

        if items_count == 0:
            log("❌ 无作品数据，可能未登录或页面错误")
            page.screenshot(path="/tmp/B_error.png")
            browser.close()
            return

        browse_and_download(page)
        browser.close()

if __name__ == "__main__":
    # 解析限额
    for i, a in enumerate(sys.argv[1:], 1):
        if a == "--limit" and i < len(sys.argv):
            LIMIT = int(sys.argv[i + 1])
        elif a.startswith("--limit="):
            LIMIT = int(a.split("=")[1])
    run()
