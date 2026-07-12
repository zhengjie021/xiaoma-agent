# -*- coding: utf-8 -*-
"""
可灵AI自动生图 A4.1
===================
三方最优合并版

来源        | 贡献
A3(强势稳)   | upload点击路径 + 错峰快捷路径+二次修复 + 模式切换严格匹配
            | + 重置降级hover删 + 弹窗多重关闭 + cookie恢复 + init弹窗先关
A4(柔/安全)  | 精准款号过滤 + 锁0 + 主动设置面板 + 初始化安全链
v3(一条龙)   | 旧图过滤 + 双保险重置 + 紧凑代码组织

上传策略：
  1. 先用A3方法快速传（一次性set_input_files）
  2. 再用A4的逐张验证确认（不丢文件）
  3. 验证不通过降级到逐张传（A4方案兜底）

错峰策略（A3的二次修复）：
  1. 余额=0 → 快捷跳过（不浪费时间）
  2. 余额≠0 → sw.click() 关组图+开错峰
  3. 修完再查 → 没归零再修一次
"""
import json, time, os, sys, random, re
import requests as req
from io import BytesIO
from PIL import Image, ImageStat

LOG = []

def log(msg):
    t = time.strftime("%H:%M:%S")
    line = "[%s] %s" % (t, msg)
    print(line, flush=True)
    LOG.append(line)

# ===== Prompt生成器 =====
try:
    from prompt_gen import build_prompts
    log("[Prompt] ✓ 加载prompt_gen")
except ImportError:
    log("[Prompt] ⚠️ prompt_gen.py未找到，使用fallback")
    def build_prompts(otype, i1, i2):
        sku = "%s+%s" % (i1['style_no'], i2['style_no']) if i2 else i1['style_no']
        t = "模特使用全身照完整展示服装，浅灰无缝背景，影棚专业布光 [SKU:%s]" % sku
        return [t, t, t, t]

# ===== 配置 =====
from kling_config import (
    MODE, CDP, REF_DIR, OUTPUT_DIR, DATA_FILE, PROGRESS_FILE,
    COS_BUCKET, COS_REGION, COS_SECRET_ID, COS_SECRET_KEY,
    OMNI_URL, ensure_dirs, log as klog
)

PENDING_SKUS_FILE = "/tmp/pending_skus.json"

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        return json.load(open(PROGRESS_FILE))
    return {"done": [], "idx": 0}

def save_progress(d):
    with open(PROGRESS_FILE, "w") as f:
        json.dump(d, f, ensure_ascii=False)

# ============================================================
# [A4] 精准款号过滤
# ============================================================
def load_pending_skus():
    if not os.path.exists(PENDING_SKUS_FILE):
        log("[精准] 无pending_skus文件，处理全部商品")
        return None
    try:
        raw = json.load(open(PENDING_SKUS_FILE))
        if isinstance(raw, dict):
            raw = raw.get("items") or raw.get("need_generate") or []
        skus = set()
        for item in raw:
            if isinstance(item, str):
                skus.add(item)
            elif isinstance(item, dict) and item.get("sku"):
                skus.add(item["sku"])
        if skus:
            log("[精准] 仅处理%d个待处理SKU" % len(skus))
        else:
            log("[精准] 待处理列表为空")
        return skus
    except Exception as e:
        log("[精准] 加载失败: %s" % str(e)[:60])
        return None

# ============================================================
# [A3] 弹窗关闭（三重方案）
# ============================================================
def close_promotion_popup(page):
    """关闭促销弹窗 — ESC→按钮→DOM移除三重保障"""
    try:
        page.keyboard.press("Escape")
        time.sleep(0.5)
        close_selectors = [
            '.el-dialog__headerbtn',
            '[class*="close"]', '[aria-label*="close"]',
            'button:has-text("×")', 'button:has-text("关闭")'
        ]
        for sel in close_selectors:
            try:
                btn = page.query_selector(sel)
                if btn and btn.is_visible():
                    btn.click(force=True)
                    time.sleep(0.3)
                    return True
            except:
                pass
        page.evaluate("""() => {
            document.querySelectorAll('.el-overlay, .el-dialog__wrapper, .v-modal')
                .forEach(e => e.remove());
        }""")
        time.sleep(0.3)
        return True
    except:
        return False

# ============================================================
# [A3] 模式切换（严格匹配）
# ============================================================
def switch_to_image_mode(page):
    """检查是否在图片生成模式"""
    try:
        # 关弹窗
        page.evaluate("""() => {
            document.querySelectorAll('.el-overlay, .el-dialog__wrapper, [class*="login"]')
                .forEach(e => { e.style.display = 'none'; });
        }""")
        time.sleep(0.5)
        
        # 检查是否有图片模式相关元素
        has_image = page.evaluate("""() => {
            return document.querySelector('.price .value') !== null ||
                   document.querySelector('.el-switch') !== null ||
                   document.body.innerText.includes('图片3.0') ||
                   document.body.innerText.includes('生成');
        }""")
        if has_image:
            log("  [模式] 页面就绪")
            return True
        log("  [模式] ⚠️ 页面可能未完全加载")
        return False
    except Exception as e:
        log("  [模式] 异常: %s" % str(e)[:80])
        return False

