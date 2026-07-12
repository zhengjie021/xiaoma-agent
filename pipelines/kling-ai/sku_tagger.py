#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🏷️ 可灵SKU标签脚本 — 独立模块
==============================
作用：给生成好的JPG图片追加款号标签
位置：挂在A脚本之后执行，独立文件方便修改

用法：
  # 给所有新生成的图打标签
  python3 sku_tagger.py

  # 也可指定目录
  python3 sku_tagger.py --dir /tmp/kling_v2_output

修改标签格式只改这一个文件就行，主脚本不用动
"""
import json, os, sys, time

# ===== 路径 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# 优先从kling_config取模式路径，fallback到默认
try:
    from kling_config import MODE, OUTPUT_DIR as CFG_OUTPUT, DATA_FILE as CFG_DATA, PROGRESS_FILE as CFG_PROGRESS
    OUTPUT_DIR = CFG_OUTPUT
    DATA_FILE = CFG_DATA
    PROGRESS_FILE = CFG_PROGRESS
except ImportError:
    OUTPUT_DIR = os.path.join(SCRIPT_DIR, "output")
    DATA_FILE = "/media/zhengjie/WORKSPACE/003/pipeline/v4_plan/products_ai.json"
    PROGRESS_FILE = os.path.join(SCRIPT_DIR, "progress_omni.json")

LOG_FILE = os.path.join(SCRIPT_DIR, "sku_tagger.log")

# 如果不在本地，尝试服务器路径
if not os.path.exists(DATA_FILE):
    DATA_FILE = "/tmp/products_ai.json"
if not os.path.exists(OUTPUT_DIR):
    OUTPUT_DIR = "/tmp/kling_v2_output"

def log(msg):
    t = time.strftime("%H:%M:%S")
    l = "[标签] %s %s" % (t, msg)
    print(l, flush=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(l + "\n")

def load_products():
    """加载商品数据库，用于补充额外信息（颜色/面料等）"""
    if not os.path.exists(DATA_FILE):
        log("⚠️ 商品数据不存在: %s" % DATA_FILE)
        return {}
    raw = json.load(open(DATA_FILE, encoding="utf-8"))
    db = {}
    for item in raw:
        db[item["style_no"]] = item
    log("📦 商品库: %d个SKU" % len(db))
    return db

def load_progress():
    """读取已完成的搭配记录"""
    if not os.path.exists(PROGRESS_FILE):
        return set()
    data = json.load(open(PROGRESS_FILE))
    return set(data.get("done", []))

def build_tag(sku, product_db, combo_info=None):
    """
    构建标签文本。
    
    格式: SKU:上装号+下装号 | 上衣_品类:T恤 | 上衣_颜色:白色 | ...
    
    这里就是您以后想改标签格式的地方——只改这个函数就行。
    """
    # 基础SKU信息
    parts = ["SKU:%s" % sku]
    
    # 如果是搭配组合，拆开分别取信息
    if "+" in sku:
        top_sku, bot_sku = sku.split("+", 1)
        
        # 上装信息
        top_info = product_db.get(top_sku)
        if top_info:
            for k in ["sub_category", "color", "ai_fabric", "ai_description"]:
                v = top_info.get(k, "")
                if v:
                    parts.append("上衣_%s:%s" % (k, v))
        
        # 下装信息
        bot_info = product_db.get(bot_sku)
        if bot_info:
            for k in ["sub_category", "color", "ai_fabric", "ai_description"]:
                v = bot_info.get(k, "")
                if v:
                    parts.append("下装_%s:%s" % (k, v))
        
        # 搭配来源
        if combo_info:
            parts.append("搭配分:%.2f" % combo_info)
    else:
        # 单品类
        info = product_db.get(sku)
        if info:
            for k in ["sub_category", "color", "ai_fabric", "ai_description", "main_category"]:
                v = info.get(k, "")
                if v:
                    parts.append(k + ":" + v)
    
    return " | ".join(parts)

def append_tag_to_jpg(filepath, tag_text):
    """追加标签到JPG文件末尾（不破坏图片）"""
    try:
        with open(filepath, "ab") as f:
            f.write(tag_text.encode("utf-8"))
        
        size = os.path.getsize(filepath)
        if size < 102400:  # 小于100KB的异常
            log("  ⚠️ %s 文件异常小 (%dKB)" % (os.path.basename(filepath), size // 1024))
            return False
        return True
    except Exception as e:
        log("  ❌ 写入失败: %s" % str(e)[:60])
        return False

def scan_and_tag():
    """扫描输出目录，给所有未打标的JPG加标签"""
    product_db = load_products()
    progress = load_progress()
    
    if not os.path.exists(OUTPUT_DIR):
        log("❌ 输出目录不存在: %s" % OUTPUT_DIR)
        return
    
    jpgs = [f for f in os.listdir(OUTPUT_DIR) if f.endswith(".jpg")]
    if not jpgs:
        log("📭 没有JPG文件需要打标签")
        return
    
    tagged = 0
    skipped = 0
    
    for fname in sorted(jpgs):
        path = os.path.join(OUTPUT_DIR, fname)
        
        # 跳过已打标的（已经包含SKU:的）
        try:
            with open(path, "rb") as f:
                f.seek(-200, 2)  # 读最后200字节
                tail = f.read().decode("utf-8", errors="ignore")
                if "SKU:" in tail:
                    skipped += 1
                    continue
        except:
            pass
        
        # 从文件名提取SKU
        base = fname.rsplit(".", 1)[0]  # 去掉.jpg
        if "_" in base:
            sku = base.rsplit("_", 1)[0]  # 去掉_c/_s1/_s2
        else:
            sku = base
        
        # 检查这个SKU是否在已完成记录里（如果包含+，说明是搭配）
        matched_combo = None
        if "+" in sku:
            matched_combo = sku
        else:
            # 单品：找匹配的progress记录
            for combo in progress:
                if sku in combo:
                    matched_combo = combo
                    break
        
        # 构建标签
        tag_text = build_tag(sku, product_db, matched_combo)
        
        # 追加到文件
        ok = append_tag_to_jpg(path, tag_text)
        if ok:
            tagged += 1
            kb = os.path.getsize(path) // 1024
            log("  ✅ %s (%dKB) ← %s" % (fname, kb, tag_text[:60]))
    
    log("\n🏁 完成: 打标%d张, 跳过%d张（已有标签）" % (tagged, skipped))

if __name__ == "__main__":
    # 支持 --dir 参数
    for i, a in enumerate(sys.argv[1:], 1):
        if a == "--dir" and i < len(sys.argv):
            OUTPUT_DIR = sys.argv[i + 1]
        elif a.startswith("--dir="):
            OUTPUT_DIR = a.split("=", 1)[1]
    
    log("=== SKU标签脚本 ===")
    log("  输出目录: %s" % OUTPUT_DIR)
    scan_and_tag()
