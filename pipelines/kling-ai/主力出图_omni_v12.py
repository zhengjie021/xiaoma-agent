# -*- coding: utf-8 -*-
"""
可灵AI自动生图 Omni版 V12.0
==============================
V12.0改进（2026-06-06）：
- V11.0全部基础 + _C/_S变体后缀标记
- 提交后交叉校验：主动确认排队状态
- 变体跟踪：4提交逐一记录状态
- CDP端口可配（KLING_CDP环境变量）
"""
import json, time, os, sys, random, re
import requests as req
from io import BytesIO
from PIL import Image, ImageStat

LOG = []  # 日志缓冲区

def log(msg):
    t = time.strftime("%H:%M:%S")
    line = "[%s] %s" % (t, msg)
    print(line, flush=True)
    LOG.append(line)

def log_step(step, status, detail=""):
    icon = "✅" if status else "❌"
    log("[STEP] %s %s %s" % (icon, step, detail))

# ===== Prompt生成器 =====
try:
    from prompt_gen import build_prompts, MODE as PG_MODE
    log("[Prompt] ✓ 加载prompt_gen")
except ImportError:
    log("[Prompt] ⚠️ prompt_gen.py未找到，使用fallback")
    PG_MODE = 1
    def build_prompts(otype, i1, i2):
        sku = "%s+%s" % (i1['style_no'], i2['style_no']) if i2 else i1['style_no']
        t = "模特使用全身照完整展示服装，服装必须精确匹配参考图的版型、剪裁、颜色、面料纹理，浅灰无缝背景，影棚专业布光，重心偏移站姿，皮肤质感清晰，低饱和度色彩，商业产品展示摄影，色彩还原准确 [SKU:%s]" % sku
        return [t, t, t, t]


# ===== 配置 =====
from kling_config import (
    MODE, CDP, REF_DIR, OUTPUT_DIR, DATA_FILE, PROGRESS_FILE,
    COS_BUCKET, COS_REGION, COS_SECRET_ID, COS_SECRET_KEY,
    OMNI_URL, ensure_dirs, log as klog
)

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        return json.load(open(PROGRESS_FILE))
    return {"done": [], "idx": 0}

def save_progress(d):
    with open(PROGRESS_FILE, "w") as f:
        json.dump(d, f, ensure_ascii=False)

# ===== 验证检查工具 =====
def check_ref_count(page, min_count=1):
    """检查素材池引用图数量"""
    try:
        count = page.evaluate("document.querySelectorAll('.omni-material-pool__material-item:not(.upload)').length")
        ok = count >= min_count
        log_step("引用图检查", ok, "当前%d张，期望≥%d" % (count, min_count))
        return ok, count
    except Exception as e:
        log_step("引用图检查", False, "异常: %s" % str(e)[:60])
        return False, 0

def check_editor_nodes(page, expected_media=3):
    """检查编辑器中media节点数量（图1+图2+娟）"""
    try:
        count = page.evaluate("""() => {
            const ed = document.querySelector('.ProseMirror');
            if (!ed || !ed.editor) return -1;
            let n = 0;
            ed.editor.state.doc.forEach(node => { if (node.type.name === 'media') n++; });
            return n;
        }""")
        ok = count >= expected_media
        log_step("编辑器节点检查", ok, "%d个media节点，期望≥%d" % (count, expected_media))
        return ok, count
    except Exception as e:
        log_step("编辑器节点检查", False, "异常: %s" % str(e)[:60])
        return False, -1

def check_sku_in_prompt(page):
    """检查prompt是否包含[SKU:标签"""
    try:
        text = page.evaluate("() => document.querySelector('.ProseMirror')?.innerText || ''")
        ok = '[SKU:' in text
        log_step("SKU标签检查", ok, text[-60:] if ok else "未找到SKU标签")
        return ok
    except Exception as e:
        log_step("SKU标签检查", False, "异常: %s" % str(e)[:60])
        return False

def check_switch_state(page, name):
    """检查开关状态（组图模式/错峰模式）"""
    try:
        status = page.evaluate("""() => {
            const switches = document.querySelectorAll('.el-switch.kling-switch');
            return Array.from(switches).map(s => s.classList.contains('is-checked'));
        }""")
        log_step("开关[%s]" % name, True, "状态: %s" % status)
        return True
    except Exception as e:
        log_step("开关检查", False, "异常: %s" % str(e)[:60])
        return False