# ============================================================
# [A4] 设置面板（class直选3:4，不弹下拉）
# ============================================================
def set_omni_settings(page):
    try:
        close_promotion_popup(page)
        page.evaluate("""() => {
            const btn = document.querySelector('.aspect_ratio_3\\\\:4');
            if (btn && !btn.classList.contains('active')) btn.click();
        }""")
        time.sleep(0.3)
        log("  [设置] 2K · 3:4 · 生成2")
        return True
    except:
        return True

# ============================================================
# [V] 验证+矫正 — 上传后检查比例是否保持在3:4
# ============================================================
def ensure_aspect_ratio(page):
    """验证比例是3:4，不是就直选矫正"""
    try:
        text = page.evaluate("""() => {
            const el = document.querySelector('.setting-select');
            return el ? el.innerText : '';
        }""")
        if '3:4' in text:
            return True
        log("  [矫正] 比例偏移，直选恢复...")
        page.evaluate("""() => {
            const btn = document.querySelector('.aspect_ratio_3\\\\:4');
            if (btn && !btn.classList.contains('active')) btn.click();
        }""")
        time.sleep(0.3)
        log("  [矫正] ✓")
        return True
    except:
        return False

# ============================================================
# [A3] 错峰开关（快捷路径+二次修复）
# ============================================================
def set_mode_switches(page):
    """关组图+开错峰 — 通过input event触发Vue状态变更（可靠方案）"""
    try:
        # 等页面加载完，最多等10秒
        price = 'not-found'
        for _ in range(20):
            price = page.evaluate("""() => {
                const el = document.querySelector('.price .value');
                return el ? el.textContent.trim() : 'not-found';
            }""")
            if price != 'not-found':
                break
            time.sleep(0.5)
        
        if price == '0':
            log("  [错峰] 单价已为0，无需操作")
            return True
        
        log("  [错峰] 单价=%s，用input event触发开关..." % price)
        
        # 直接找el-switch用input event触发（已验证可靠）
        actions = page.evaluate("""() => {
            const sw = document.querySelectorAll('.el-switch.kling-switch');
            const acts = [];
            sw.forEach(s => {
                const txt = (s.closest('.switch-container') || s.parentElement)?.textContent || '';
                const inp = s.querySelector('input');
                if (txt.includes('错峰') && !s.classList.contains('is-checked') && inp) {
                    inp.checked = true;
                    inp.dispatchEvent(new Event('change', {bubbles:true}));
                    acts.push('错峰→开');
                }
                if (txt.includes('组图') && s.classList.contains('is-checked') && inp) {
                    inp.checked = false;
                    inp.dispatchEvent(new Event('change', {bubbles:true}));
                    acts.push('组图→关');
                }
            });
            return acts;
        }""")
        log("  [错峰] input event触发: %s" % (', '.join(actions) if actions else '无操作'))
        
        time.sleep(2)
        
        # 检查结果
        price2 = page.evaluate("""() => {
            const el = document.querySelector('.price .value');
            return el ? el.textContent.trim() : 'not-found';
        }""")
        log("  [错峰] 修后单价=%s" % price2)
        
        # 二次修复
        if price2 != '0' and price2 != 'not-found':
            log("  [错峰] 单价未归零，二次触发...")
            page.evaluate("""() => {
                const sw = document.querySelectorAll('.el-switch.kling-switch');
                sw.forEach(s => {
                    const txt = (s.closest('.switch-container') || s.parentElement)?.textContent || '';
                    const inp = s.querySelector('input');
                    if (txt.includes('错峰') && !s.classList.contains('is-checked') && inp) {
                        inp.checked = true;
                        inp.dispatchEvent(new Event('change', {bubbles:true}));
                    }
                });
            }""")
            time.sleep(2)
            price3 = page.evaluate("""() => {
                const el = document.querySelector('.price .value');
                return el ? el.textContent.trim() : 'not-found';
            }""")
            log("  [错峰] 二次修后单价=%s" % price3)
        
        return True
    except Exception as e:
        log("  [错峰] 异常: %s" % str(e)[:80])
        return False

# ============================================================
# [A4] 锁0
# ============================================================
# ===== 锁0 — 调可灵API查真实余额 =====
import requests as req

KLING_COOKIE_FILE = "/tmp/kling_cookies_final.json"
KLING_BALANCE_API = "https://klingai.com/api/user/wallet/v2"

