#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
服装搭配算法脚本 - outfit_matcher.py
兮楠女装商城AI生图搭配方案生成器

功能：
1. 从 fashion.db 读取服装数据
2. 按规则分类（上装/下装/连衣裙/套装）
3. 实现颜色协调+风格匹配算法
4. 确保每条下装至少被搭配2次
5. 输出搭配结果供AI生图使用

作者：AI Assistant
日期：2025-01
"""

import sqlite3
import json
import random
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
from enum import Enum

# ============================================================
# 常量定义
# ============================================================

# 上装分类列表（sub_category）
TOPS_SUBCATEGORIES = {
    '短袖T恤', '长袖T恤', '短袖衬衫', '长袖衬衫', '小衫', '长袖小衫',
    '打底衫', '针织衫', '短袖针织衫', '长袖针织衫', '套头衫', '卫衣',
    '吊带', '背心', '内衣背心', '防晒服', '外套', '夹克', '马甲',
    '针织背心', '夏季', '春季'
}

# 下装分类列表（sub_category）
BOTTOMS_SUBCATEGORIES = {
    '半身裙', '短裙', 'A字裙', '百褶裙', '长裤', '九分裤',
    '休闲裤', '休闲长裤', '牛仔裤', '短裤'
}

# 连衣裙分类关键词（sub_category含"连衣裙"）
DRESS_KEYWORD = '连衣裙'

# 套装分类关键词（sub_category含"套"且非连衣裙）
SUIT_KEYWORD = '套'

# ============================================================
# 颜色协调表定义
# ============================================================

# 基础色系分组（颜色名→色系）
COLOR_FAMILIES = {
    # 白色系
    '白色': 'white', '本白': 'white', '米白': 'white', '米色': 'white', '米黄': 'white',
    '杏色': 'beige', '杏色花': 'beige',
    
    # 粉色系
    '浅粉': 'pink', '粉色': 'pink',
    
    # 紫色系
    '浅紫': 'purple', '紫花': 'purple',
    
    # 绿色系
    '浅绿': 'green', '中绿': 'green', '绿格条': 'green',
    
    # 蓝色系
    '浅蓝': 'blue', '中蓝': 'blue', '深蓝': 'blue', '深蓝色': 'blue', '蓝格条': 'blue',
    '蓝花': 'blue', '藏青': 'blue', '灰蓝': 'blue',
    
    # 黄色系
    '明黄': 'yellow', '黄格条': 'yellow', '黄花': 'yellow', '中黄': 'yellow',
    
    # 橙色系
    '橙色': 'orange',
    
    # 棕色系
    '卡其': 'brown', '咖色格条': 'brown', '棕黄': 'brown', '深咖': 'brown',
    
    # 灰色系
    '浅灰': 'gray', '中灰': 'gray', '深灰': 'gray', '银色': 'gray', '灰格条': 'gray',
    
    # 红色系
    '红格条': 'red', '红花': 'red',
    
    # 黑色系
    '黑色': 'black', '黑格条': 'black',
    
    # 白色格条
    '白格条': 'white',
    
    # 花色（单独处理）
    '粉花': 'floral', '紫花': 'floral', '绿格条': 'floral', '蓝花': 'floral',
    '黄格条': 'floral', '灰格条': 'floral', '白格条': 'floral', '黑格条': 'floral',
    '红格条': 'floral', '咖色格条': 'floral'
}

# 同色系搭配加分（颜色完全相同或同色系）
SAME_COLOR_BONUS = 3

# 经典搭配组合（加分）
CLASSIC_COMBOS = {
    frozenset(['white', 'black']),      # 黑白配
    frozenset(['white', 'blue']),       # 白蓝配
    frozenset(['black', 'gray']),       # 黑灰配
    frozenset(['black', 'white']),      # 黑百配（通用）
    frozenset(['white', 'beige']),      # 白卡其
    frozenset(['white', 'brown']),      # 白棕配
    frozenset(['beige', 'brown']),      # 卡其棕配
    frozenset(['blue', 'white']),       # 蓝白配
    frozenset(['blue', 'gray']),        # 蓝灰配
    frozenset(['gray', 'white']),       # 灰白配
    frozenset(['gray', 'beige']),       # 灰卡其
    frozenset(['black', 'blue']),       # 黑色深蓝
    frozenset(['black', 'brown']),      # 黑色棕色
    frozenset(['pink', 'white']),       # 粉白配
    frozenset(['pink', 'gray']),        # 粉灰配
    frozenset(['green', 'white']),      # 绿白配
    frozenset(['yellow', 'blue']),      # 黄蓝撞色
    frozenset(['orange', 'blue']),      # 橙蓝撞色
}

# 撞色组合（减分，避免）
CLASHING_COMBOS = {
    frozenset(['red', 'green']),        # 红绿撞色
    frozenset(['red', 'yellow']),       # 红黄撞色
    frozenset(['orange', 'purple']),    # 橙紫撞色
    frozenset(['pink', 'green']),       # 粉绿不太协调
}

# ============================================================
# 风格匹配定义
# ============================================================

# 风格分组（相近风格可以互搭）
STYLE_GROUPS = {
    '通勤': ['通勤', '轻奢风', '韩版'],
    '休闲': ['休闲', '韩版', '学院'],
    '学院': ['学院', '休闲', '韩版'],
    '淑女': ['淑女', '轻文艺', '瑞丽', '轻奢风'],
    '轻文艺': ['轻文艺', '淑女', '瑞丽'],
    '瑞丽': ['瑞丽', '轻文艺', '淑女', '轻奢风'],
    '轻奢风': ['轻奢风', '通勤', '淑女', '瑞丽'],
    '韩版': ['韩版', '休闲', '通勤', '甜酷'],
    '甜酷': ['甜酷', '韩版'],
}

# 默认风格（未标注时）
DEFAULT_STYLE = '休闲'

# ============================================================
# 英文分类映射（供AI生图prompt使用）
# ============================================================

CATEGORY_EN_MAP = {
    # 上装
    '短袖T恤': 'short-sleeve T-shirt',
    '长袖T恤': 'long-sleeve T-shirt',
    '短袖衬衫': 'short-sleeve shirt',
    '长袖衬衫': 'long-sleeve shirt',
    '小衫': 'blouse',
    '长袖小衫': 'long-sleeve blouse',
    '打底衫': 'base layer top',
    '针织衫': 'knit sweater',
    '短袖针织衫': 'short-sleeve knit',
    '长袖针织衫': 'long-sleeve knit',
    '套头衫': 'pullover',
    '卫衣': 'hoodie',
    '吊带': 'tank top',
    '背心': 'vest',
    '内衣背心': 'camisole',
    '防晒服': 'sun protection jacket',
    '外套': 'jacket',
    '夹克': 'jacket',
    '马甲': 'vest',
    '针织背心': 'knit vest',
    
    # 下装
    '半身裙': 'midi skirt',
    '短裙': 'mini skirt',
    'A字裙': 'A-line skirt',
    '百褶裙': 'pleated skirt',
    '长裤': 'pants',
    '九分裤': 'capri pants',
    '休闲裤': 'casual pants',
    '休闲长裤': 'casual long pants',
    '牛仔裤': 'jeans',
    '短裤': 'shorts',
    
    # 连衣裙
    '无袖连衣裙': 'sleeveless dress',
    '短袖连衣裙': 'short-sleeve dress',
    '长袖连衣裙': 'long-sleeve dress',
    '吊带连衣裙': 'strap dress',
    '背带连衣裙': 'overall dress',
    '套装连衣裙': 'suit dress',
    '连衣裙': 'dress',
    
    # 套装
    '上下套': 'two-piece set',
    '里外套': 'layered set',
    '套装': 'suit set',
    '套装连衣裙': 'suit dress',
}

# ============================================================
# 数据类定义
# ============================================================

@dataclass
class ClothingItem:
    """服装单品数据类"""
    style_no: str
    sub_category: str
    color: str
    style: str
    season: str = ''
    main_category: str = ''
    
    def get_color_family(self) -> str:
        """获取颜色所属色系"""
        return COLOR_FAMILIES.get(self.color, 'other')
    
    def get_category_en(self) -> str:
        """获取英文分类名"""
        return CATEGORY_EN_MAP.get(self.sub_category, self.sub_category)
    
    def get_style_group(self) -> List[str]:
        """获取可搭配的风格组"""
        style_key = self.style if self.style else DEFAULT_STYLE
        return STYLE_GROUPS.get(style_key, [style_key])

# ============================================================
# 搭配评估类
# ============================================================

class OutfitMatcher:
    """服装搭配匹配器"""
    
    def __init__(self, db_path: str):
        """
        初始化匹配器
        
        Args:
            db_path: SQLite数据库路径
        """
        self.db_path = db_path
        self.tops: List[ClothingItem] = []      # 上装列表
        self.bottoms: List[ClothingItem] = []   # 下装列表
        self.dresses: List[ClothingItem] = []   # 连衣裙列表
        self.suits: List[ClothingItem] = []      # 套装列表
        self.bottom_match_count: Dict[str, int] = {}  # 下装被搭配次数
        
    def load_data(self) -> None:
        """从数据库加载并分类服装数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 查询所有有库存的服装
        query = """
            SELECT style_no, main_category, sub_category, color, style, season
            FROM products
            WHERE (total_stock > 0 OR stock_quantity > 0 OR quantity > 0)
            AND color IS NOT NULL AND color != ''
            AND sub_category IS NOT NULL AND sub_category != ''
        """
        cursor.execute(query)
        
        for row in cursor.fetchall():
            style_no, main_category, sub_category, color, style, season = row
            
            item = ClothingItem(
                style_no=style_no,
                sub_category=sub_category,
                color=color,
                style=style or DEFAULT_STYLE,
                season=season or '',
                main_category=main_category or ''
            )
            
            # 分类逻辑
            if self._is_dress(sub_category):
                self.dresses.append(item)
            elif self._is_suit(sub_category):
                self.suits.append(item)
            elif self._is_top(sub_category, main_category):
                self.tops.append(item)
            elif self._is_bottom(sub_category):
                self.bottoms.append(item)
                self.bottom_match_count[style_no] = 0
        
        conn.close()
        
        print(f"[数据加载] 上装: {len(self.tops)}, 下装: {len(self.bottoms)}, "
              f"连衣裙: {len(self.dresses)}, 套装: {len(self.suits)}")
    
    def _is_top(self, sub_category: str, main_category: str) -> bool:
        """判断是否为上装"""
        if main_category == '上衣':
            return True
        return sub_category in TOPS_SUBCATEGORIES
    
    def _is_bottom(self, sub_category: str) -> bool:
        """判断是否为下装"""
        return sub_category in BOTTOMS_SUBCATEGORIES
    
    def _is_dress(self, sub_category: str) -> bool:
        """判断是否为连衣裙"""
        return DRESS_KEYWORD in sub_category
    
    def _is_suit(self, sub_category: str) -> bool:
        """判断是否为套装"""
        if DRESS_KEYWORD in sub_category:
            return False
        return SUIT_KEYWORD in sub_category
    
    def evaluate_color_match(self, top: ClothingItem, bottom: ClothingItem) -> Tuple[float, str]:
        """
        评估颜色搭配得分
        
        Returns:
            (得分, 匹配原因)
        """
        top_family = top.get_color_family()
        bottom_family = bottom.get_color_family()
        
        # 花色与任何色都较百搭
        if top_family == 'floral' or bottom_family == 'floral':
            # 花色搭配纯色，加分
            if top_family != bottom_family:
                return 2.0, 'color_floral_mix'
            return 1.0, 'color_similar'
        
        # 同色系/相同颜色，高分
        if top_family == bottom_family:
            return SAME_COLOR_BONUS, 'color_same_family'
        
        # 经典搭配组合
        color_set = frozenset([top_family, bottom_family])
        if color_set in CLASSIC_COMBOS:
            return 2.5, 'color_classic'
        
        # 撞色组合，低分
        if color_set in CLASHING_COMBOS:
            return -1.0, 'color_clash'
        
        # 中性色（白、灰、黑、米）搭配任何色都较安全
        neutral_colors = {'white', 'gray', 'black', 'beige'}
        if top_family in neutral_colors or bottom_family in neutral_colors:
            return 1.5, 'color_neutral'
        
        # 默认相近色系可搭配
        return 1.0, 'color_compatible'
    
    def evaluate_style_match(self, top: ClothingItem, bottom: ClothingItem) -> Tuple[float, str]:
        """
        评估风格搭配得分
        
        Returns:
            (得分, 匹配原因)
        """
        top_styles = top.get_style_group()
        bottom_style = bottom.style or DEFAULT_STYLE
        
        # 完全匹配
        if bottom_style in top_styles:
            return 2.0, 'style_match'
        
        # 相近风格（交叉检查）
        for style in top_styles:
            if style in STYLE_GROUPS.get(bottom_style, []):
                return 1.5, 'style_similar'
        
        # 默认风格总是可以搭配
        if bottom_style == DEFAULT_STYLE or top.style == DEFAULT_STYLE:
            return 1.0, 'style_default'
        
        return 0.5, 'style_different'
    
    def calculate_match_score(self, top: ClothingItem, bottom: ClothingItem) -> Dict:
        """
        计算完整搭配得分和原因
        
        Returns:
            包含得分和各维度原因的字典
        """
        color_score, color_reason = self.evaluate_color_match(top, bottom)
        style_score, style_reason = self.evaluate_style_match(top, bottom)
        
        total_score = color_score + style_score
        reasons = [color_reason, style_reason]
        
        # 组合原因描述
        match_reasons = []
        if 'color_same' in color_reason or 'color_classic' in color_reason:
            match_reasons.append('颜色协调')
        if 'style_match' in style_reason or 'style_similar' in style_reason:
            match_reasons.append('风格匹配')
        
        match_reason = '+'.join(match_reasons) if match_reasons else 'basic_match'
        
        return {
            'total_score': total_score,
            'color_score': color_score,
            'style_score': style_score,
            'color_reason': color_reason,
            'style_reason': style_reason,
            'match_reason': match_reason
        }
    
    def allocate_pairs(self) -> List[Dict]:
        """
        核心算法：分配上下装搭配对
        
        分配策略：
        1. 优先给还没凑够2次的下装分配
        2. 每次选择得分最高的搭配
        3. 确保每条下装至少被搭配2次
        4. 每件上装最多搭2条下装（充分利用上装资源）
        """
        pairs = []
        
        if not self.tops or not self.bottoms:
            print("[警告] 上装或下装为空，无法生成搭配")
            return pairs
        
        num_tops = len(self.tops)
        num_bottoms = len(self.bottoms)
        
        # 每件上装最多搭配的下装数量
        # 策略：确保每条下装至少2次，上装轮流搭配
        max_pairs_per_top = 2  # 每件上装最多搭2条下装
        
        print(f"[分配策略] 每件上装最多搭{max_pairs_per_top}条下装，"
              f"每条下装需至少2次搭配")
        
        # 重置匹配计数
        self.bottom_match_count = {b.style_no: 0 for b in self.bottoms}
        
        # 按下装被搭配次数排序（未达标的优先）
        bottom_pool = self.bottoms.copy()
        
        # 迭代分配：直到所有下装都达标
        max_iterations = num_tops * max_pairs_per_top * 3  # 防止死循环
        top_usage_count = {t.style_no: 0 for t in self.tops}  # 记录每件上装已搭配次数
        
        for iteration in range(max_iterations):
            # 检查是否所有下装都达标
            all_satisfied = all(
                self.bottom_match_count[b.style_no] >= 2
                for b in self.bottoms
            )
            
            if all_satisfied:
                print(f"[完成] 所有下装达标，共分配 {len(pairs)} 对搭配")
                break
            
            # 找出还需要搭配的下装（未达标的优先）
            needed_bottoms = [
                b for b in bottom_pool
                if self.bottom_match_count[b.style_no] < 2
            ]
            
            # 当前轮次的上装（轮流使用）
            top_idx = iteration % num_tops
            top = self.tops[top_idx]
            
            # 检查该上装是否还有配额
            if top_usage_count[top.style_no] >= max_pairs_per_top:
                continue
            
            # 为当前上装找最佳下装
            best_match = None
            best_score = -float('inf')
            best_bottom = None
            
            for bottom in needed_bottoms:
                # 该下装已被此上装搭配过，跳过
                if any(p['top']['style_no'] == top.style_no and 
                       p['bottom']['style_no'] == bottom.style_no for p in pairs):
                    continue
                
                score_info = self.calculate_match_score(top, bottom)
                final_score = score_info['total_score']
                
                # 给未达标下装加分优先权（关键策略）
                if self.bottom_match_count[bottom.style_no] < 2:
                    final_score += 5.0  # 优先给未达标下装，大幅加分
                
                # 相同上装第二次搭配略微降低分数
                if top_usage_count[top.style_no] > 0:
                    final_score -= 0.3
                
                # 随机性（增加多样性）
                final_score += random.uniform(0, 0.3)
                
                if final_score > best_score:
                    best_score = final_score
                    best_match = score_info
                    best_bottom = bottom
            
            if best_bottom:
                pair = {
                    'top': {
                        'style_no': top.style_no,
                        'sub_category': top.sub_category,
                        'color': top.color,
                        'style': top.style,
                        'category_en': top.get_category_en()
                    },
                    'bottom': {
                        'style_no': best_bottom.style_no,
                        'sub_category': best_bottom.sub_category,
                        'color': best_bottom.color,
                        'style': best_bottom.style,
                        'category_en': best_bottom.get_category_en()
                    },
                    'match_reason': best_match['match_reason'],
                    'match_score': best_match['total_score'],
                    'render_type': 'outfit'
                }
                pairs.append(pair)
                self.bottom_match_count[best_bottom.style_no] += 1
                top_usage_count[top.style_no] += 1
        
        # 如果迭代结束还有下装未达标，继续补充
        if not all(self.bottom_match_count[b.style_no] >= 2 for b in self.bottoms):
            print(f"[补充] 迭代结束，继续补充未达标下装...")
            # 找出未达标下装
            remaining_bottoms = [b for b in self.bottoms 
                                if self.bottom_match_count[b.style_no] < 2]
            
            for bottom in remaining_bottoms:
                # 找任意可搭配的上装
                for top in self.tops:
                    if top_usage_count[top.style_no] >= max_pairs_per_top:
                        continue
                    # 检查是否已搭配
                    if any(p['top']['style_no'] == top.style_no and 
                           p['bottom']['style_no'] == bottom.style_no for p in pairs):
                        continue
                    
                    score_info = self.calculate_match_score(top, bottom)
                    pair = {
                        'top': {
                            'style_no': top.style_no,
                            'sub_category': top.sub_category,
                            'color': top.color,
                            'style': top.style,
                            'category_en': top.get_category_en()
                        },
                        'bottom': {
                            'style_no': bottom.style_no,
                            'sub_category': bottom.sub_category,
                            'color': bottom.color,
                            'style': bottom.style,
                            'category_en': bottom.get_category_en()
                        },
                        'match_reason': score_info['match_reason'],
                        'match_score': score_info['total_score'],
                        'render_type': 'outfit'
                    }
                    pairs.append(pair)
                    self.bottom_match_count[bottom.style_no] += 1
                    top_usage_count[top.style_no] += 1
                    break
        
        return pairs
    
    def generate_outfit_pairs(self) -> List[Dict]:
        """
        主入口：生成完整搭配结果
        
        Returns:
            包含所有搭配结果的列表
        """
        # 加载数据
        self.load_data()
        
        # 生成搭配对
        outfit_pairs = self.allocate_pairs()
        
        # 生成单独渲染项
        solo_items = self._generate_solo_items()
        
        # 合并结果
        all_results = outfit_pairs + solo_items
        
        # 按类型排序（outfit在前，solo在后）
        all_results.sort(key=lambda x: (0 if x['render_type'] == 'outfit' else 1, 
                                         x.get('match_score', 0)), reverse=True)
        
        # 移除内部分数
        for item in all_results:
            if 'match_score' in item:
                del item['match_score']
        
        return all_results
    
    def _generate_solo_items(self) -> List[Dict]:
        """生成单独渲染的项（连衣裙、套装）"""
        solo_items = []
        
        # 连衣裙单独渲染
        for dress in self.dresses:
            solo_items.append({
                'top': {
                    'style_no': dress.style_no,
                    'sub_category': dress.sub_category,
                    'color': dress.color,
                    'style': dress.style,
                    'category_en': dress.get_category_en()
                },
                'bottom': None,
                'match_reason': 'solo_item',
                'render_type': 'solo'
            })
        
        # 套装单独渲染
        for suit in self.suits:
            solo_items.append({
                'top': {
                    'style_no': suit.style_no,
                    'sub_category': suit.sub_category,
                    'color': suit.color,
                    'style': suit.style,
                    'category_en': suit.get_category_en()
                },
                'bottom': None,
                'match_reason': 'suit_solo',
                'render_type': 'solo'
            })
        
        return solo_items
    
    def print_statistics(self, results: List[Dict]) -> None:
        """打印搭配统计信息"""
        outfits = [r for r in results if r['render_type'] == 'outfit']
        solos = [r for r in results if r['render_type'] == 'solo']
        
        # 统计下装搭配次数
        bottom_counts = {}
        for pair in outfits:
            bn = pair['bottom']['style_no']
            bottom_counts[bn] = bottom_counts.get(bn, 0) + 1
        
        min_count = min(bottom_counts.values()) if bottom_counts else 0
        max_count = max(bottom_counts.values()) if bottom_counts else 0
        
        print("\n" + "="*50)
        print("【搭配统计】")
        print(f"  搭配渲染(outfit): {len(outfits)} 对")
        print(f"  单独渲染(solo):   {len(solos)} 件")
        print(f"  - 连衣裙:         {len(self.dresses)} 件")
        print(f"  - 套装:           {len(self.suits)} 件")
        print(f"\n【下装搭配覆盖】")
        print(f"  下装总数:         {len(self.bottoms)} 条")
        print(f"  每条下装搭配次数: {min_count} ~ {max_count} 次")
        
        # 检查是否有下装未达标
        below_min = [bn for bn, cnt in bottom_counts.items() if cnt < 2]
        if below_min:
            print(f"  ⚠️ 未达标下装:    {len(below_min)} 条")
        else:
            print(f"  ✓ 所有下装均达标(≥2次)")
        
        print("="*50)


