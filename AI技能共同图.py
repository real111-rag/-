import pandas as pd
import numpy as np
import re
import plotly.graph_objects as go
from collections import Counter, defaultdict
from itertools import combinations
import networkx as nx

# ------------------------------
# 1. 加载数据
# ------------------------------
job_df = pd.read_excel('岗位数据新版2024-2026_cleaned.xlsx', sheet_name='Sheet1')

# 只保留 AI 相关公司（根据产品表中的公司名称）
product_df = pd.read_excel('产品.xlsx', sheet_name='Sheet1')
product_companies = product_df['公司名称'].unique()
job_df = job_df[job_df['股票简称'].isin(product_companies)].copy()

# 清理职位描述缺失
job_df = job_df.dropna(subset=['职位描述'])
print(f"有效岗位数：{len(job_df)}")

# ------------------------------
# 2. 技能关键词定义（沿用之前的分类，这里只使用技能名称，不区分大类）
# ------------------------------
# 为了共现网络，我们把所有技能关键词合并为一个列表（小写）
skill_keywords = {
    'Java': ['java', 'j2ee', 'spring', 'mybatis', 'hibernate', 'maven', 'gradle'],
    'Python': ['python', 'pandas', 'numpy', 'django', 'flask', 'tornado'],
    'C++': ['c++', 'cpp', 'gcc', 'gdb'],
    '前端': ['html', 'css', 'javascript', 'vue', 'react', 'angular', 'jquery', 'webpack'],
    '数据库': ['sql', 'mysql', 'oracle', 'db2', 'postgresql', 'redis', 'mongodb', 'hive'],
    'Linux': ['linux', 'unix', 'shell', 'bash', '脚本'],
    '云/容器': ['docker', 'kubernetes', 'k8s', 'openshift', 'cloud', 'aws', 'azure'],
    'AI/ML': ['ai', '人工智能', '机器学习', '深度学习', 'nlp', '自然语言', 'tensorflow', 'pytorch', 'caffe', '大模型', 'llm'],
    '大数据': ['hadoop', 'spark', 'flink', 'kafka', 'storm', 'hbase', 'hdfs', '数据仓库', 'etl'],
    '测试': ['测试', 'test', 'qa', '自动化测试', '性能测试', 'jmeter', 'selenium'],
    '运维': ['运维', 'devops', '监控', 'zabbix', 'prometheus', 'ansible', 'puppet'],
    '网络': ['网络', 'tcp/ip', '路由', '交换', '防火墙', 'ccnp', 'ccie'],
    '安全': ['安全', '渗透', '漏洞', '加密', '密码学', '身份认证', '零信任'],
    '嵌入式': ['嵌入式', 'arm', 'mcu', 'rtos', 'linux驱动', '硬件'],
    '项目管理': ['项目管理', 'pmp', '敏捷', 'scrum', '需求分析', '产品经理'],
    '金融业务': ['金融', '银行', '信贷', '风控', '保险', '证券', '理财', '支付', '清算'],
    '销售/市场': ['销售', '市场', '商务', '客户经理', 'bd', '渠道'],
}

# 建立 技能名称 -> 关键词列表 的映射，用于检测
skill_to_words = {skill: words for skill, words in skill_keywords.items()}
all_skill_names = list(skill_keywords.keys())

# ------------------------------
# 3. 提取每个岗位包含的技能
# ------------------------------
def extract_skills(text):
    text = str(text).lower()
    present = []
    for skill, words in skill_to_words.items():
        if any(w in text for w in words):
            present.append(skill)
    return present

job_df['skills'] = job_df['职位描述'].apply(extract_skills)

# 过滤掉没有技能的岗位
job_df = job_df[job_df['skills'].apply(len) > 0]

# ------------------------------
# 4. 构建共现矩阵
# ------------------------------
co_occur = defaultdict(Counter)
for skills in job_df['skills']:
    if len(skills) < 2:
        continue
    # 对所有技能对进行共现计数
    for (a, b) in combinations(sorted(skills), 2):
        co_occur[a][b] += 1