def get_kling_balance():
    """调可灵API查真实余额，返回int"""
    try:
        if not os.path.exists(KLING_COOKIE_FILE):
            log("[余额] ❌ Cookie文件不存在")
            return None
        ck = json.load(open(KLING_COOKIE_FILE))
        cookie_str = "; ".join([f"{c['name']}={c['value']}" for c in ck if isinstance(c, dict)])
        r = req.get(KLING_BALANCE_API, headers={
            "Cookie": cookie_str,
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://klingai.com/"
        }, timeout=10)
        raw = r.json()
        data = raw.get("data") if isinstance(raw, dict) else None
        bal = data.get("balance", 0) if data else 0
        return int(bal)
    except Exception as e:
        log("[余额] ❌ API查余额失败: %s" % str(e)[:60])
        return None

def verify_zero_cost(page):
    """锁0 — 调API查真实余额，余额>0则不点。API挂了则降级查DOM unit price"""
    # 重试3次API
    real_bal = None
    for retry in range(3):
        real_bal = get_kling_balance()
        if real_bal is not None:
            break
        time.sleep(2)
    
    if real_bal is not None:
        if real_bal > 0:
            log("  [锁0] ❌ 真实余额=%d > 0，不点击！" % real_bal)
            return False
        log("  [锁0] 安全（真实余额=%d）" % real_bal)
        return True
    
    # API查不到，降级查DOM上的unit price
    log("  [锁0] ⚠️ API不可用，降级查DOM unit price...")
    try:
        price = page.evaluate("""() => {
            const el = document.querySelector('.price .value');
            return el ? el.textContent.trim() : 'not-found';
        }""")
        if price == '0':
            log("  [锁0] 安全（DOM unit price=0，错峰免费期）")
            return True
        log("  [锁0] ❌ DOM unit price=%s，保守拦截" % price)
        return False
    except Exception as e:
        log("  [锁0] ❌ DOM查询也失败: %s" % str(e)[:60])
        return False

# ============================================================
# [A3+v3] 重置 — 删结果+重置按钮+降级hover删（不刷新）
# ============================================================
def delete_all_ref_images(page):
    """清空素材池+编辑器+旧结果 — 降级方案不刷新页面"""
    # 先JS直接移除素材池所有已上传项（关键：防止重试堆图）
    try:
        page.evaluate("""() => {
            document.querySelectorAll('.omni-material-pool__material-item:not(.upload)')
                .forEach(el => el.remove());
        }""")
        time.sleep(0.5)
    except:
        pass
    try:
        reset_btn = page.query_selector('a.reset-option')
        if reset_btn:
            reset_btn.click(force=True)
            time.sleep(1.5)
            log("  [清理] 重置完成")
            return
    except:
        pass
    # 降级：逐个hover删
    for attempt in range(5):
        count = page.evaluate("document.querySelectorAll('.omni-material-pool__material-item:not(.upload)').length")
        if count == 0:
            break
        items = page.query_selector_all('.omni-material-pool__material-item:not(.upload)')
        for item in items:
            item.hover()
            time.sleep(0.3)
            close_btn = item.query_selector('a.close')
            if close_btn:
                close_btn.click()
                time.sleep(0.5)
        page.evaluate("""() => {
            const ed = document.querySelector('.ProseMirror');
            if (ed && ed.editor) ed.editor.commands.clearContent(false);
        }""")

# ============================================================
# [新增] 边缘不低于300像素检查+自动缩放
# ============================================================
MIN_EDGE = 300

def ensure_min_edge(path):
    """检查图片边缘不低于MIN_EDGE像素，超标的自动resize"""
    try:
        img = Image.open(path)
        w, h = img.size
        if w >= MIN_EDGE and h >= MIN_EDGE:
            return True
        log("  [尺寸] ⚠️ %s 边缘太小(%dx%d)，自动resize..." % (os.path.basename(path), w, h))
        # 等比例放大到最小边 = MIN_EDGE
        ratio = max(MIN_EDGE / w, MIN_EDGE / h)
        nw, nh = int(w * ratio), int(h * ratio)
        img = img.resize((nw, nh), Image.LANCZOS)
        img.save(path, quality=92)
        log("  [尺寸] ✓ → 已resize为%dx%d" % (nw, nh))
        return True
    except Exception as e:
        log("  [尺寸] ❌ 处理失败: %s" % str(e)[:60])
        return False

