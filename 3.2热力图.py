# -*- coding: utf-8 -*-
"""
TF-IDF 加权热力图生成（HTML版）
输入：热力图语义归并.xlsx
输出：tech_heatmap_tfidf.html
"""

import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

EXCEL_FILE = "./热力图语义归并.xlsx"

def load_and_prepare_data(file_path):
    df = pd.read_excel(file_path, sheet_name=0, engine='openpyxl')
    print("📋 检测到的列名：", df.columns.tolist())
    
    # 识别公司列
    company_col = None
    for col in df.columns:
        if '公司' in str(col) or '企业' in str(col) or '名称' in str(col):
            company_col = col
            break
    if company_col is None:
        company_col = df.columns[0]
    
    tech_cols = [col for col in df.columns if col != company_col]
    df.set_index(company_col, inplace=True)
    df[tech_cols] = df[tech_cols].apply(pd.to_numeric, errors='coerce').fillna(0)
    
    return df, tech_cols

def compute_tfidf_matrix(df, tech_cols):
    """
    对每家公司×技术方向的计数矩阵，计算 TF-IDF 加权值
    原理：将每家公司视为一个“文档”，每个技术方向视为一个“词”
    输出：加权后的矩阵（行列不变）
    """
    # 将计数矩阵转为“文档-词频”格式（每行是一家公司，每个词是一个技术方向）
    # TF-IDF 要求输入是“文档 → 词列表”，但我们直接传入计数矩阵
    # 用 TfidfVectorizer 的 fit_transform 处理
    # 但更简单的方法是手动计算 TF-IDF
    
    # 获取计数矩阵
    X = df[tech_cols].values
    n_docs, n_terms = X.shape
    
    # 计算词频（TF）：每行除以行和（即该公司总命中数）
    row_sums = X.sum(axis=1, keepdims=True)
    # 避免除以0
    row_sums[row_sums == 0] = 1
    tf = X / row_sums
    
    # 计算逆文档频率（IDF）：log(文档总数 / 包含该词的文档数)
    doc_freq = (X > 0).sum(axis=0)
    idf = np.log((n_docs + 1) / (doc_freq + 1)) + 1  # 平滑处理
    
    # TF-IDF = TF * IDF
    tfidf = tf * idf
    
    # 转换为 DataFrame
    tfidf_df = pd.DataFrame(tfidf, index=df.index, columns=tech_cols)
    return tfidf_df

def generate_html(df, tech_cols, output_file="tech_heatmap_tfidf.html"):
    """生成热力图HTML"""
    
    companies = df.index.tolist()
    
    # 按总TF-IDF得分排序
    df['_total'] = df[tech_cols].sum(axis=1)
    df_sorted = df.sort_values('_total', ascending=False)
    companies_sorted = df_sorted.index.tolist()
    
    # 行内归一化（用于颜色显示）
    row_max = df_sorted[tech_cols].max(axis=1)
    df_norm = df_sorted[tech_cols].div(row_max, axis=0).fillna(0)
    
    # 统计输出
    total_signals = (df_sorted[tech_cols] > 0.01).sum(axis=1)
    print("\n" + "="*50)
    print("【TF-IDF加权后布局统计】")
    print(f"  平均每公司加权方向数: {total_signals.mean():.2f} 个")
    print(f"  多赛道（≥3个方向）: {(total_signals >= 3).sum()} 家")
    print(f"  双赛道（2个方向）: {(total_signals == 2).sum()} 家")
    print(f"  单赛道（1个方向）: {(total_signals == 1).sum()} 家")
    print(f"  无方向: {(total_signals == 0).sum()} 家")
    
    # 生成HTML
    html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>AI金融科技公司技术布局热力图（TF-IDF加权）</title>
