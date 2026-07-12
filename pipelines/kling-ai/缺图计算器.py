#!/usr/bin/env python3
"""
📊 缺图计算器 v3 — 小七制作
直接用主力脚本的搭配算法（精确统计）
"""
import json, os, random
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = "/media/zhengjie/WORKSPACE/003/pipeline/v4_plan/products_ai.json"
PROGRESS_FILE = os.path.join(BASE, "progress_omni.json")
REF_DIR = "/media/zhengjie/WORKSPACE/003/ants/memory/ant-core-originals/images"

def has_ref(sn):
    return os.path.exists(os.path.join(REF_DIR, sn + ".jpg")) or \
           os.path.exists(os.path.join(REF_DIR, sn + ".png"))

def cf(c):
    if any(x in c for x in ["白","米","杏"]): return "white"
    if "黑" in c: return "black"
    if any(x in c for x in ["蓝","藏青","灰蓝"]): return "blue"
    if any(x in c for x in ["卡其","咖","棕","驼"]): return "brown"
    if "粉" in c: return "pink"
    if "绿" in c: return "green"
    if "灰" in c: return "gray"
    return "other"

classic = {frozenset(k) for k in [
    ["white","black"],["white","blue"],["white","brown"],["white","gray"],
    ["black","gray"],["blue","gray"],["brown","gray"],["black","brown"],
    ["black","blue"],
]}

def main():
    products = json.load(open(PRODUCTS_FILE))
    progress = json.load(open(PROGRESS_FILE))
    done_set = set(progress.get("done", []))

    tops, bottoms, solos = [], [], []
    for p in products:
        sn = p.get("style_no", "")
        if not has_ref(sn):
            continue
        sub = p.get("sub_category", "") or ""
        cat = p.get("ai_category", "") or ""
        if "套" in cat and "连衣裙" not in sub:
            solos.append(p)
        elif "连衣裙" in sub:
            solos.append(p)
        elif sub in ("半身裙","短裙","A字裙","百褶裙","长裤","九分裤","休闲裤","牛仔裤","短裤"):
            bottoms.append(p)
        elif sub in ("短袖T恤","长袖T恤","短袖衬衫","长袖衬衫","小衫","长袖小衫","打底衫","针织衫","套头衫","卫衣","外套","夹克"):
            tops.append(p)

    # 精确复现主力脚本的搭配算法
    result = []
    bottom_count = {p["style_no"]: 0 for p in bottoms}

    random.seed(42)  # 固定seed保持一致
    for top in tops:
        tc = cf(top.get("color",""))
        scored = []
        for bot in bottoms:
            if bottom_count[bot["style_no"]] >= 2:
                continue
            bc = cf(bot.get("color",""))
            score = 1.0
            if frozenset([tc, bc]) in classic:
                score += 3
            elif tc == bc:
                score += 1
            score += random.uniform(0, 0.5)
            scored.append((score, bot))
        scored.sort(reverse=True)
        matched = 0
        for score, bot in scored:
            if matched >= 2:
                break
            cid = "%s+%s" % (top['style_no'], bot['style_no'])
            if cid in done_set:
                continue
            result.append((0, top, bot))
            bottom_count[bot["style_no"]] += 1
            matched += 1

    for bot in bottoms:
        while bottom_count[bot["style_no"]] < 2:
            for top in tops:
                if bottom_count[bot["style_no"]] >= 2:
                    break
                cid = "%s+%s" % (top['style_no'], bot['style_no'])
                if cid in done_set:
                    continue
                result.append((0, top, bot))
                bottom_count[bot["style_no"]] += 1

    result += [(1, s, None) for s in solos]
    pairs = [r for r in result if r[1] and r[2]]
    singles = [r for r in result if r[1] and not r[2]]
    outfits = pairs + singles
    
    submitted = len(done_set)
    total = len(outfits) + submitted  # 已经提交的也算在总组合里
    remaining = len(outfits)

    # 分析缺图款号
    style_pending = {}
    for otype, i1, i2 in outfits:
        if i2:
            for p in [i1, i2]:
                sn = p["style_no"]
                style_pending[sn] = style_pending.get(sn, 0) + 4
        else:
            sn = i1["style_no"]
            style_pending[sn] = style_pending.get(sn, 0) + 4

    print("=" * 60)
    print("  缺图计算器 v3 — %s" % datetime.now().strftime("%H:%M:%S"))
    print("=" * 60)
    print()
    print("  📦 商品")
    print(f"    上衣:     {len(tops)}")
    print(f"    下装:     {len(bottoms)}")
    print(f"    套装/裙:  {len(solos)}")
    print(f"    缺图款:   {sum(1 for p in products if not has_ref(p['style_no']))}")
    print()
    print("  🔗 搭配")
    print(f"    搭配对:   {len(pairs)}")
    print(f"    单品:     {len(singles)}")
    print(f"    ─────────────────")
    print(f"    总组合:   {total} 组")
    print(f"    总图量:   {total * 4} 张")
    print()
    print("  📈 进度")
    pct = submitted / total * 100 if total else 0
    print(f"    ✅ 已提交: {submitted} 组 ({submitted*4} 张)")
    print(f"    ⏳ 待提交: {remaining} 组 ({remaining*4} 张)")
    print(f"    完成度:   {pct:.1f}%")
    print(f"    剩余时间: ~{remaining * 18 // 60} 分钟")
    print()
    print("  🔍 缺图最多的款号")
    sorted_pending = sorted(style_pending.items(), key=lambda x: -x[1])[:10]
    for sn, cnt in sorted_pending:
        p = next((x for x in products if x["style_no"] == sn), None)
        name = f"{p['sub_category']} {p['color']}" if p else sn
        print(f"    {sn} ({name}): 缺 {cnt} 张")
    print()

if __name__ == "__main__":
    main()