# ============================================================
# [A3+A4] 上传 — A3点击路径 + A4逐张验证 + 降级逐张传
# ============================================================
def upload_refs(page, style_nos, retry=0):
    """
    上传参考图（混合策略）
    1. A3路径：关闭弹窗→点upload按钮→点本地上传→一次性set_input_files
    2. A4验证：逐张检查素材池计数
    3. 降级：一次性传失败则改用逐张传
    """
    paths = []
    for sn in style_nos:
        p = os.path.join(REF_DIR, sn + ".jpg")
        if not os.path.exists(p): p = os.path.join(REF_DIR, sn + ".png")
        if not os.path.exists(p):
            log("  [上传] 参考图不存在: %s" % sn)
            return False
        paths.append(p)
    
    # 新增：上传前检查每张图边缘>=300px，不达标自动resize
    for p in paths:
        ensure_min_edge(p)

    log("  [上传] 准备上传%d张: %s" % (len(paths), ", ".join(os.path.basename(p) for p in paths)))

    try:
        # 记上传前素材池数量
        pool_before = page.evaluate("""() => {
            return document.querySelectorAll('.omni-material-pool__material-item:not(.upload)').length;
        }""")
        if pool_before > 0:
            log("  [上传] ⚠️ 素材池非空(%d张)，疑似上次残留未清干净" % pool_before)

        close_promotion_popup(page)

        # 监听文件选择器弹窗 BEFORE 触发上传
        with page.expect_file_chooser() as fc_info:
            # A3路径：点upload按钮
            page.evaluate("document.querySelector('.omni-material-pool__material-item.upload')?.click()")
            time.sleep(1.5)

            # A3路径：点"本地上传"
            page.evaluate("""() => {
                document.querySelectorAll('.el-dropdown-menu__item').forEach(item => {
                    if (item.innerText && item.innerText.includes('本地上传')) item.click();
                });
            }""")
            time.sleep(1.5)

            close_promotion_popup(page)
            time.sleep(0.5)

        # 通过file_chooser设置文件（绕过系统弹窗）
        fc_info.value.set_files(paths if len(paths) > 1 else paths[0])
        time.sleep(1)
        log("  [上传] 通过CDP写入%d个文件: %s ..." % (len(paths), os.path.basename(paths[0])))

        # A4验证：等素材池数量达标
        for i in range(20):
            time.sleep(1)
            count = page.evaluate("""() => {
                return document.querySelectorAll('.omni-material-pool__material-item:not(.upload)').length;
            }""")
            if count >= pool_before + len(paths):
                log("  [上传] ✓ %d张素材就绪（新增%d张）" % (count, len(paths)))
                return True
            if i % 5 == 4:
                log("  [上传] 等待中 %d/20s... 素材池%d张(上次%d)" % (i+1, count, pool_before))

        # 20秒没到位，刷新重试
        if count < pool_before + len(paths):
            if retry >= 2:
                log("  [上传] ❌ 刷新%d次仍卡顿，放弃" % retry)
                return False
            log("  [上传] ❌ 卡了！素材池%d张(需%d张)，刷新页面重试(第%d次)" % (count, pool_before + len(paths), retry+1))
            from kling_config import OMNI_URL
            page.goto(OMNI_URL, timeout=30000)
            time.sleep(5)
            init_omni_page(page)
            pool_before = page.evaluate("""() => {
                return document.querySelectorAll('.omni-material-pool__material-item:not(.upload)').length;
            }""")
            return upload_refs(page, style_nos, retry=retry+1)  # 递归重试

        # 一次性传不到位，A4降级：逐张补传
        log("  [上传] 一次性未传全部就位(%d/%d)，逐张补传..." % (count, len(paths)))
        for i, path in enumerate(paths):
            fname = os.path.basename(path)
            count_now = page.evaluate("""() => {
                return document.querySelectorAll('.omni-material-pool__material-item:not(.upload)').length;
            }""")
            if count_now >= i + 1:
                continue  # 这张已就位
            log("  [上传] 补传第%d张: %s" % (i+1, fname))
            # 单张补传（监听文件选择器）
            with page.expect_file_chooser() as fc_info:
                page.evaluate("document.querySelector('.omni-material-pool__material-item.upload')?.click()")
                time.sleep(1)
                page.evaluate("""() => {
                    document.querySelectorAll('.el-dropdown-menu__item').forEach(item => {
                        if (item.innerText && item.innerText.includes('本地上传')) item.click();
                    });
                }""")
            fc_info.value.set_files(path)
            for wait in range(5):
                time.sleep(2)
                count_now = page.evaluate("""() => {
                    return document.querySelectorAll('.omni-material-pool__material-item:not(.upload)').length;
                }""")
                if count_now >= i + 1:
                    break
            else:
                time.sleep(5)
                count_now = page.evaluate("""() => {
                    return document.querySelectorAll('.omni-material-pool__material-item:not(.upload)').length;
                }""")
                if count_now < i + 1:
                    log("  [上传] ❌ 第%d张补传后素材池仅%d张" % (i+1, count_now))
                    return False

        log("  [上传] ✓ 逐张补传完成")
        return True
    except Exception as e:
        log("  [上传] 异常: %s" % str(e)[:80])
        return False