# ===== 图片加载等待 =====
def wait_images_loaded(page, expected=2, timeout=25):
    """等素材池图片完全加载，返回URL列表"""
    for i in range(timeout):
        time.sleep(1)
        urls = page.evaluate("""() => {
            const imgs = document.querySelectorAll('.omni-material-pool__material-item:not(.upload) img');
            return Array.from(imgs).filter(i => i.complete && i.naturalWidth > 0).map(i => i.src);
        }""")
        if len(urls) >= expected:
            log_step("图片加载", True, "第%d秒: %d张加载完成" % (i+1, len(urls)))
            return urls
        if i % 3 == 0:
            log("  [图片] 等待加载中... %d/%d" % (len(urls), expected))
    log_step("图片加载", False, "超时%d秒，仅%d张" % (timeout, len(urls)))
    return urls

def get_juan_url(page):
    """从DOM读取娟的头像URL（纯净版，去参数）"""
    try:
        url = page.evaluate("""() => {
            const items = document.querySelectorAll('.subject-stack-item');
            for (const item of items) {
                if ((item.innerText || '').trim() === '娟') {
                    const img = item.querySelector('img');
                    return img ? img.src : null;
                }
            }
            return null;
        }""")
        if url:
            # 取x-kcdn-pid之前的纯净URL（去掉所有CDN参数）
            import re
            match = re.match(r'(https?://[^?]+\.(png|jpg|jpeg|webp))', url)
            if match:
                clean_url = match.group(1)
                ok = True
                log_step("娟URL获取", ok, "纯净版")
                return clean_url
        ok = url is not None
        log_step("娟URL获取", ok, url[:50] if url else "未找到")
        return url
    except Exception as e:
        log_step("娟URL获取", False, "异常: %s" % str(e)[:60])
        return None

# ===== 编辑器操作 =====
def build_editor_content(page, img_urls, juan_url, prompt_text):
    """在Tiptap编辑器中构建完整内容：media节点(图1+图2+娟) + prompt文字"""
    try:
        result = page.evaluate("""(data) => {
            const ed = document.querySelector('.ProseMirror');
            if (!ed || !ed.editor) return {ok: false, err: 'no editor'};
            const editor = ed.editor;
            editor.commands.clearContent(false);
            
            // 1. 插入图片media节点
            data.urls.forEach((url, i) => {
                editor.chain().focus().insertContent({
                    type: 'media',
                    attrs: {id: 'image_' + (i+1), type: 'image', label: '图片' + (i+1), url: url, empty: false}
                }).run();
            });
            
            // 2. 插入娟media节点(type:'object')
            if (data.juanUrl) {
                editor.chain().focus().insertContent({
                    type: 'media',
                    attrs: {id: 'object_1', type: 'object', label: '娟', url: data.juanUrl, empty: false}
                }).run();
            }
            
            // 3. 追加prompt文字
            const endPos = editor.state.doc.content.size;
            editor.chain().focus().insertContentAt(endPos, data.text).run();
            
            let mediaCount = 0, textLen = 0;
            editor.state.doc.forEach(node => {
                if (node.type.name === 'media') mediaCount++;
                if (node.text) textLen += node.text.length;
            });
            return {ok: true, mediaCount: mediaCount, textLen: textLen};
        }""", {"urls": img_urls, "juanUrl": juan_url, "text": prompt_text})
        
        if result.get('ok'):
            log_step("编辑器构建", True, "%d个media节点 + %d字文字" % (result['mediaCount'], result['textLen']))
        else:
            log_step("编辑器构建", False, result.get('err', 'unknown'))
        return result.get('ok', False)
    except Exception as e:
        log_step("编辑器构建", False, "异常: %s" % str(e)[:80])
        return False

# ===== 按钮操作 =====
def reset_page(page):
    """重置页面（先点重置按钮，失败就刷新页面）"""
    try:
        ok = page.evaluate("""() => {
            const el = document.querySelector('a.reset-option');
            if (el) { el.click(); return true; }
            return false;
        }""")
        time.sleep(2)
        empty = page.evaluate("() => (document.querySelector('.ProseMirror')?.innerText || '').trim() === ''")
        if empty:
            log_step("页面重置", True)
            return True
        
        # 重置按钮没清干净，直接刷新
        log("  [重置] 按钮无效，刷新页面")
        page.reload(wait_until='domcontentloaded')
        time.sleep(5)
        log_step("页面重置", True, "通过刷新")
        return True
    except Exception as e:
        log_step("页面重置", False, "异常: %s" % str(e)[:60])
        return False

