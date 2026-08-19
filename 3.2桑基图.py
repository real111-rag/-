import pandas as pd
import plotly.graph_objects as go
from collections import defaultdict

# ============================================================
# 1. 读取 Excel 数据
# ============================================================
df = pd.read_excel('产品.xlsx', sheet_name='Sheet1')

# ============================================================
# 2. 技术关键词映射
# ============================================================
tech_map = {
    '大模型': ['大模型', 'LLM', 'GPT', '基座', '生成式', '通用大模型', '垂直大模型', '金融大模型'],
    '智能风控': ['风控', '信贷', '反欺诈', '合规', '预警', '贷后'],
    '智能投研': ['投研', '投顾', '量化', '选股', '策略', '研报'],
    '视觉识别': ['视觉', 'OCR', '人脸', '图像', '字符识别', '防伪', '鉴伪'],
    '边缘计算': ['边缘', '终端', '端侧', '边缘端', '边缘AI', '物联网', 'IoT'],
    '数字人与智能交互': ['数字人', '虚拟人', '虚拟数字', '交互', '语音', '对话', '客服'],
    '身份认证与网络安全': ['身份', '认证', '安全', '密码', '零信任', '鉴证', '加密'],
    '智能支付与商户服务': ['支付', '收单', '商户', '收银', '刷脸支付'],
    'AI运维与系统保障': ['运维', 'AIOps', '可观测', '故障', '自愈', '巡检', '诊断'],
    '数据智能与数据治理': ['数据治理', '数据中台', '湖仓', '数据资产', '数据底座', '数据平台'],
    '内容生成与多模态创作': ['AIGC', '生成', '多模态', '创作', '生成式', '视频生成'],
    '软件研发智能化': ['开发', '代码', '测试', '自动化测试', '研发', 'Copilot', '代码生成']
}

keyword_to_tech = {}
for tech, keywords in tech_map.items():
    for kw in keywords:
        keyword_to_tech[kw.lower()] = tech

def extract_tech(text):
    if pd.isna(text) or text == '':
        return '其他'
    text_lower = text.lower()
    for kw in sorted(keyword_to_tech.keys(), key=len, reverse=True):
        if kw in text_lower:
            return keyword_to_tech[kw]
    return '其他'

# ============================================================
# 3. 提取每家公司每年的技术类别
# ============================================================
year_cols = ['2023年AI主流产品及应用', '2024年AI主流产品及应用', '2025年AI主流产品及应用']
years = ['2023', '2024', '2025']
company_years = {}
for idx, row in df.iterrows():
    company = row['公司名称']
    company_years[company] = {}
    for col, year in zip(year_cols, years):
        tech = extract_tech(row[col])
        company_years[company][year] = tech

# ============================================================
# 4. 统计转移关系（仅 2023->2024 和 2024->2025）
# ============================================================
transitions = defaultdict(int)  # {(source_year, source_tech, target_year, target_tech): count}
for company, yt in company_years.items():
    if '2023' in yt and '2024' in yt:
        transitions[('2023', yt['2023'], '2024', yt['2024'])] += 1
    if '2024' in yt and '2025' in yt:
        transitions[('2024', yt['2024'], '2025', yt['2025'])] += 1

# ============================================================
# 5. 构建节点列表（带年份后缀），按“技术名+年份”排序
# ============================================================
nodes_set = set()
for (sy, st, ty, tt) in transitions.keys():
    nodes_set.add(f"{st}_{sy}")
    nodes_set.add(f"{tt}_{ty}")

year_order = {'2023': 0, '2024': 1, '2025': 2}
def node_sort_key(node):
    tech, year = node.rsplit('_', 1)
    return (tech, year_order[year])

nodes = sorted(nodes_set, key=node_sort_key)
node_index = {node: i for i, node in enumerate(nodes)}

# ============================================================
# 6. 构建链接数据（Source, Target, Value），同时记录源和目标技术名
# ============================================================
links_source = []
links_target = []
links_value = []
source_techs = []   # 记录每条链接的源技术
target_techs = []   # 记录每条链接的目标技术

for (sy, st, ty, tt), val in transitions.items():
    src_node = f"{st}_{sy}"
    tgt_node = f"{tt}_{ty}"
    links_source.append(node_index[src_node])
    links_target.append(node_index[tgt_node])
    links_value.append(val)
    source_techs.append(st)
    target_techs.append(tt)

# ============================================================
# 7. 定义技术配色
# ============================================================
tech_palette = {
    '大模型': '#1f77b4',
    '智能风控': '#ff7f0e',
    '智能投研': '#2ca02c',
    '视觉识别': '#d62728',
    '边缘计算': '#9467bd',
    '数字人与智能交互': '#8c564b',
    '身份认证与网络安全': '#e377c2',
    '智能支付与商户服务': '#7f7f7f',
    'AI运维与系统保障': '#bcbd22',
    '数据智能与数据治理': '#17becf',
    '内容生成与多模态创作': '#ff9896',
    '软件研发智能化': '#c5b0d5',
    '其他': '#cccccc'
}

# 为节点分配颜色
node_colors = []
for node in nodes:
    tech = node.rsplit('_', 1)[0]
    node_colors.append(tech_palette.get(tech, '#cccccc'))

# ============================================================
# 8. 为每条链接分配颜色（核心修改：保持不变的着色，变化的保持灰色）
# ============================================================
link_colors = []
for src_tech, tgt_tech in zip(source_techs, target_techs):
    if src_tech == tgt_tech:
        # 技术未改变，赋予源节点颜色（半透明）
        base_color = tech_palette.get(src_tech, '#cccccc')
        hex_color = base_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        link_colors.append(f'rgba({r},{g},{b},0.4)')
    else:
        # 技术发生改变，使用统一灰色（半透明）
        link_colors.append('rgba(128, 128, 128, 0.25)')

# ============================================================
# 9. 绘制桑基图
# ============================================================
fig = go.Figure(data=[go.Sankey(
    node=dict(
        pad=15,
        thickness=20,
        line=dict(color="black", width=0.5),
        label=nodes,
        color=node_colors
    ),
    link=dict(
        source=links_source,
        target=links_target,
        value=links_value,
        color=link_colors   # 每条链接单独颜色
    )
)])

fig.update_layout(
    title_text="技术演化桑基图（2023→2024→2025）<br>彩色线条表示技术延续，灰色线条表示技术迁移",
    font_size=12,
    height=700,
    width=1000
)

fig.write_html("tech_evolution_sankey_highlight_unchanged.html")
fig.show()

print("✅ 已生成：彩色表示延续，灰色表示迁移的桑基图")