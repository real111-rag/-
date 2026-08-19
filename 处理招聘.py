# -*- coding: utf-8 -*-
"""
招聘数据清洗（增强模糊匹配版 + 完整匹配报告）
输出：1. 筛选后的岗位数据（filtered_jobs_59.xlsx）
     2. 完整匹配报告（matching_report.xlsx）包含59家公司匹配状态
"""

import pandas as pd
import re
import os
import jieba

# ==================== 配置 ====================
CONSTITUENT_FILE = "./930986cons.xls"
JOB_FILE = "./2026年A股企业岗位数据.csv"          # 你的CSV实际文件名
OUTPUT_FILE = "./filtered_jobs_59.xlsx"
REPORT_FILE = "./matching_report.xlsx"

# 备选公司名单
FALLBACK_COMPANIES = [
    "神州信息", "南天信息", "新大陆", "东信和平", "东华软件", "恒宝股份",
    "广电运通", "荣联科技", "博彦科技", "中科金财", "京北方", "楚天龙",
    "同花顺", "东方财富", "银之杰", "新国都", "拓尔思", "银信科技",
    "兆日科技", "润和软件", "长亮科技", "赢时胜", "安硕信息", "飞天诚信",
    "高伟达", "四方精创", "先进数通", "新晨科技", "古鳌科技", "数字认证",
    "科蓝软件", "宇信科技", "拉卡拉", "指南针", "天阳科技", "法本信息",
    "创识科技", "中科江南", "中亦科技", "金证股份", "恒生电子", "信雅达",
    "电科数字", "大智慧", "恒银科技", "翠微股份", "税友股份", "格尔软件",
    "顶点软件", "中科软", "星环科技", "普元信息", "格灵深瞳", "博睿数据",
    "财富趋势", "英方软件", "凌志软件", "新致软件", "艾融软件"
]
# ============================================

# ==================== 读取成分公司 ====================
def load_constituent_list(file_path):
    try:
        df = pd.read_excel(file_path, engine='openpyxl')
        print("✅ 使用 openpyxl 读取成分股成功")
        return extract_companies(df)
    except:
        pass
    try:
        df = pd.read_excel(file_path, engine='xlrd')
        print("✅ 使用 xlrd 读取成分股成功")
        return extract_companies(df)
    except:
        pass
    try:
        df = pd.read_csv(file_path, encoding='utf-8')
        print("✅ 作为 CSV 读取成分股成功")
        return extract_companies(df)
    except:
        pass
    try:
        tables = pd.read_html(file_path)
        if tables:
            df = tables[0]
            print("✅ 作为 HTML 读取成分股成功")
            return extract_companies(df)
    except:
        pass
    print("\n⚠️ 使用备选公司名单（59家）")
    return pd.DataFrame({
        "成份券名称": FALLBACK_COMPANIES,
        "成份券代码": [""] * len(FALLBACK_COMPANIES)
    }), "成份券代码", "成份券名称"

def extract_companies(df):
    name_col = None
    code_col = None
    for col in df.columns:
        if '名称' in str(col) and '英文' not in str(col):
            name_col = col
        if '代码' in str(col):
            code_col = col
    if name_col is None:
        name_col = df.columns[0]
    print(f"📌 成分股名称列: {name_col}")
    return df, code_col, name_col

# ==================== 读取招聘CSV ====================
def load_job_data_csv(file_path):
    encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']
    for enc in encodings:
        try:
            df = pd.read_csv(file_path, encoding=enc)
            print(f"✅ 招聘数据读取成功 (编码: {enc})")
            print(f"   共 {len(df)} 条记录")
            print(f"   列名: {df.columns.tolist()}")
            return df
        except:
            continue
    raise ValueError(f"无法读取文件 {file_path}")

# ==================== 构建关键词映射 ====================
def build_company_keywords(company_names):
    keyword_map = {}
    for name in company_names:
        name = str(name).strip()
        words = list(jieba.cut(name))
        keywords = [w for w in words if len(w) >= 2]
        if name not in keywords:
            keywords.append(name)
        # 去除重复
        keywords = list(set(keywords))
        keyword_map[name] = keywords
    return keyword_map

