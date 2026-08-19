import json
import re
from typing import Dict, List, Any
from collections import defaultdict

# ============================================================
# 1. 加载数据
# ============================================================

def load_data(file_path: str) -> List[Dict]:
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

# ============================================================
# 2. 各字段有效性判断
# ============================================================

def is_valid_value(value: Any) -> bool:
    """判断字段值是否有效（非空、非占位符）"""
    if value is None:
        return False
    if isinstance(value, str):
        invalid = ['', '---', '无', '未明确', '未提及', '未提供', 'nan', '无明确要求']
        if value.strip() in invalid:
            return False
        if value.strip() in ['无明确硬技能', '无明确软技能']:
            return False
        return True
    if isinstance(value, list):
        return len(value) > 0
    return True


def is_valid_salary(salary: Any) -> bool:
    """薪资格式校验：如 19000-26000 / 20k-35k / 150-250元/天"""
    if not salary or not isinstance(salary, str):
        return False
    s = salary.strip()
    patterns = [
        r'^\d+[-—]\d+$',                # 19000-26000
        r'^\d+[kK]?[-—]\d+[kK]?$',      # 20k-35k
        r'^\d+\.?\d*[-—]\d+\.?\d*万?$', # 1.5万-2.5万
        r'^\d+[-—]?\d*元?/天$',          # 150-250元/天
        r'^\d+[kK]$',                   # 25k（单值）
    ]
    return any(re.match(p, s) for p in patterns)


def is_valid_location(loc: Any) -> bool:
    if not loc or not isinstance(loc, str):
        return False
    invalid = ['---', '无', '未明确', 'nan', '异地招聘']
    if loc.strip() in invalid:
        return False
    return bool(re.search(r'[\u4e00-\u9fff]', loc) or re.search(r'[A-Za-z]', loc))


def is_valid_skill(skill: Any) -> bool:
    if not skill:
        return False
    if isinstance(skill, list):
        return len(skill) > 0
    if isinstance(skill, str):
        invalid = ['---', '无', '未明确', '未提及', '未提供', 'nan', '']
        if skill.strip() in invalid:
            return False
        return len(skill.strip()) > 1
    return False


def is_valid_experience(exp: Any) -> bool:
    if not exp or not isinstance(exp, str):
        return False
    invalid = ['---', '无', '未明确', 'nan', '']
    if exp.strip() in invalid:
        return False
    return bool(re.search(r'\d+', exp) or '经验' in exp or '年' in exp or '届' in exp)


def is_valid_education(edu: Any) -> bool:
    if not edu or not isinstance(edu, str):
        return False
    invalid = ['---', '无', '未明确', 'nan', '']
    if edu.strip() in invalid:
        return False
    keywords = ['本科', '硕士', '博士', '大专', '高中', '专科', '及以上', '以上']
    return any(k in edu for k in keywords)


def is_valid_position(pos: Any) -> bool:
    if not pos or not isinstance(pos, str):
        return False
    invalid = ['---', '无', '未明确', 'nan', '']
    if pos.strip() in invalid:
        return False
    return bool(re.search(r'[\u4e00-\u9fff]', pos) or re.search(r'[A-Za-z]', pos))

# ============================================================
# 3. 评估单条记录
# ============================================================

def evaluate_record(record: Dict) -> Dict:
    p = record.get('parsed', {})
    
    fields = {
        'position': (p.get('position'), is_valid_position),
        'salary': (p.get('salary'), is_valid_salary),
        'location': (p.get('location'), is_valid_location),
        'hard_skills': (p.get('hard_skills'), is_valid_skill),
        'soft_skills': (p.get('soft_skills'), is_valid_skill),
        'education': (p.get('education'), is_valid_education),
        'experience': (p.get('experience'), is_valid_experience),
        'ai_stack': (p.get('ai_stack'), is_valid_skill),
    }
    
    valid_flags = {}
    for name, (value, checker) in fields.items():
        valid_flags[name] = 1.0 if checker(value) else 0.0
    
    completeness = sum(valid_flags.values()) / len(valid_flags)
    
    return {
        'company': record.get('company'),
        'row_idx': record.get('row_idx'),
        'valid_fields': valid_flags,
        'completeness': completeness,
    }

# ============================================================
# 4. 批量评估 & 统计
# ============================================================

def evaluate_all(data: List[Dict], limit: int = 30) -> Dict:
    results = [evaluate_record(r) for r in data[:limit]]
    n = len(results)
    
    # 各字段有效比例
    field_rates = defaultdict(list)
    for r in results:
        for f, v in r['valid_fields'].items():
            field_rates[f].append(v)
    field_rates = {f: sum(vals)/len(vals) for f, vals in field_rates.items()}
    
    # 整体完整性分布
    scores = [r['completeness'] for r in results]
    
    # 等级分布
    def grade(s):
        if s >= 0.9: return 'A (优秀)'
        if s >= 0.7: return 'B (良好)'
        if s >= 0.5: return 'C (一般)'
        return 'D (较差)'
    
    grade_counts = defaultdict(int)
    for s in scores:
        grade_counts[grade(s)] += 1
    
    return {
        'total': n,
        'avg_completeness': sum(scores) / n,
        'min_completeness': min(scores),
        'max_completeness': max(scores),
        'field_completeness': field_rates,
        'grade_distribution': dict(grade_counts),
        'details': results,
    }

# ============================================================
# 5. 打印报告
# ============================================================

def print_report(stats: Dict):
    print("=" * 70)
    print("  招聘信息解析质量评估报告（前30条）")
    print("=" * 70)
    
    print(f"\n📊 评估记录数: {stats['total']}")
    print(f"\n📈 整体完整性得分:")
    print(f"   平均: {stats['avg_completeness']:.3f}")
    print(f"   最高: {stats['max_completeness']:.3f}")
    print(f"   最低: {stats['min_completeness']:.3f}")
    
    print("\n📋 各字段有效比例:")
    for field, rate in sorted(stats['field_completeness'].items(), key=lambda x: -x[1]):
        bar = '█' * int(rate * 50)
        print(f"   {field:12} {rate:5.1%} {bar}")
    
    print("\n📊 评级分布:")
    for g, c in stats['grade_distribution'].items():
        pct = c / stats['total'] * 100
        bar = '█' * int(pct / 2)
        print(f"   {g:12} {c:3}条 ({pct:5.1f}%) {bar}")
    
    print("\n📋 各条记录详情（前10条）:")
    print("   序号  公司        完整性")
    for i, d in enumerate(stats['details'][:10]):
        print(f"   {i+1:2}   {d['company']:10} {d['completeness']:.3f}")
    
    print("\n" + "=" * 70)

# ============================================================
# 6. 导出结果
# ============================================================

def export_json(stats: Dict, out_file: str = 'eval_result.json'):
    with open(out_file, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    print(f"\n✅ 评估结果已导出至 {out_file}")

# ============================================================
# 7. 运行
# ============================================================

if __name__ == '__main__':
    data = load_data('v1结果.json')
    stats = evaluate_all(data, limit=30)
    print_report(stats)
    export_json(stats)