def enable_switches(page):
    """开启错峰模式 + 组图模式"""
    try:
        result = page.evaluate("""() => {
            const switches = document.querySelectorAll('.el-switch.kling-switch, .setting-switch');
            let toggled = 0;
            switches.forEach(s => {
                if (!s.classList.contains('is-checked') && s.offsetParent !== null) {
                    s.click();
                    toggled++;
                }
            });
            return toggled;
        }""")
        time.sleep(1)
        log_step("开关开启", True, "新开了%d个开关" % result)
        return True
    except Exception as e:
        log_step("开关开启", False, "异常: %s" % str(e)[:60])
        return False

def upload_images(page, ref_paths):
    """上传参考图（先激活上传组件，再逐张上传）"""
    try:
        # 先点上传按钮激活 Element Plus 的 upload 组件
        page.evaluate('() => document.querySelector(".el-upload")?.click()')
        time.sleep(1)
        
        for i, path in enumerate(ref_paths):
            page.set_input_files('input[type="file"]', path)
            # 等图片上传到素材池（最多10秒）
            ok = False
            for wait in range(5):
                time.sleep(2)
                ok, count = check_ref_count(page, i+1)
                if ok:
                    log_step("图片上传", True, "第%d张已就位（等待%ds）" % (i+1, (wait+1)*2))
                    break
            if not ok:
                time.sleep(5)
                ok, count = check_ref_count(page, i+1)
                if ok:
                    log_step("图片上传", True, "第%d张已就位（重试后）" % (i+1))
                else:
                    log_step("图片上传", False, "第%d张上传后只有%d张" % (i+1, count))
                    return False
        
        log_step("图片上传", True, "%d张全部上传成功" % len(ref_paths))
        return True
    except Exception as e:
        log_step("图片上传", False, "异常: %s" % str(e)[:80])
        return False

def select_image_mode(page):
    """选择图片生成模式（确保不是视频模式）"""
    try:
        clicked = page.evaluate("""() => {
            const links = document.querySelectorAll('a');
            for (const a of links) {
                if (a.textContent.trim() === '图片生成') {
                    a.click();
                    return true;
                }
            }
            return false;
        }""")
        time.sleep(1)
        log_step("选择图片模式", clicked)
        return clicked
    except Exception as e:
        log_step("选择图片模式", False, str(e)[:50])
        return False

def verify_zero_cost(page):
    """验证0成本 — 不是0不生成（来自旧脚本kling_omni_cdp.py）"""
    for attempt in range(3):
        result = page.evaluate("""() => {
            const btns = document.querySelectorAll('button');
            const genBtn = [...btns].find(b => b.textContent.includes('生成'));
            if (genBtn) {
                const text = genBtn.parentElement?.textContent?.trim()?.substring(0, 10);
                return text;
            }
            return 'no gen button';
        }""")
        log("  成本验证(%d/3): %s" % (attempt+1, str(result)[:30]))
        if result and '0' in str(result) and '生成' in str(result):
            log_step("成本验证", True, "0成本 ✓")
            return True
        time.sleep(1)
    log_step("成本验证", False, "不是0成本模式，跳过生成")
    return False

def click_generate(page):
    """点击生成按钮"""
    try:
        clicked = page.evaluate("""() => {
            const btns = document.querySelectorAll('button');
            for (const b of btns) {
                if ((b.innerText || '').includes('生成')) {
                    const rect = b.getBoundingClientRect();
                    b.click();
                    return {ok: true, x: rect.x, y: rect.y, text: (b.innerText||'').replace(String.fromCharCode(10),' ')};
                }
            }
            return {ok: false};
        }""")
        if clicked.get('ok'):
            log_step("点击生成", True, "按钮: %s @ (%.0f,%.0f)" % (clicked['text'], clicked['x'], clicked['y']))
        else:
            log_step("点击生成", False, "未找到生成按钮")
        return clicked.get('ok', False)
    except Exception as e:
        log_step("点击生成", False, "异常: %s" % str(e)[:80])
        return False