# 转换为边列表（只保留权重 >= 2 的边，过滤噪声）
edges = []
nodes_set = set()
for a, counter in co_occur.items():
    for b, weight in counter.items():
        if weight >= 2:
            edges.append((a, b, weight))
            nodes_set.add(a)
            nodes_set.add(b)

# 节点列表
nodes = list(nodes_set)
print(f"节点数：{len(nodes)}，边数：{len(edges)}")

# ------------------------------
# 5. 构建 NetworkX 图并计算布局
# ------------------------------
G = nx.Graph()
G.add_nodes_from(nodes)
for a, b, w in edges:
    G.add_edge(a, b, weight=w)

# 计算度中心性
degree_dict = dict(G.degree())
# 将度中心性归一化到 [0.5, 2] 作为节点大小
min_deg = min(degree_dict.values()) if degree_dict else 1
max_deg = max(degree_dict.values()) if degree_dict else 1
if max_deg > min_deg:
    node_sizes = [0.5 + 1.5 * (degree_dict[n] - min_deg) / (max_deg - min_deg) for n in nodes]
else:
    node_sizes = [1.0] * len(nodes)

# 计算布局（Spring layout）
pos = nx.spring_layout(G, seed=42, k=0.5)

# 提取节点坐标
node_x = [pos[n][0] for n in nodes]
node_y = [pos[n][1] for n in nodes]

# ------------------------------
# 6. 使用 Plotly 绘制交互式网络图
# ------------------------------
# 边 trace
edge_x = []
edge_y = []
edge_weights = []
for a, b, w in edges:
    x0, y0 = pos[a]
    x1, y1 = pos[b]
    edge_x.extend([x0, x1, None])
    edge_y.extend([y0, y1, None])
    edge_weights.append(w)

# 节点颜色：根据技能大类分类（取技能名称的第一个词，简化）
skill_categories = [s.split('/')[0] if '/' in s else s for s in skill_keywords.keys()]
cat_map = {s: skill_categories[i] for i, s in enumerate(all_skill_names)}
node_colors = [cat_map.get(n, '其他') for n in nodes]
unique_cats = list(set(node_colors))
color_palette = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']
cat_color_map = {cat: color_palette[i % len(color_palette)] for i, cat in enumerate(unique_cats)}
node_color_values = [cat_color_map[cat] for cat in node_colors]

# 创建 figure
fig = go.Figure()

# 添加边
fig.add_trace(go.Scatter(
    x=edge_x, y=edge_y,
    mode='lines',
    line=dict(width=0.5, color='lightgray'),
    hoverinfo='none',
    showlegend=False
))

# 添加节点
fig.add_trace(go.Scatter(
    x=node_x, y=node_y,
    mode='markers+text',
    text=[n for n in nodes],
    textposition="top center",
    hovertext=[f"技能: {n}<br>度中心性: {degree_dict[n]}" for n in nodes],
    hoverinfo='text',
    marker=dict(
        size=node_sizes,
        color=node_color_values,
        line=dict(width=1, color='darkgray')
    ),
    showlegend=False
))

# 布局
fig.update_layout(
    title='AI岗位技能共现网络图（节点大小=度中心性，颜色=技能类别）',
    showlegend=False,
    hovermode='closest',
    xaxis=dict(showgrid=False, zeroline=False, visible=False),
    yaxis=dict(showgrid=False, zeroline=False, visible=False),
    height=700,
    width=1000
)

# 保存为 HTML
fig.write_html('技能共现网络.html')
print("网络图已保存为 技能共现网络.html")

# ------------------------------
# 7. 输出核心技能分析
# ------------------------------
print("\n===== 核心技能（按度中心性排序）=====")
sorted_deg = sorted(degree_dict.items(), key=lambda x: x[1], reverse=True)
for skill, deg in sorted_deg[:10]:
    print(f"{skill}: {deg}")

# 输出共现最强的技能对
print("\n===== 最强共现技能对（Top 10）=====")
sorted_edges = sorted(edges, key=lambda x: x[2], reverse=True)
for a, b, w in sorted_edges[:10]:
    print(f"{a} <-> {b}: {w} 次")