# ============================================================
# 主函数
# ============================================================

def generate_outfit_pairs(db_path: str = None) -> List[Dict]:
    """
    生成服装搭配结果
    
    Args:
        db_path: 数据库路径，默认为1号服务器路径
    
    Returns:
        搭配结果列表
    """
    if db_path is None:
        # 默认使用1号服务器数据库
        db_path = "sqlite:///ubuntu@81.70.233.90:/home/ubuntu/xinan-fashion/data/fashion.db"
        # 实际使用时通过SSH访问
        import os
        db_path = os.path.expanduser("~/.cache/outfit_matcher/fashion.db")
        
        # 如果本地没有缓存，则通过SSH获取
        if not os.path.exists(os.path.dirname(db_path)):
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        # 这里需要远程连接，实际使用见下方远程版本
        return generate_outfit_pairs_remote()
    
    matcher = OutfitMatcher(db_path)
    results = matcher.generate_outfit_pairs()
    matcher.print_statistics(results)
    
    return results


def generate_outfit_pairs_remote(
    ssh_host: str = "ubuntu@81.70.233.90",
    ssh_key: str = "/root/.ssh/keys/tencent.pem",
    db_path: str = "/home/ubuntu/xinan-fashion/data/fashion.db"
) -> List[Dict]:
    """
    从远程服务器生成搭配结果
    
    Args:
        ssh_host: SSH连接地址
        ssh_key: SSH密钥路径
        db_path: 服务器上数据库路径
    
    Returns:
        搭配结果列表
    """
    import subprocess
    import tempfile
    import os
    
    # 在远程服务器执行Python脚本并获取结果
    remote_script = '''
import sys
sys.path.insert(0, '/home/ubuntu/xinan-fashion/data')
from outfit_matcher import OutfitMatcher

matcher = OutfitMatcher('/home/ubuntu/xinan-fashion/data/fashion.db')
results = matcher.generate_outfit_pairs()
matcher.print_statistics(results)

import json
print("\\n===JSON_OUTPUT_START===")
print(json.dumps(results, ensure_ascii=False))
'''
    
    # SSH执行远程脚本
    cmd = [
        'ssh', '-i', ssh_key,
        '-o', 'StrictHostKeyChecking=no',
        ssh_host,
        f'cd /home/ubuntu/xinan-fashion/data && python3 -c "{remote_script}"'
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    
    if result.returncode != 0:
        print(f"[错误] 远程执行失败: {result.stderr}")
        # 降级为本地测试模式
        print("[降级] 切换到本地测试模式...")
        return generate_outfit_pairs_local_test()
    
    # 解析JSON输出
    output = result.stdout
    json_start = output.find("===JSON_OUTPUT_START===")
    if json_start != -1:
        json_str = output[json_start + len("===JSON_OUTPUT_START==="):].strip()
        return json.loads(json_str)
    
    return []


def generate_outfit_pairs_local_test() -> List[Dict]:
    """
    本地测试模式（使用模拟数据验证逻辑）
    """
    print("[测试模式] 使用本地模拟数据...")
    
    # 模拟数据
    test_tops = [
        ClothingItem("T001", "短袖T恤", "白色", "休闲"),
        ClothingItem("T002", "短袖T恤", "黑色", "休闲"),
        ClothingItem("T003", "针织衫", "米色", "淑女"),
        ClothingItem("T004", "衬衫", "浅蓝", "通勤"),
        ClothingItem("T005", "小衫", "粉色", "淑女"),
    ]
    
    test_bottoms = [
        ClothingItem("B001", "半身裙", "黑色", "休闲"),
        ClothingItem("B002", "牛仔裤", "深蓝", "休闲"),
        ClothingItem("B003", "长裤", "卡其", "通勤"),
    ]
    
    matcher = OutfitMatcher(":memory:")
    matcher.tops = test_tops
    matcher.bottoms = test_bottoms
    matcher.bottom_match_count = {b.style_no: 0 for b in test_bottoms}
    
    results = matcher.allocate_pairs()
    matcher.print_statistics(results)
    
    return results


def main():
    """主入口"""
    print("="*60)
    print("兮楠女装商城 - AI服装搭配生成器")
    print("="*60)
    
    # 直接使用远程模式
    results = generate_outfit_pairs_remote()
    
    if results:
        # 保存结果
        output_file = "./生图Scale/outfit_results.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        print(f"\n结果已保存到: {output_file}")
        print(f"总计搭配: {len(results)} 项")
    else:
        print("\n[错误] 未能生成搭配结果")


# ============================================================
# 模块接口
# ============================================================

if __name__ == "__main__":
    main()
else:
    # 作为模块导入时，暴露核心函数
    __all__ = ['generate_outfit_pairs', 'OutfitMatcher', 'ClothingItem', 'CATEGORY_EN_MAP']