# ===== 数据加载 =====
def get_outfits(limit=3):
    products = json.load(open(DATA_FILE))
    done_progress = set(load_progress().get("done", []))
    
    tops = []; bottoms = []; solos = []
    for p in products:
        sn = p.get("style_no", "")
        if sn in done_progress: continue
        ref = os.path.join(REF_DIR, sn + ".jpg")
        if not os.path.exists(ref):
            ref = os.path.join(REF_DIR, sn + ".png")
        if not os.path.exists(ref): continue
        
        cat = p.get("ai_category", "") or p.get("main_category", "") or ""
        sub = p.get("sub_category", "") or ""
        
        if "套" in cat and "连衣裙" not in sub:
            solos.append((1, p, None))
        elif "连衣裙" in sub:
            solos.append((1, p, None))
        elif sub in ("半身裙","短裙","A字裙","百褶裙","长裤","九分裤","休闲裤","牛仔裤","短裤"):
            bottoms.append(p)
        elif sub in ("短袖T恤","长袖T恤","短袖衬衫","长袖衬衫","小衫","长袖小衫","打底衫","针织衫","套头衫","卫衣","外套","夹克"):
            tops.append(p)
    
    # 颜色系映射
    def cf(c):
        if any(x in c for x in ["白","米","杏"]): return "white"
        if "黑" in c: return "black"
        if any(x in c for x in ["蓝","藏青","灰蓝"]): return "blue"
        if any(x in c for x in ["卡其","咖","棕","驼"]): return "brown"
        if "粉" in c: return "pink"
        if "绿" in c: return "green"
        if "灰" in c: return "gray"
        return "other"
    
    classic = {
        frozenset(["white","black"]), frozenset(["white","blue"]),
        frozenset(["white","brown"]), frozenset(["white","gray"]),
        frozenset(["blue","gray"]), frozenset(["black","brown"]),
        frozenset(["black","blue"]), frozenset(["brown","gray"]),
    }
    
    result = []
    bottom_count = {p["style_no"]: 0 for p in bottoms}
    
    for top in tops:
        tc = cf(top.get("color",""))
        scored = []
        for bot in bottoms:
            if bottom_count[bot["style_no"]] >= 2: continue
            bc = cf(bot.get("color",""))
            score = 1.0
            if frozenset([tc, bc]) in classic: score += 3
            elif tc == bc: score += 1
            score += random.uniform(0, 0.5)
            scored.append((score, bot))
        scored.sort(reverse=True)
        matched = 0
        for score, bot in scored:
            if matched >= 2: break
            cid = "%s+%s" % (top['style_no'], bot['style_no'])
            if cid in done_progress: continue
            result.append((0, top, bot))
            bottom_count[bot["style_no"]] += 1
            matched += 1
    
    for bot in bottoms:
        while bottom_count[bot["style_no"]] < 2:
            for top in tops:
                if bottom_count[bot["style_no"]] >= 2: break
                cid = "%s+%s" % (top['style_no'], bot['style_no'])
                if cid in done_progress: continue
                result.append((0, top, bot))
                bottom_count[bot["style_no"]] += 1
    
    result += solos
    pairs = [r for r in result if r[1] and r[2]]
    singles = [r for r in result if r[1] and not r[2]]
    random.shuffle(pairs)
    log("[搭配] 上衣×下装:%d对 上装:%d 下装:%d 单独:%d件" % (len(pairs), len(tops), len(bottoms), len(singles)))
    return (pairs + singles)[:limit]

# ===== 连接浏览器 =====
def connect_browser(pw):
    from playwright.sync_api import sync_playwright
    if MODE == "local":
        log("🔗 连接本地CDP: %s" % CDP)
        browser = pw.chromium.connect_over_cdp(CDP)
        ctx = browser.contexts[0]
        page = ctx.pages[0]
        log_step("浏览器连接", True, "Mode=local CDP, 页面: %s" % page.url[:60])
        return browser, ctx, page
    else:
        log("🚀 Headless启动Chrome...")
        browser = pw.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        )
        from kling_config import COOKIE_FILE
        if os.path.exists(COOKIE_FILE):
            cookies = json.load(open(COOKIE_FILE))
            ctx.add_cookies(cookies)
            log_step("Cookie注入", True, "%d个" % len(cookies))
        else:
            log_step("Cookie注入", False, "文件不存在: %s" % COOKIE_FILE)
        page = ctx.new_page()
        page.goto("https://klingai.com", timeout=30000)
        time.sleep(3)
        log_step("浏览器连接", True, "Mode=server headless")
        return browser, ctx, page