def is_constituent_fuzzy(company_name, keyword_map):
    if pd.isna(company_name) or not isinstance(company_name, str):
        return False, None
    company_name = company_name.strip()
    for cname, keywords in keyword_map.items():
        for kw in keywords:
            if kw in company_name:
                return True, cname
    return False, None

# ==================== 主程序 ====================
def main():
    # 1. 读取成分公司
    companies, code_col, name_col = load_constituent_list(CONSTITUENT_FILE)
    company_names = companies[name_col].dropna().astype(str).tolist()
    print(f"成分公司数量: {len(company_names)}")
    
    # 2. 构建关键词映射
    keyword_map = build_company_keywords(company_names)
    
    # 3. 读取招聘数据
    try:
        df_jobs = load_job_data_csv(JOB_FILE)
    except FileNotFoundError:
        print(f"\n❌ 找不到文件: {JOB_FILE}")
        print("请修改 JOB_FILE 为你的CSV实际文件名")
        return
    
    # 4. 找到公司列
    job_company_col = None
    for col in df_jobs.columns:
        if '企业' in str(col) or '公司' in str(col) or '名称' in str(col):
            job_company_col = col
            break
    if job_company_col is None:
        job_company_col = df_jobs.columns[0]
    print(f"📌 招聘数据公司列: {job_company_col}")
    
    # 5. 为每条招聘记录标注匹配到的成分公司
    matched_company_list = []
    for name in df_jobs[job_company_col]:
        is_match, matched_cname = is_constituent_fuzzy(name, keyword_map)
        matched_company_list.append(matched_cname if is_match else None)
    
    df_jobs['匹配成分公司'] = matched_company_list
    df_jobs['是否匹配'] = df_jobs['匹配成分公司'].notna()
    
    # 6. 筛选匹配的记录
    df_filtered = df_jobs[df_jobs['是否匹配']].copy()
    print(f"\n✅ 筛选出匹配记录: {len(df_filtered)} 条")
    
    # 7. 生成完整匹配报告（59家公司）
    report_data = []
    for cname in company_names:
        # 统计该成分公司匹配到的记录数
        count = len(df_filtered[df_filtered['匹配成分公司'] == cname])
        # 获取匹配到的招聘公司名示例（去重，最多取3个）
        matched_actual_names = df_filtered[df_filtered['匹配成分公司'] == cname][job_company_col].unique()
        matched_actual_names = [x for x in matched_actual_names if pd.notna(x)][:3]
        report_data.append({
            '成分公司名称': cname,
            '匹配状态': '匹配' if count > 0 else '未匹配',
            '匹配岗位数': count,
            '匹配到的招聘公司名示例': '；'.join(matched_actual_names) if matched_actual_names else ''
        })
    
    df_report = pd.DataFrame(report_data)
    
    # 8. 打印完整报告（59家全部输出）
    print("\n" + "="*80)
    print("【完整匹配报告】（共59家成分公司）")
    print("="*80)
    print(df_report.to_string(index=False))
    
    # 9. 保存报告
    df_report.to_excel(REPORT_FILE, index=False)
    print(f"\n✅ 完整匹配报告已保存至: {REPORT_FILE}")
    
    # 10. 保存筛选后的岗位数据
    df_filtered.to_excel(OUTPUT_FILE, index=False)
    print(f"✅ 筛选后的岗位数据已保存至: {OUTPUT_FILE}")
    
    # 11. 统计摘要
    matched_count = (df_report['匹配状态'] == '匹配').sum()
    unmatched_count = 59 - matched_count
    print("\n" + "="*50)
    print("【匹配统计摘要】")
    print(f"  总成分公司数: 59")
    print(f"  匹配到招聘数据的公司: {matched_count} 家")
    print(f"  未匹配到招聘数据的公司: {unmatched_count} 家")
    print(f"  匹配到的总岗位数: {len(df_filtered)} 条")

if __name__ == "__main__":
    main()