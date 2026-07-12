#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI自动打标 v3 — 全24字段 + thinking + 慢速稳定
"""

import base64, csv, json, os, re, sys, time, argparse
from pathlib import Path
from io import BytesIO

TEST_DIR      = Path("/media/zhengjie/WORKSPACE/003/test")
ORIGINALS_DIR = Path("/media/zhengjie/WORKSPACE/003/memory/ant-core-originals")
IMAGE_DIR     = ORIGINALS_DIR / "images"
INPUT_CSV     = TEST_DIR / "merged_test_data.csv"
OUTPUT_CSV    = TEST_DIR / "tagged_result.csv"
CACHE_JSON    = TEST_DIR / "tag_cache.json"
OLLAMA_URL    = "http://localhost:11434/api/chat"
MODEL         = "qwen35-4b:latest"
TARGET_KB     = 160
COOLDOWN_SEC  = 10
MAX_WIDTH     = 800

def log(msg):
    print(msg, flush=True)
    print(f"[{time.strftime('%H:%M:%S')}] {msg}")

def compress_image(img_bytes: bytes) -> bytes:
    from PIL import Image
    if len(img_bytes) < TARGET_KB * 800:
        return img_bytes
    img = Image.open(BytesIO(img_bytes))
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    w, h = img.size
    if w > MAX_WIDTH:
        img = img.resize((MAX_WIDTH, int(h * MAX_WIDTH / w)), Image.LANCZOS)
    for q in range(85, 15, -5):
        buf = BytesIO()
        img.save(buf, "JPEG", quality=q, optimize=True)
        if len(buf.getvalue()) / 1024 <= TARGET_KB:
            return buf.getvalue()
    buf = BytesIO()
    img.save(buf, "JPEG", quality=50, optimize=True)
    return buf.getvalue()

TAG_PROMPT = """分析图片中的服装，输出严格的JSON格式，只输出JSON不要其他文字：

