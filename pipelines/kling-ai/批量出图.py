#!/usr/bin/env python3
"""
[2026-05-23] 可灵批量出图 v1 — 搭配组合 → 可灵出图 → COS上传

用法：
  python3 kling_batch.py --limit 5     # 测试5组
  python3 kling_batch.py --resume      # 断点续传
  python3 kling_batch.py --full        # 全量224组
"""
from playwright.sync_api import sync_playwright
import json, time, os, sys, urllib.request, csv, random
from io import BytesIO
from PIL import Image
from pathlib import Path

# 配置
COOKIE_FILE = '/tmp/kling_cookies_final.json'
OUTFITS_FILE = '/media/zhengjie/WORKSPACE/003/test/outfit_results.json'
OUTPUT_DIR = '/tmp/kling_batch_output'
PROGRESS_FILE = '/tmp/kling_batch_progress.json'
COS_BUCKET = 'diansanshop-bj-1409276184'
COS_REGION = 'ap-beijing'
LOG_FILE = '/tmp/kling_batch.log'

os.makedirs(OUTPUT_DIR, exist_ok=True)

def log(msg):
    t = time.strftime('%H:%M:%S')
    print(f'[{t}] {msg}', flush=True)
    with open(LOG_FILE, 'a') as f:
        f.write(f'[{t}] {msg}\n')

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        return json.load(open(PROGRESS_FILE))
    return {'done': [], 'idx': 0}

def save_progress(d):
    json.dump(d, open(PROGRESS_FILE, 'w'), ensure_ascii=False)

def download_image(url, out_path):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=30)
        data = resp.read()
        with open(out_path, 'wb') as f:
            f.write(data)
        return True
    except:
        return False

def run():
    # 加载搭配数据
    outfits = json.load(open(OUTFITS_FILE))
    combos = [o for o in outfits if o.get('bottom')]  # 只取搭配
    log(f'搭配总数: {len(combos)} 组')
    
    # 加载进度
    progress = load_progress()
    done = set(progress.get('done', []))
    
    # 参数
    limit = 10  # 默认10组
    if '--full' in sys.argv:
        limit = len(combos)
    elif '--limit' in sys.argv:
        idx = sys.argv.index('--limit')
        limit = int(sys.argv[idx+1])
    elif '--resume' in sys.argv:
        limit = len(combos)
    
    log(f'本次限额: {limit} 组, 已完成: {len(done)}')
    
    # 加载Cookie
    cookies = json.load(open(COOKIE_FILE))
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
        page = browser.new_page()
        
        # 登录
        page.goto('https://klingai.com', timeout=15000)
        page.context.add_cookies(cookies)
        page.goto('https://klingai.com/app/omni/new?ac=1', timeout=20000)
        time.sleep(3)
        page.evaluate("document.querySelectorAll('.el-overlay').forEach(e=>e.remove())")
        log('已登录')
        
        # 切图片生成
        page.click('text=图片生成')
        time.sleep(2)
        log('已切图片生成')
        
        ok = 0
        fail = 0
        
        for idx, outfit in enumerate(combos):
            if ok >= limit:
                break
            
            top = outfit['top']
            bot = outfit['bottom']
            cid = f"{top['style_no']}+{bot['style_no']}"
            
            if cid in done:
                log(f'[{idx+1}] ⏭ {cid} 已完成')
                continue
            
            log(f'[{idx+1}/{len(combos)}] {cid}')
            log(f'  上装: {top["style_no"]} ({top["color"]}/{top["style"]})')
            log(f'  下装: {bot["style_no"]} ({bot["color"]}/{bot["style"]})')
            
            # 下载参考图（上装）
            ref_top = f'/tmp/ref_{top["style_no"]}.jpg'
            ref_bot = f'/tmp/ref_{bot["style_no"]}.jpg'
            
            top_url = f'https://diansanshop-bj-1409276184.cos.ap-beijing.myqcloud.com/ref_images/{top["style_no"]}.jpg'
            bot_url = f'https://diansanshop-bj-1409276184.cos.ap-beijing.myqcloud.com/ref_images/{bot["style_no"]}.jpg'
            
            if not download_image(top_url, ref_top):
                log(f'  ❌ 下载上装图失败')
                fail += 1; continue
            if not download_image(bot_url, ref_bot):
                log(f'  ❌ 下载下装图失败')
                fail += 1; continue
            
            # 清空参考图
            try:
                reset_btn = page.query_selector('a.reset-option')
                if reset_btn: reset_btn.click(); time.sleep(2)
            except: pass
            
            # 上传两张参考图
            upload_area = page.query_selector('.omni-material-pool__material-item.upload')
            if upload_area:
                upload_area.click(); time.sleep(1)
                page.click('text=本地上传'); time.sleep(1)
                page.set_input_files("input[type='file']", [ref_top, ref_bot])
                time.sleep(4)
                log('  ✅ 已上传参考图')
            else:
                log(f'  ❌ 找不到上传按钮')
                fail += 1; continue
            
            # 输入提示词（简单）
            prompt = f"模特身穿{top['color']}的{top['style']}风格上装，搭配{bot['color']}的下装，全身照，纯色背景，自然光"
            pm = page.query_selector('.ProseMirror')
            if pm:
                pm.click(); pm.fill(prompt); time.sleep(1)
            
            # 生成
            page.click('button:has-text("生成")')
            
            # 等结果
            result_urls = []
            for i in range(30):
                time.sleep(5)
                urls = page.evaluate("""() => {
                    return Array.from(document.querySelectorAll('img'))
                        .filter(i => i.src.includes('Kolors') && i.naturalWidth > 300)
                        .map(i => i.src.split('x-oss-process')[0].replace(/[?&]$/, ''));
                }""")
                if urls:
                    result_urls = list(set(urls))
                    log(f'  ✅ 第{(i+1)*5}s: 获取{len(result_urls)}张')
                    break
            else:
                log(f'  ❌ 超时')
                fail += 1; continue
            
            # 下载结果（搭配图用组合命名）
            for ridx, src in enumerate(result_urls[:3]):
                suffix = '_c' if ridx == 0 else f'_s{ridx}'
                oname = f'{top["style_no"]}_{bot["style_no"]}{suffix}.jpg'
                opath = f'{OUTPUT_DIR}/{oname}'
                
                r = urllib.request.urlopen(src, timeout=60)
                img = Image.open(BytesIO(r.read()))
                if img.mode == 'RGBA': img = img.convert('RGB')
                img.save(opath, 'JPEG', quality=90)
                log(f'  📷 {oname} ({os.path.getsize(opath)//1024}KB)')
            
            done.add(cid)
            progress['done'] = list(done)
            progress['idx'] = idx
            save_progress(progress)
            ok += 1
        
        log(f'\n完成! 成功{ok}组, 失败{fail}')
        browser.close()

if __name__ == '__main__':
    run()