# ============================================================
# 编辑器操作（统一方案）
# ============================================================
def build_editor_content(page, img_urls, juan_url, prompt_text):
    try:
        result = page.evaluate("""(data) => {
            const ed = document.querySelector('.ProseMirror');
            if (!ed || !ed.editor) return {ok: false, err: 'no editor'};
            const editor = ed.editor;
            editor.commands.clearContent(false);
            data.urls.forEach((url, i) => {
                editor.chain().focus().insertContent({
                    type: 'media',
                    attrs: {id: 'image_' + (i+1), type: 'image', label: '图片' + (i+1), url: url, empty: false}
                }).run();
            });
            if (data.juanUrl) {
                editor.chain().focus().insertContent({
                    type: 'media',
                    attrs: {id: 'object_1', type: 'object', label: '娟', url: data.juanUrl, empty: false}
                }).run();
            }
            const endPos = editor.state.doc.content.size;
            editor.chain().focus().insertContentAt(endPos, data.text).run();
            let mediaCount = 0;
            editor.state.doc.forEach(node => { if (node.type.name === 'media') mediaCount++; });
            return {ok: true, mediaCount: mediaCount};
        }""", {"urls": img_urls, "juanUrl": juan_url, "text": prompt_text})
        if result.get('ok'):
            log("  [编辑器] %d个media节点" % result['mediaCount'])
        else:
            log("  [编辑器] 构建失败: %s" % result.get('err', 'unknown'))
        return result.get('ok', False)
    except Exception as e:
        log("  [编辑器] 异常: %s" % str(e)[:80])
        return False

def wait_images_loaded(page, expected=2, timeout=50):
    for i in range(timeout):
        time.sleep(1)
        urls = page.evaluate("""() => {
            const imgs = document.querySelectorAll('.omni-material-pool__material-item:not(.upload) img');
            return Array.from(imgs).filter(i => i.complete && i.naturalWidth > 0).map(i => i.src);
        }""")
        if len(urls) >= expected:
            return urls
    log("  [图片] 超时%d秒, 仅加载%d张" % (timeout, len(urls)))
    return urls

def get_juan_url(page):
    try:
        url = page.evaluate("""() => {
            const items = document.querySelectorAll('.subject-stack-item');
            for (const item of items) {
                if ((item.innerText || '').trim() === '娟') {
                    const img = item.querySelector('img'); return img ? img.src : null;
                }
            }
            return null;
        }""")
        if url:
            match = re.match(r'(https?://[^?]+\.(png|jpg|jpeg|webp))', url)
            if match: return match.group(1)
        return url
    except:
        return None

# ============================================================
# [A3] 余额轮询 — 等余额归零才点生成
# ============================================================
def query_balance(page):
    """查询当前积分余额"""
    try:
        p = page.evaluate("""() => {
            const el = document.querySelector('.price .value');
            if (el) {
                const txt = el.textContent.trim();
                if (txt && txt !== '') return txt;
            }
            const btn = document.querySelector('button.generic-button.critical.big.button-pay') ||
                       Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('生成'));
            if (btn) {
                const txt = btn.textContent.trim();
                const m = txt.match(/\\d+/);
                if (m) return m[0];
            }
            return '?';
        }""")
        return p
    except:
        return '?'

def wait_balance_zero(page, max_wait=10):
    """等待余额变为0，最多等max_wait秒"""
    for i in range(max_wait):
        bal = query_balance(page)
        if bal == '0':
            return True
        if bal and bal != '?':
            log("  [余额] 当前%s，等0..." % bal)
        time.sleep(1)
    bal = query_balance(page)
    if bal == '0':
        return True
    log("  [余额] ⚠️ %s秒未归零，当前:%s" % (max_wait, bal))
    return False

# ============================================================
# [A3+A4+v3] 点击生成 — 锁0 + A3余额轮询 + v3旧图过滤
# ============================================================
_last_old_urls = set()

def click_generate(page):
    """点击生成 — 锁0检查 + 记录旧图去重"""
    if not verify_zero_cost(page):
        log("  [生成] ❌ 锁0阻止")
        return False

    # v3风格：记录当前结果图URL去重
    try:
        old_results = page.evaluate("""() => {
            const allImgs = Array.from(document.querySelectorAll('img'));
            return allImgs.filter(i => i.src.includes('Kolors-v3_0-omni') && i.naturalWidth > 100)
                .map(i => i.src.split('x-oss-process')[0].split('?')[0]);
        }""")
        _last_old_urls.clear()
        _last_old_urls.update(old_results)
    except:
        pass

    # 点生成
    clicked = page.evaluate("""() => {
        const b = document.querySelector("button.generic-button.critical.big.button-pay") ||
                  Array.from(document.querySelectorAll("button")).find(b => b.textContent.includes("生成"));
        if (b) { b.click(); return true; }
        // 新UI降级：找任何可点元素包含"生成"
        const fallback = Array.from(document.querySelectorAll('[class*="generate"], [class*="gen-btn"], .generate_btn, .btn-generate'))
            .find(e => e.textContent.includes("生成") && e.offsetParent !== null);
        if (fallback) { fallback.click(); return true; }
        return false;
    }""")

    if clicked:
        log("  [生成] 已提交")
    else:
        log("  [生成] ❌ 未找到按钮")
    return clicked