{
  "description": "两句话核心描述",
  "品类": "上衣/裤子/裙子/套装",
  "风格": "逗号分隔3个",
  "版型": "逗号分隔",
  "长度": "",
  "面料": "",
  "颜色": "主色,辅色",
  "图案": "",
  "领型": "",
  "袖型": "",
  "设计亮点": "逗号分隔3个",
  "适合场景": "逗号分隔3个",
  "适合体型": "逗号分隔3个",
  "季节": "逗号分隔",
  "搭配建议": "1-2句",
  "版型分类": "",
  "腰线位置": "",
  "功能效果": "显瘦:强,显高:中",
  "色彩细节": "色组:冷色,饱和度:中,明度:浅",
  "禁忌": "主要的搭配禁忌（30字以内）"
}"""

def extract_json(text: str) -> dict:
    """从文本中提取第一个JSON对象"""
    m = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', text)
    if m:
        text = m.group(1)
    m = re.search(r'\{[\s\S]*?\}', text)
    if m:
        try:
            return json.loads(m.group())
        except:
            pass
    return None

def query_qwen(img_bytes: bytes) -> tuple:
    compressed = compress_image(img_bytes)
    b64 = base64.b64encode(compressed).decode()
    log(f"  图片: {len(compressed)/1024:.0f}KB")
    
    r = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "messages": [{"role":"user","content":TAG_PROMPT,"images":[b64]}],
        "stream": False,
        "options": {"temperature":0.3, "num_predict":4096, "num_ctx":4096}
    }, timeout=300)
    
    data = r.json()
    msg = data.get("message", {})
    content = msg.get("content", "")
    thinking = msg.get("thinking", "")
    
    tag = extract_json(content)
    return tag, thinking

def find_image(sku: str) -> Path:
    for ext in [".jpg", ".jpeg", ".png"]:
        p = IMAGE_DIR / f"{sku}{ext}"
        if p.exists():
            return p
    return None

def field_val(tag: dict, key: str) -> str:
    v = tag.get(key, "")
    if isinstance(v, (list, tuple)):
        return ",".join(str(x) for x in v)
    return str(v)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--push", action="store_true")
    args = parser.parse_args()
    
    log("=" * 50)
    log(f"AI自动打标 v3 | {MODEL} | 每图休息{COOLDOWN_SEC}s")
    log("=" * 50)
    
    # 检查Ollama
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        models = [m["name"] for m in r.json().get("models", [])]
        if not any(m.startswith(MODEL) for m in models):
            log(f"[ERROR] 模型 {MODEL} 未加载"); return
    except:
        log("[ERROR] Ollama未运行"); return
    
    # 读数据
    with open(INPUT_CSV, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    # 补全字段
    ai_fields = ["AI_品类","AI_风格","AI_版型","AI_长度","AI_面料","AI_颜色",
        "AI_图案","AI_领型","AI_袖型","AI_设计亮点","AI_适合场景",
        "AI_适合体型","AI_季节","AI_搭配建议","AI_思考过程",
        "AI_版型分类","AI_腰线位置","AI_功能效果","AI_色彩细节",
        "AI_禁忌",
        "AI_description"]
    for f in ai_fields:
        if f not in rows[0]:
            rows[0][f] = ""
    
    # 字段名映射 AI→CSV
    FIELD_MAP = {
        "品类": "AI_品类", "风格": "AI_风格", "版型": "AI_版型",
        "长度": "AI_长度", "面料": "AI_面料", "颜色": "AI_颜色",
        "图案": "AI_图案", "领型": "AI_领型", "袖型": "AI_袖型",
        "设计亮点": "AI_设计亮点", "适合场景": "AI_适合场景",
        "适合体型": "AI_适合体型", "季节": "AI_季节",
        "搭配建议": "AI_搭配建议",
        "版型分类": "AI_版型分类", "腰线位置": "AI_腰线位置",
        "功能效果": "AI_功能效果", "色彩细节": "AI_色彩细节",
        "禁忌": "AI_禁忌",
    }
    
    total = args.limit if args.limit > 0 else len(rows)
    log(f"待处理: {total} 条")
    
    # 断点续传
    cache = {}
    if CACHE_JSON.exists():
        try:
            cache = json.loads(CACHE_JSON.read_text(encoding="utf-8"))
            log(f"缓存: {len(cache)} 条已完成")
        except:
            cache = {}
    for r in rows:
        r["_cached"] = r["style_no"] in cache
    
    success = 0; failed = 0; skip = 0
    
    for i, row in enumerate(rows[:total]):
        sku = row["style_no"]
        
        # 已有完整标签跳过
        if row.get("AI_品类","").strip():
            log(f"[{i+1}/{total}] {sku} ✅ 已有标签，跳过")
            skip += 1
            continue
        
        img_path = find_image(sku)
        if not img_path:
            log(f"[{i+1}/{total}] {sku} ⏭ 无图片"); skip += 1; continue
        
        log(f"[{i+1}/{total}] {sku} 打标中...")
        with open(img_path, "rb") as f:
            img_bytes = f.read()
        log(f"  原图: {len(img_bytes)/1024:.0f}KB")
        
        t0 = time.time()
        tag, thinking = query_qwen(img_bytes)
        elapsed = int(time.time() - t0)
        
        if tag:
            for json_key, csv_key in FIELD_MAP.items():
                row[csv_key] = field_val(tag, json_key)
            row["AI_思考过程"] = (thinking or "")[:2000]
            row["AI_description"] = tag.get("description", thinking[:300] if thinking else "")
            success += 1
            log(f"  ✅ {elapsed}s | {tag.get('品类','')} | {str(tag.get('风格',''))[:20]}")
        else:
            failed += 1
            log(f"  ❌ {elapsed}s 失败")
        
        # 保存
        headers = list(rows[0].keys())
        writerows = rows[:i+1]
        with open(OUTPUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=headers)
            w.writeheader(); w.writerows(writerows)
        cache[sku] = True
        CACHE_JSON.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
        log(f"  💾 已保存+缓存")
        
        if i < total - 1:
            log(f"  😴 休息{COOLDOWN_SEC}s...")
            time.sleep(COOLDOWN_SEC)
    
    log(f"\n完成! 成功{success} 失败{failed} 跳过{skip} → {OUTPUT_CSV}")
    if args.push:
        import subprocess
        remote = f"/home/ubuntu/fashion-sync/tagged_{time.strftime('%Y%m%d_%H%M%S')}.csv"
        r = subprocess.run(["scp","-o","StrictHostKeyChecking=no",str(OUTPUT_CSV),f"user@YOUR_SERVER_IP:{remote}"],
                          capture_output=True, text=True)
        log(f"上传4号: {'✅' if r.returncode==0 else '❌ '+r.stderr[:100]}")

if __name__ == "__main__":
    import requests
    from PIL import Image
    main()
