import pandas as pd
import re

# ====================== 1. 读取文件 ======================
# 原始数据（清洗后的Excel）
original_df = pd.read_excel("岗位数据新版2024-2026_cleaned.xlsx")
# 提取结果（v2.csv）
extracted_df = pd.read_csv("v2.csv", encoding='utf-8-sig')

# ====================== 2. 预处理原始数据 ======================
# 为原始数据生成组合键：职位名称 + 薪资范围（最低-最高） + 工作城市
# 注意：原始数据中最低月薪、最高月薪可能有空值，需处理
original_df['薪资范围_原始'] = original_df['最低月薪'].astype(str) + '-' + original_df['最高月薪'].astype(str)
original_df['薪资范围_原始'] = original_df['薪资范围_原始'].replace('nan-nan', '面议').replace('nan-', '面议').replace('-nan', '面议')

# 处理工作城市为空的情况，若工作城市为空，则尝试用工作区域填充
original_df['工作地点_原始'] = original_df['工作城市'].fillna(original_df['工作区域']).fillna('未知')

# 处理学历、经验缺失
original_df['学历要求_原始'] = original_df['学历要求'].fillna('学历不限')
original_df['经验要求_原始'] = original_df['要求经验'].fillna('经验不限')

# 生成匹配键
original_df['match_key'] = (
    original_df['招聘岗位'].str.strip() + '|' +
    original_df['薪资范围_原始'].str.strip() + '|' +
    original_df['工作地点_原始'].str.strip()
)

# ====================== 3. 预处理提取结果 ======================
extracted_df['match_key'] = (
    extracted_df['职位名称'].str.strip() + '|' +
    extracted_df['薪资范围'].str.strip() + '|' +
    extracted_df['工作地点'].str.strip()
)

# ====================== 4. 匹配记录 ======================
# 仅保留能匹配上的记录（提取结果应都来自原始数据，理论上全部匹配）
merged = pd.merge(
    extracted_df,
    original_df[['match_key', '招聘岗位', '薪资范围_原始', '工作地点_原始', '学历要求_原始', '经验要求_原始']],
    on='match_key',
    how='inner'
)

print(f"成功匹配的记录数：{len(merged)} / {len(extracted_df)}")
if len(merged) == 0:
    print("没有匹配到任何记录，请检查组合键是否一致（如薪资格式、地点字段等）")
    exit()

# ====================== 5. 评估基础字段准确性 ======================
# 定义需要比较的字段对（提取列名 -> 原始列名）
field_pairs = [
    ('职位名称', '招聘岗位'),
    ('薪资范围', '薪资范围_原始'),
    ('工作地点', '工作地点_原始'),
    ('学历要求', '学历要求_原始'),
    ('经验要求', '经验要求_原始')
]

accuracies = {}
for ext_col, orig_col in field_pairs:
    # 去除首尾空格后比较
    matches = (merged[ext_col].str.strip() == merged[orig_col].str.strip())
    acc = matches.mean()
    accuracies[ext_col] = acc
    print(f"字段 '{ext_col}' 准确率: {acc:.2%}")

avg_basic_acc = sum(accuracies.values()) / len(accuracies)
print(f"\n基础字段平均准确率: {avg_basic_acc:.2%}")

# ====================== 6. 评估技能字段完整性 ======================
# 定义技能字段列表
skill_fields = ['硬技能', '软技能', 'AI相关技术栈要求']
completeness = {}
for field in skill_fields:
    # 非空且不等于"无"视为有效
    valid = (merged[field].notna()) & (merged[field] != '无') & (merged[field].str.strip() != '')
    comp = valid.mean()
    completeness[field] = comp
    print(f"字段 '{field}' 完整率: {comp:.2%}")

avg_skill_comp = sum(completeness.values()) / len(completeness)
print(f"\n技能字段平均完整率: {avg_skill_comp:.2%}")

# ====================== 7. 综合评分 ======================
# 可根据需求调整权重
weight_basic = 0.6   # 基础字段权重
weight_skill = 0.4   # 技能字段权重
overall_score = weight_basic * avg_basic_acc + weight_skill * avg_skill_comp
print(f"\n综合评分 (基础准确率{weight_basic:.0%} + 技能完整率{weight_skill:.0%}): {overall_score:.2%}")

# ====================== 8. 输出详细对比表（便于人工核查） ======================
# 可选择保存为CSV，包含每个字段的原始值和提取值
contrast_cols = ['match_key'] + [col for pair in field_pairs for col in pair] + skill_fields
contrast_df = merged[contrast_cols].copy()
contrast_df.to_csv('evaluation_contrast.csv', index=False, encoding='utf-8-sig')
print("\n已生成详细对比表 evaluation_contrast.csv，可人工核查差异。")