<style>
    body {{ font-family: "Microsoft YaHei", sans-serif; margin: 30px; background: #f0f2f5; }}
    .container {{ max-width: 1300px; margin: 0 auto; background: white; padding: 30px; box-shadow: 0 2px 12px rgba(0,0,0,0.12); border-radius: 8px; }}
    h1 {{ text-align: center; color: #1a1a2e; font-size: 22px; margin-bottom: 4px; }}
    .subtitle {{ text-align: center; color: #666; font-size: 13px; margin-bottom: 15px; }}
    .note-top {{ text-align: center; font-size: 12px; color: #2d6a4f; background: #e8f5e9; padding: 6px 12px; border-radius: 6px; display: inline-block; margin: 0 auto 15px; }}
    table {{ border-collapse: collapse; width: 100%; font-size: 11px; }}
    th, td {{ border: 1px solid #ddd; padding: 3px 5px; text-align: center; min-width: 48px; }}
    th {{ background-color: #1a1a2e; color: white; font-weight: bold; position: sticky; top: 0; z-index: 10; font-size: 9px; }}
    .row-header {{ background-color: #2d3436; color: white; text-align: left; padding-left: 10px; font-weight: bold; position: sticky; left: 0; z-index: 5; min-width: 100px; font-size: 10px; }}
    .legend {{ margin-top: 18px; display: flex; align-items: center; justify-content: center; gap: 10px; font-size: 12px; }}
    .legend-bar {{ width: 200px; height: 16px; background: linear-gradient(to right, #f5f5f5, #fed976, #feb24c, #fd8d3c, #e31a1c); border-radius: 4px; border: 1px solid #ddd; }}
    .footer {{ margin-top: 18px; text-align: center; font-size: 12px; color: #999; border-top: 1px solid #eee; padding-top: 14px; }}
    .note {{ margin-top: 12px; font-size: 12px; color: #444; background: #fafafa; padding: 10px 16px; border-left: 4px solid #e31a1c; border-radius: 4px; }}
    .badge {{ background: #e31a1c; color: white; border-radius: 12px; padding: 1px 8px; font-size: 10px; }}
</style>
</head>
<body>
<div class="container">
    <h1>AI金融科技公司 × 技术方向 布局热力图</h1>
    <p class="subtitle">TF-IDF加权 | 颜色越深表示该公司在该方向上的相对布局强度越高</p>
    <div style="text-align:center;">
        <span class="note-top">📊 共 {len(companies_sorted)} 家公司 · {len(tech_cols)} 个技术方向</span>
    </div>
    <table>
        <thead>
            <tr>
                <th style="min-width:110px; position:sticky; left:0; z-index:20; background:#1a1a2e;">公司</th>
    """
    
    for tech in tech_cols:
        html += f'                <th style="font-size:9px;">{tech}</th>\n'
    
    html += """            </tr>
        </thead>
        <tbody>
    """
    
    def get_color(val):
        if val == 0:
            return "#f5f5f5"
        elif val <= 0.15:
            return "#ffffd4"
        elif val <= 0.35:
            return "#fed976"
        elif val <= 0.55:
            return "#feb24c"
        elif val <= 0.75:
            return "#fd8d3c"
        else:
            return "#e31a1c"
    
    for company in companies_sorted:
        html += '                <tr>\n'
        html += f'                    <td class="row-header">{company}</td>\n'
        
        for tech in tech_cols:
            raw = df_sorted.loc[company, tech]
            norm = df_norm.loc[company, tech]
            color = get_color(norm)
            text_color = "white" if norm > 0.55 else "black"
            # 显示原始TF-IDF值（保留两位小数）
            display_val = f"{raw:.3f}" if raw > 0.001 else "0"
            html += f'                    <td style="background-color:{color}; color:{text_color}; font-weight:{"bold" if raw > 0.01 else "normal"};">{display_val}</td>\n'
        
        html += '                </tr>\n'
    
    html += f"""
        </tbody>
    </table>
    <div class="legend">
        <span>低 / 无</span>
        <div class="legend-bar"></div>
        <span>高</span>
        <span style="margin-left:20px; color:#888; font-size:11px;">TF-IDF加权强度（行内归一化）</span>
    </div>
    <div class="note">
        <b>🔍 解读指南：</b> TF-IDF加权后，<b>深红色</b>代表该公司在该方向上具有行业辨识度的布局（高词频×高独特性）；
        <b>浅黄色</b>代表参与但非核心定位；<b>灰色</b>表示无布局。
        行方向：从上到下按总强度降序排列；列方向：颜色集中度反映该方向在行业中的热度分布。
    </div>
    <div class="footer">
        数据来源：中证金融科技指数（930986）59家成分公司官网产品介绍页面 | 方法：TF-IDF加权 | 2026年8月
    </div>
</div>
</body>
</html>
    """
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"\n✅ 热力图已生成: {output_file}")

def main():
    df, tech_cols = load_and_prepare_data(EXCEL_FILE)
    if df.empty or len(tech_cols) == 0:
        print("❌ 数据为空")
        return
    
    # 计算 TF-IDF 加权矩阵
    tfidf_df = compute_tfidf_matrix(df, tech_cols)
    generate_html(tfidf_df, tech_cols)

if __name__ == "__main__":
    main()