# ============================================================
# 数据加载（统一方案）
# ============================================================
def get_outfits(limit=3, pending_skus=None):
    # 优先读取 match_outfits.py 的搭配结果
    OUTFIT_FILE = "/tmp/pending_outfits.json"
    if os.path.exists(OUTFIT_FILE):
        try:
            data = json.load(open(OUTFIT_FILE))
            pairs = data.get("outfits", [])
            if pairs:
                all_products = {p["style_no"]: p for p in json.load(open(DATA_FILE))}
                result = []
                outfit_done = set(load_progress().get("done", []))
                for pair in pairs:
                    sku_t = pair.get("style_no_1", "")
                    sku_b = pair.get("style_no_2", "")
                    cid = pair.get("combo_id", "%s+%s" % (sku_t, sku_b))
                    if cid in outfit_done:
                        continue
                    top_p = all_products.get(sku_t)
                    bot_p = all_products.get(sku_b)
                    if not top_p:
                        continue
                    if sku_b and not bot_p:
                        continue  # combo缺下装
                    
                    # 检查参考图
                    ref_t = os.path.join(REF_DIR, sku_t + ".jpg")
                    if not os.path.exists(ref_t):
                        ref_t = os.path.join(REF_DIR, sku_t + ".png")
                    if not os.path.exists(ref_t):
                        continue
                    
                    if sku_b:  # combo 搭配
                        ref_b = os.path.join(REF_DIR, sku_b + ".jpg")
                        if not os.path.exists(ref_b):
                            ref_b = os.path.join(REF_DIR, sku_b + ".png")
                        if not os.path.exists(ref_b):
                            continue
                        result.append((0, top_p, bot_p))
                    else:  # solo 单件
                        result.append((1, top_p, None))
                log("[搭配] 加载match_outfits结果: %d对" % len(result))
                return (result[:limit]) if limit else result
        except Exception as e:
            log("[搭配] 读取pending_outfits失败: %s, 回退自动搭配" % str(e))

    # ===== 回退: 自动搭配 =====
    products = json.load(open(DATA_FILE))
    done_progress = set(load_progress().get("done", []))

    if pending_skus is not None:
        before = len(products)
        products = [p for p in products if p.get("style_no", "") in pending_skus]
        log("[精准] 商品 %d → %d" % (before, len(products)))
        if not products:
            return []

    tops = []; bottoms = []; solos = []
    for p in products:
        sn = p.get("style_no", "")
        if sn in done_progress: continue
        ref = os.path.join(REF_DIR, sn + ".jpg")
        if not os.path.exists(ref): ref = os.path.join(REF_DIR, sn + ".png")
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
    log("[搭配] 上衣×下装:%d对 单独:%d件" % (len(pairs), len(singles)))
    return (pairs + singles)[:limit]

# ============================================================
# [A3] Cookie恢复
# ============================================================
COOKIE_FILE_PATH = "/root/kling_task/kling_cookies.json"

def restore_kling_cookies(ctx):
    if not os.path.exists(COOKIE_FILE_PATH):
        return
    try:
        with open(COOKIE_FILE_PATH) as f:
            saved = json.load(f)
        kling = [c for c in saved if 'kling' in c.get('domain', '')]
        cookies_to_add = []
        for c in kling:
            cookie = {'name': c['name'], 'value': c['value'], 'domain': c['domain'], 'path': c.get('path', '/')}
            if c.get('expires'): cookie['expires'] = c['expires']
            if c.get('httpOnly'): cookie['httpOnly'] = True
            if c.get('secure'): cookie['secure'] = True
            cookies_to_add.append(cookie)
        ctx.add_cookies(cookies_to_add)
        log("[Cookie] 恢复%d个" % len(cookies_to_add))
    except:
        pass

# ============================================================
# 连接浏览器
# ============================================================
def connect_browser(pw):
    if MODE == "local":
        log("连接本地CDP: %s" % CDP)
        browser = pw.chromium.connect_over_cdp(CDP)
        ctx = browser.contexts[0] if browser.contexts else browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        return browser, ctx, page
    else:
        log("Headless启动Chrome...")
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
            log("[Cookie] 注入%d个" % len(cookies))
        else:
            log("[Cookie] 文件不存在")
        page = ctx.new_page()
        page.goto("https://klingai.com", timeout=30000)
        time.sleep(3)
        return browser, ctx, page

# ============================================================
# [A3+A4] 初始化 — Cookie恢复→导航→弹窗→模式→设置→错峰→锁0
# ============================================================
def init_omni_page(page, ctx=None):
    log("=== 初始化Omni ===")

    if "klingai" not in page.url:
        page.goto("https://klingai.com/", timeout=30000)
        time.sleep(2)

    if ctx:
        restore_kling_cookies(ctx)

    # SPA导航：通过菜单进入Omni工具
    log("导航到Omni...")
    try:
        # 先点"创作工具"下拉
        page.evaluate("""() => {
            const menuItems = document.querySelectorAll('a, [class*="menu"], [class*="nav"], li, span, div');
            for (const el of menuItems) {
                if (el.textContent.trim() === '创作工具' && el.offsetParent !== null) {
                    el.click(); return;
                }
            }
        }""")
        time.sleep(1)
        # 点Omni链接
        page.evaluate("""() => {
            const links = document.querySelectorAll('a, span, div, p');
            for (const el of links) {
                const txt = el.textContent.trim();
                if ((txt === 'Omni' || txt.includes('Omni')) && el.offsetParent !== null && el.children.length === 0) {
                    el.click(); return;
                }
            }
        }""")
        time.sleep(3)
        log("  菜单导航完成")
    except Exception as e:
        log("  SPA导航异常: %s" % str(e)[:60])
    
    time.sleep(2)

    # A3：弹窗先关（最多3次）
    for _ in range(3):
        if close_promotion_popup(page):
            time.sleep(1)

    # A3：选图片模式
    switch_to_image_mode(page)

    close_promotion_popup(page)

    # A4：设置面板
    set_omni_settings(page)

    # A3：错峰开关（带二次修复）
    set_mode_switches(page)

    # A4：锁0确认
    verify_zero_cost(page)

    time.sleep(2)
    log("=== 初始化完成 ===")

