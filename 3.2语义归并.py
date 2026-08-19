# -*- coding: utf-8 -*-
"""
自动归并：为每家公司提取 Top N 技术方向
输出：1. 归并后的CSV（用于论文） 2. 待人工审核的表格
"""

import pandas as pd
import re

# ==================== 配置 ====================
EXCEL_FILE = "./产品.xlsx"
TOP_N = 3  # 每家公司保留前N个技术方向

TECH_DIRECTIONS = {
    "行业大模型": ["大语言模型", "LLM", "AGI", "生成式AI", "多模态", "AIGC", "预训练", "微调"],
    "智能风控与信贷": ["智能风控", "智能反欺诈", "合规审查", "自动化审批", "智能催收", "风险预警"],
    "智能投研与投顾": ["智能投顾", "AI投研", "量化交易", "自动化交易", "智能投研"],
    "视觉识别与图像分析": ["计算机视觉", "CV", "图像生成", "视觉识别", "OCR", "人脸识别"],
    "边缘计算与智能终端": ["边缘计算", "智能机具", "智能物联", "AIoT", "边缘推理", "智能终端"],
    "数字人与智能交互": ["虚拟数字人", "3D数字人", "数字员工", "语音机器人", "多模态交互", "智能客服"],
    "身份认证与网络安全": ["身份认证", "零信任", "数据安全", "密码学", "生物识别", "深度伪造检测", "Deepfake"],
    "智能支付与商户服务": ["智能支付", "刷脸支付", "无感支付", "数字人民币", "智能营销", "精准营销"],
    "AI运维与系统保障": ["智能运维", "AIOps", "自动化测试", "智能巡检", "故障自愈", "根因分析"],
    "数据智能与数据治理": ["数据治理", "数据湖", "数据要素", "知识图谱", "联邦学习", "隐私计算"],
    "内容生成与多模态创作": ["文本生成", "图像生成", "AIGC", "多模态"],
    "软件研发智能化": ["AI代码助手", "Copilot", "研发效能", "自动化测试", "智能测试"]
}

# =============================================

def load_product_data(excel_path):
    df = pd.read_excel(excel_path, engine='openpyxl')
    return df

def extract_text_for_company(row):
    texts = []
    for col in row.index:
        if "AI主流产品" in col or "应用" in col:
            if pd.notna(row[col]):
                texts.append(str(row[col]))
    return " ".join(texts)

def compute_tech_scores(text, tech_directions):
    scores = {}
    for tech, keywords in tech_directions.items():
        count = 0
        for kw in keywords:
            count += len(re.findall(kw, text, re.IGNORECASE))
        scores[tech] = count
    return scores

def main():
    # 1. 读取数据
    df = load_product_data(EXCEL_FILE)
    print(f"读取到 {len(df)} 家公司")
    
    # 2. 提取每家公司三年的文本
    company_texts = {}
    for idx, row in df.iterrows():
        company = row.iloc[1]
        if pd.isna(company):
            company = f"公司{idx+1}"
        text = extract_text_for_company(row)
        company_texts[company] = text
    
    # 3. 计算所有得分
    all_scores = []
    for company, text in company_texts.items():
        scores = compute_tech_scores(text, TECH_DIRECTIONS)
        scores["公司"] = company
        all_scores.append(scores)
    
    df_scores = pd.DataFrame(all_scores).set_index("公司")
    
    # 4. 归并：只保留每家公司 Top N 方向，其余归零
    df_merged = df_scores.copy()
    
    for company in df_merged.index:
        row = df_merged.loc[company]
        # 按得分降序排序，取前N个
        sorted_directions = row.sort_values(ascending=False)
        top_dirs = sorted_directions.head(TOP_N).index.tolist()
        # 未进入TopN的方向置零
        for tech in df_merged.columns:
            if tech not in top_dirs:
                df_merged.loc[company, tech] = 0
    
    # 5. 统计归并后的布局广度
    total_signals = (df_merged > 0).sum(axis=1)
    
    # 6. 输出归并后热力图数据（用于论文）
    df_merged.to_csv("merged_tech_matrix.csv", encoding='utf-8-sig')
    print("\n✅ 归并后的技术矩阵已保存: merged_tech_matrix.csv")
    
    # 7. 输出待人工审核的归并理由表
    review_data = []
    for company in df_scores.index:
        original_row = df_scores.loc[company]
        merged_row = df_merged.loc[company]
        
        # 原始Top3（显示得分）
        top3_original = original_row.sort_values(ascending=False).head(3)
        
        review_data.append({
            "公司": company,
            "原始Top1（得分）": f"{top3_original.index[0]}({int(top3_original.iloc[0])})" if len(top3_original) > 0 else "",
            "原始Top2（得分）": f"{top3_original.index[1]}({int(top3_original.iloc[1])})" if len(top3_original) > 1 else "",
            "原始Top3（得分）": f"{top3_original.index[2]}({int(top3_original.iloc[2])})" if len(top3_original) > 2 else "",
            "归并后保留方向数": int((merged_row > 0).sum()),
            "归并后总得分": int(merged_row.sum())
        })
    
    df_review = pd.DataFrame(review_data)
    df_review.to_csv("review_top3_directions.csv", encoding='utf-8-sig', index=False)
    print("✅ 待审核表格已保存: review_top3_directions.csv")
    
    # 8. 打印汇总统计
    print("\n" + "="*50)
    print("【归并后各技术方向布局公司数】")
    for tech in TECH_DIRECTIONS.keys():
        count = (df_merged[tech] > 0).sum()
        print(f"  {tech}: {count} 家")
    
    print(f"\n【归并后平均每家公司布局方向数】: {(df_merged > 0).sum(axis=1).mean():.2f} 个")
    
    # 9. 按布局广度分类
    broad = total_signals[total_signals >= 3].count()
    medium = total_signals[total_signals == 2].count()
    narrow = total_signals[total_signals == 1].count()
    zero = total_signals[total_signals == 0].count()
    
    print(f"\n【公司布局广度分布】")
    print(f"  多赛道布局（≥3个方向）: {broad} 家")
    print(f"  双赛道布局（2个方向）: {medium} 家")
    print(f"  单赛道布局（1个方向）: {narrow} 家")
    print(f"  无明确AI布局（0个方向）: {zero} 家")

if __name__ == "__main__":
    main()