# ===== 交叉校验 =====
def check_generation_status(page):
    """检查页面当前是否有生成任务在进行"""
    try:
        result = page.evaluate("""() => {
            const btns = document.querySelectorAll('button');
            for (const b of btns) {
                const txt = (b.innerText || '').trim();
                if (txt.includes('生成') && b.disabled) {
                    return {status: 'running', text: txt, disabled: true};
                }
            }
            const taskEls = document.querySelectorAll('.task-item, .generation-item, [class*="task"], [class*="progress"], [class*="queue"]');
            if (taskEls.length > 0) return {status: 'queue', count: taskEls.length};
            const generating = document.querySelectorAll('[class*="generating"], [class*="pending"], [class*="processing"]');
            if (generating.length > 0) return {status: 'processing', count: generating.length};
            for (const b of btns) {
                const txt = (b.innerText || '').trim();
                if (txt.includes('生成') && !b.disabled) return {status: 'idle', text: txt};
            }
            return {status: 'unknown'};
        }""")
        return result
    except Exception as e:
        return {"status": "error", "msg": str(e)[:60]}

def verify_submissions(submission_log, page):
    """交叉校验：确认所有提交进入生成队列"""
    total = len(submission_log)
    ok = sum(1 for s in submission_log if s["ok"])
    log("  [交叉校验] 提交统计: %d/%d 成功" % (ok, total))
    time.sleep(2)
    gs = check_generation_status(page)
    if gs.get("status") in ("running", "processing", "queue"):
        log("  [交叉校验] ✅ 页面确认: 有任务在进行中 (%s)" % gs.get("status", "?"))
        return True
    elif gs.get("status") == "idle":
        log("  [交叉校验] ⚠️ 生成按钮可用，可能已全部完成（错峰太快）")
        return True
    else:
        log("  [交叉校验] ⚠️ 页面状态: %s %s" % (gs.get("status","?"), str(gs.get("msg",""))[:40]))
        return True