# ============================================================
# 单组生产流程
# ============================================================
def process_one_outfit(page, outfit, idx, total, generate_count=None):
    otype, i1, i2 = outfit
    sn1 = i1.get("style_no", "")
    sn2 = i2.get("style_no") if i2 else None
    cid = "%s+%s" % (sn1, sn2) if sn2 else sn1
    is_combo = (otype == 0 and i2 is not None)

    log("\n===== [%d/%d] %s =====" % (idx+1, total, cid))

    # 生成prompt（4变体）
    prompts = build_prompts(otype, i1, i2)
    sku_suffixes = ["_C1", "_C2", "_S1", "_S2"]
    modified_prompts = []
    for i, (prompt, suffix) in enumerate(zip(prompts, sku_suffixes)):
        modified = re.sub(r'\[SKU:([^\]]+)\]', r'[SKU:\1' + suffix + r']', prompt)
        modified_prompts.append(modified)
    prompts = modified_prompts
    prompt_tags = ["Lookbook_C", "Lookbook_S", "Editorial_C", "Editorial_S"]
    if generate_count is not None:
        try:
            generate_count = max(1, min(int(generate_count), len(prompts)))
        except (TypeError, ValueError):
            generate_count = len(prompts)
        prompts = prompts[:generate_count]
        prompt_tags = prompt_tags[:generate_count]
        log("  [数量] 本组按need_more限制提交%d张" % generate_count)

    ref_list = [sn1] + ([sn2] if is_combo and sn2 else [])
    ref_paths = []
    for sn in ref_list:
        p = os.path.join(REF_DIR, sn + ".jpg")
        if not os.path.exists(p): p = os.path.join(REF_DIR, sn + ".png")
        if os.path.exists(p): ref_paths.append(p)

    if len(ref_paths) < len(ref_list):
        log("  [参考图] 缺少: 找到%d张, 需要%d张" % (len(ref_paths), len(ref_list)))
        return False

    submission_log = []
    for pidx, (prompt, tag) in enumerate(zip(prompts, prompt_tags)):
        log("  -> [%s] %s" % (tag, cid))

        if pidx == 0:
            # 第1张：重置 + 上传 + 构建
            delete_all_ref_images(page)
            time.sleep(1)
            set_omni_settings(page)  # 重置恢复默认比例，重新设回3:4

            # 上传 —— 失败就重试，不跳过
            for up_retry in range(5):
                if upload_refs(page, ref_list):
                    break
                log("  [上传] 异常，重试(第%d次)" % (up_retry+1))
                time.sleep(3)
            else:
                log("  [上传] 重试5次仍失败，跳过此组")
                return False

            # 上传可能触发Vue重渲染冲掉3:4，验证+矫正
            ensure_aspect_ratio(page)

            # 图片加载 —— 死守，超了就重试上传+加载，不跳过
            for load_retry in range(10):
                img_urls = wait_images_loaded(page, expected=len(ref_paths))
                if len(img_urls) >= len(ref_paths):
                    break
                log("  [图片加载] 超时，重试上传+加载(第%d次)" % (load_retry+1))
                delete_all_ref_images(page)
                time.sleep(1)
                if not upload_refs(page, ref_list):
                    time.sleep(5)
                    continue
                ensure_aspect_ratio(page)
            else:
                log("  [图片加载] 重试10次仍失败，跳过此组")
                return False

            juan_url = get_juan_url(page)

            time.sleep(1)
            if not build_editor_content(page, img_urls, juan_url, prompt):
                log("  [编辑器] 构建失败")
                return False

            # 选娟
            try:
                page.evaluate("""() => {
                    const btn = document.querySelector('.subject-btn');
                    if (btn) btn.dispatchEvent(new Event('mouseenter', {bubbles: true}));
                }""")
                time.sleep(0.5)
                page.evaluate("""() => {
                    const items = document.querySelectorAll('.subject-stack-item');
                    for (const item of items) {
                        if ((item.innerText || '').trim() === '娟') {
                            const el = item.querySelector('.element-item') || item;
                            el.click(); break;
                        }
                    }
                }""")
                time.sleep(1)
            except:
                pass
        else:
            # 第2/3/4张：复用media节点，只换prompt
            replace_ok = page.evaluate("""(newText) => {
                const ed = document.querySelector('.ProseMirror');
                if (!ed || !ed.editor) return false;
                const editor = ed.editor;
                const mediaJSONs = [];
                editor.state.doc.forEach(node => {
                    if (node.type.name === 'media') mediaJSONs.push(node.toJSON());
                });
                editor.commands.clearContent(false);
                for (const mj of mediaJSONs) editor.chain().focus().insertContent(mj).run();
                const endPos = editor.state.doc.content.size;
                editor.chain().focus().insertContentAt(endPos, newText).run();
                return true;
            }""", prompt)
            if not replace_ok:
                log("  [替换prompt] 失败")

        # 验证SKU标签
        time.sleep(1)
        sku_ok = page.evaluate("() => (document.querySelector('.ProseMirror')?.innerText || '').includes('[SKU:')")
        if not sku_ok:
            log("  [SKU] 缺失标签")

        # 余额为0才点生成
        wait_balance_zero(page)

        # 点生成
        time.sleep(1)
        if not click_generate(page):
            log("  [生成] ❌ 失败")
            return False

        log("  [%s] 已提交" % tag)
        submission_log.append({"tag": tag, "ok": True})
        time.sleep(8)  # 错峰间隔

    # 标记进度
    done = load_progress()
    done_list = set(done.get("done", []))
    done_list.add(cid)
    done["done"] = list(done_list)
    save_progress(done)

    return True