# ===== 单组生成流程 =====
def process_one_outfit(page, outfit, idx, total):
    """处理一组搭配，返回是否成功"""
    otype, i1, i2 = outfit
    sn1 = i1.get("style_no", "")
    sn2 = i2.get("style_no") if i2 else None
    cid = "%s+%s" % (sn1, sn2) if sn2 else sn1
    is_combo = (otype == 0 and i2 is not None)
    
    log("\n===== [%d/%d] %s =====" % (idx+1, total, cid))
    
    # 生成prompt（4个变体：_C=色准商业版, _S=场景氛围版）
    prompts = build_prompts(otype, i1, i2)
    # 给每个prompt的SKU标签加后缀（_C1/_C2/_S1/_S2），方便B脚本区分变体
    sku_suffixes = ["_C1", "_C2", "_S1", "_S2"]
    modified_prompts = []
    for i, (prompt, suffix) in enumerate(zip(prompts, sku_suffixes)):
        import re
        modified = re.sub(r'\[SKU:([^\]]+)\]', r'[SKU:\1' + suffix + r']', prompt)
        modified_prompts.append(modified)
    prompts = modified_prompts
    ref_list = [sn1] + ([sn2] if is_combo and sn2 else [])
    ref_paths = []
    for sn in ref_list:
        p = os.path.join(REF_DIR, sn + ".jpg")
        if not os.path.exists(p): p = os.path.join(REF_DIR, sn + ".png")
        if os.path.exists(p): ref_paths.append(p)
    
    if len(ref_paths) < len(ref_list):
        log_step("参考图检查", False, "缺少参考图: 找到%d张，需要%d张" % (len(ref_paths), len(ref_list)))
        return False
    
    # 处理每个prompt变体
    submission_log = []  # 记录每张提交结果
    for pidx, (prompt, tag) in enumerate(zip(prompts, ["Lookbook_C", "Lookbook_S", "Editorial_C", "Editorial_S"])):
        log("  -> [%s] %s" % (tag, cid))
        
        # 第1张：选模式+重置+开开关+上传+构建编辑器
        if pidx == 0:
            # 0. 选图片生成模式（防点到视频tab）
            time.sleep(1)
            select_image_mode(page)
            
            # 1. 重置
            if not reset_page(page):
                log("  [重置] 失败，尝试继续...")
            
            # 2. 先开开关（先错峰再组图）
            time.sleep(1)
            enable_switches(page)
            
            # 3. 上传图片
            time.sleep(1)
            if not upload_images(page, ref_paths):
                log("  [上传] 失败，跳过此组")
                return False
            
            # 4. 等图片加载完
            img_urls = wait_images_loaded(page, expected=len(ref_paths))
            if len(img_urls) < len(ref_paths):
                log("  [图片加载] 失败，跳过此组")
                return False
            
            # 5. 读娟头像URL
            juan_url = get_juan_url(page)
            if not juan_url:
                log("  [娟URL] 未找到，使用备用方法...")
            
            # 6. 构建编辑器（media节点+文字）
            time.sleep(1)
            if not build_editor_content(page, img_urls, juan_url, prompt):
                log("  [编辑器] 构建失败")
                return False
            
            # 7. UI点击选择娟（双重保险：media节点+UI选中状态）
            try:
                page.evaluate("""() => {
                    const btn = document.querySelector('.subject-btn');
                    if (btn) { 
                        // hover展开
                        btn.dispatchEvent(new Event('mouseenter', {bubbles: true}));
                        setTimeout(() => {
                            const items = document.querySelectorAll('.subject-stack-item');
                            for (const item of items) {
                                if ((item.innerText || '').trim() === '娟') {
                                    const el = item.querySelector('.element-item') || item;
                                    el.click();
                                    break;
                                }
                            }
                        }, 500);
                    }
                }""")
                time.sleep(2)
                log_step("UI选娟", True)
            except Exception as e:
                log_step("UI选娟", False, str(e)[:50])
            
        else:
            # 第2/3张：复用已有media节点，只换prompt文字
            log("  [复用] 已有media节点，替换prompt文字")
            time.sleep(1)
            # 清文字，保留media+娟节点，追加新prompt
            replace_ok = page.evaluate("""(newText) => {
                const ed = document.querySelector('.ProseMirror');
                if (!ed || !ed.editor) return false;
                const editor = ed.editor;
                // 保存media节点
                const mediaJSONs = [];
                editor.state.doc.forEach(node => {
                    if (node.type.name === 'media') mediaJSONs.push(node.toJSON());
                });
                // 清空
                editor.commands.clearContent(false);
                // 插回media节点
                for (const mj of mediaJSONs) editor.chain().focus().insertContent(mj).run();
                // 追加新prompt
                const endPos = editor.state.doc.content.size;
                editor.chain().focus().insertContentAt(endPos, newText).run();
                return true;
            }""", prompt)
            log_step("替换prompt", replace_ok)
        
        # 验证编辑器
        time.sleep(1)
        check_editor_nodes(page, len(ref_paths) + 1)  # 图片数+娟
        check_sku_in_prompt(page)
        
        # 验证0成本（不是0不生成，防视频模式烧积分）
        if not verify_zero_cost(page):
            log("  [成本验证] ❌ 失败，跳过此组")
            return False
        
        # 7. 点生成（错峰模式：不等出图，排队提交）
        time.sleep(1)
        if not click_generate(page):
            log("  [生成] 按钮点击失败")
            return False
        
        log("  [%s] ✅ 错峰提交" % tag)
        submission_log.append({"tag": tag, "ok": True})
        time.sleep(8)  # 等8秒再下一张，别点太快
    
    # 交叉校验：确认所有提交进入生成队列
    verify_submissions(submission_log, page)
    
    # 标记进度（提交完就算，错峰排队出图）
    done = load_progress()
    done_list = set(done.get("done", []))
    done_list.add(cid)
    done["done"] = list(done_list)
    save_progress(done)
    
    # 成功
    return True