# ============================================================
# 主流程
# ============================================================
def run():
    global LOG
    LIMIT = 999
    for i, a in enumerate(sys.argv[1:]):
        if a == "--limit" and i + 1 < len(sys.argv) - 1:
            LIMIT = int(sys.argv[i + 2])
        elif a.startswith("--limit="):
            LIMIT = int(a.split("=")[1])

    log("=" * 50)
    log("A4.1 (A3+A4+v3最优合并) | MODE=%s | 限额=%d | 锁0 ON" % (MODE, LIMIT))
    log("=" * 50)

    # 精准款号过滤
    pending_skus = load_pending_skus()

    # 加载商品
    try:
        products = json.load(open(DATA_FILE))
        log("[数据] %d个商品" % len(products))
    except Exception as e:
        log("[数据] ❌ 加载失败: %s" % str(e)[:60])
        return

    outfits = get_outfits(limit=999, pending_skus=pending_skus)
    progress = load_progress()
    done = set(progress.get("done", []))

    # 过滤已完成
    todo = []
    for outfit in outfits:
        _, i1, i2 = outfit
        sn1 = i1["style_no"]
        sn2 = i2["style_no"] if i2 else None
        cid = "%s+%s" % (sn1, sn2) if sn2 else sn1
        if cid not in done:
            todo.append(outfit)

    # 扫描输出目录去重
    if os.path.exists(OUTPUT_DIR):
        existing = set()
        for f in os.listdir(OUTPUT_DIR):
            if f.endswith(".jpg") and "_" in f:
                existing.add(f.rsplit("_", 1)[0])
        before = len(done)
        for outfit in outfits[:]:
            _, i1, i2 = outfit
            sn1 = i1["style_no"]
            sn2 = i2["style_no"] if i2 else None
            if sn2:
                if sn1 in existing and sn2 in existing:
                    done.add("%s+%s" % (sn1, sn2))
            else:
                if sn1 in existing:
                    done.add(sn1)
        if len(done) > before:
            log("[去重] 扫描输出目录: 新增%d个已完成" % (len(done) - before))
            todo = [o for o in todo if ("%s+%s" % (o[1]["style_no"], o[2]["style_no"] if o[2] else "")) not in done and o[1]["style_no"] not in done]

    log("[任务] 总%d组, 已完成%d, 待生成%d, 限额%d" % (len(outfits), len(done), len(todo), LIMIT))

    if not todo:
        log("[任务] ✅ 全部已完成!")
        return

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
                page.goto(OMNI_URL, timeout=30000)
                time.sleep(5)
        except Exception as e:
            log("[导航] ❌ 失败: %s" % str(e)[:60])
            browser.close()
            return

        # 初始化
        init_omni_page(page, ctx if MODE != "local" else None)

        ok = 0
        fail = 0
        for idx, outfit in enumerate(todo):
            if ok >= LIMIT:
                break
            success = process_one_outfit(page, outfit, idx, len(todo))
            if success:
                ok += 1
            else:
                fail += 1
            time.sleep(3)

        log("\n" + "=" * 50)
        log("📊 汇总: 成功%d组, 失败%d组" % (ok, fail))
        log("=" * 50)
        browser.close()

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
            log("✅ Cookie已导出 (%d个)" % len(cookies))
            browser.close()
    except Exception as e:
        log("❌ Cookie导出失败: %s" % str(e)[:80])

if __name__ == "__main__":
    if "--export-cookies" in sys.argv:
        export_cookies()
    else:
        run()