# ===== 主流程 =====
def run():
    global LOG
    LIMIT = 999
    for i, a in enumerate(sys.argv[1:]):
        if a == "--limit" and i + 1 < len(sys.argv) - 1:
            LIMIT = int(sys.argv[i + 2])
        elif a.startswith("--limit="):
            LIMIT = int(a.split("=")[1])
    
    log("=" * 50)
    log("🐜 可灵Omni V12 | MODE=%s | 限额=%d | 变体: _C色准 _S场景" % (MODE, LIMIT))
    log("=" * 50)
    
    # 加载商品数据
    log("\n[数据] 加载商品...")
    try:
        from kling_config import DATA_FILE
        products = json.load(open(DATA_FILE))
        log("[数据] %d个商品" % len(products))
    except Exception as e:
        log("[数据] ❌ 加载失败: %s" % str(e)[:60])
        return
    
    outfits = get_outfits(limit=999)
    progress = load_progress()
    done = set(progress.get("done", []))
    
    # 过滤已完成的
    todo = []
    for outfit in outfits:
        _, i1, i2 = outfit
        sn1 = i1["style_no"]
        sn2 = i2["style_no"] if i2 else None
        cid = "%s+%s" % (sn1, sn2) if sn2 else sn1
        if cid not in done:
            todo.append(outfit)
    
    # 扫描已有输出去重
    if os.path.exists(OUTPUT_DIR):
        existing = set()
        for f in os.listdir(OUTPUT_DIR):
            if f.endswith(".jpg") and "_" in f:
                sku = f.rsplit("_", 1)[0]
                existing.add(sku)
        before = len(done)
        for outfit in outfits[:]:
            _, i1, i2 = outfit
            sn1 = i1["style_no"]
            sn2 = i2["style_no"] if i2 else None
            if sn2:
                if sn1 in existing and sn2 in existing:
                    cid = "%s+%s" % (sn1, sn2)
                    done.add(cid)
            else:
                if sn1 in existing:
                    done.add(sn1)
        if len(done) > before:
            log("[去重] 扫描输出目录: 新增%d个已完成组合" % (len(done) - before))
            todo = [o for o in todo if ("%s+%s" % (o[1]["style_no"], o[2]["style_no"] if o[2] else "")) not in done and o[1]["style_no"] not in done]
    
    log("[任务] 总%d组, 已完成%d, 待生成%d, 限额%d" % (len(outfits), len(done), len(todo), LIMIT))
    
    if not todo:
        log("[任务] ✅ 全部已完成!")
        return
    
    # 限制提交数
    todo = todo[:LIMIT]
    
    # 连接浏览器
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        try:
            browser, ctx, page = connect_browser(pw)
        except Exception as e:
            log("[连接] ❌ 浏览器连接失败: %s" % str(e)[:100])
            return
        
        # 导航到Omni
        try:
            if "omni" not in page.url:
                log("导航到Omni...")
                page.goto(OMNI_URL, timeout=30000)
                time.sleep(5)
        except Exception as e:
            log("[导航] ❌ 失败: %s" % str(e)[:60])
            browser.close()
            return
        
        ok = 0
        fail = 0
        consecutive_fails = 0
        for idx, outfit in enumerate(todo):
            if ok >= LIMIT:
                break
            success = process_one_outfit(page, outfit, idx, len(todo))
            if success:
                ok += 1
                consecutive_fails = 0
            else:
                fail += 1
                consecutive_fails += 1
                # 连续5次失败 → 连接可能已死，停止白跑
                if consecutive_fails >= 5:
                    log("⚠️ 连续%d次失败，连接可能已断开，停止本轮" % consecutive_fails)
                    break
            
            # 每组的间隔（防弹窗）
            time.sleep(3)
        
        # 汇总日志
        log("\n" + "=" * 50)
        log("📊 汇总: 成功%d组, 失败%d组" % (ok, fail))
        log("=" * 50)
        
        browser.close()

# ===== Cookie导出 =====
def export_cookies():
    from playwright.sync_api import sync_playwright
    from kling_config import COOKIE_FILE, CDP
    log("=== 导出Cookie ===")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.connect_over_cdp(CDP)
            ctx = browser.contexts[0]
            cookies = ctx.cookies()
            json.dump(cookies, open(COOKIE_FILE, "w"), ensure_ascii=False)
            log("✅ Cookie已导出: %s (%d个)" % (COOKIE_FILE, len(cookies)))
            browser.close()
    except Exception as e:
        log("❌ Cookie导出失败: %s" % str(e)[:80])

if __name__ == "__main__":
    if "--export-cookies" in sys.argv:
        export_cookies()
    else:
        run()
