import pandas as pd
import random
import re

# ==================== 配置区域 ====================
# 请将下面的路径修改为你本地的Excel文件路径
FILE_PATH = "岗位数据新版2024-2026_cleaned.xlsx"
# ================================================

# ---------- 硬技能关键词（来自原文常见技术术语） ----------
HARD_SKILLS = [
    'Java', 'Python', 'C++', 'C', 'C#', 'JavaScript', 'TypeScript', 'Go', 'Rust',
    'Spring', 'Spring Boot', 'Spring Cloud', 'MyBatis', 'Hibernate', 'Struts',
    'Vue', 'React', 'Angular', 'jQuery', 'Bootstrap',
    'Linux', 'Unix', 'Windows',
    'MySQL', 'Oracle', 'PostgreSQL', 'MongoDB', 'Redis', 'Memcached',
    'Hadoop', 'Spark', 'Hive', 'Kafka', 'Flink', 'Zookeeper',
    'Docker', 'Kubernetes', 'Jenkins', 'Git', 'Maven', 'Gradle',
    'Nginx', 'Tomcat', 'Weblogic', 'Websphere',
    'AWS', 'Azure', 'GCP',
    'CISSP', 'CISP', 'OCP', 'CCNP', 'CCIE', 'PMP',
    'UML', 'Agile', 'Scrum',
    'Android', 'iOS', 'Flutter', 'React Native',
    'Tableau', 'Power BI', 'Excel', 'Visio', 'Axure',
    'CAD', 'SolidWorks', 'AutoCAD', 'Pro/E',
    'ERP', 'SAP', '金蝶', '用友',
    'CRM', 'BOSS', 'BI', 'ETL', '数据仓库',
    '金融行业知识', '银行核心系统', '信贷系统', '支付系统', '证券交易',
    '网络技术', '路由交换', '防火墙', '负载均衡'
]

# ---------- 软技能关键词 ----------
SOFT_SKILLS = [
    '沟通能力', '团队协作', '协作能力', '合作能力', '表达能力', '理解能力',
    '抗压能力', '压力承受', '责任心', '责任感', '敬业精神',
    '学习能力', '快速学习', '自学能力',
    '逻辑思维', '分析能力', '解决问题', '问题解决',
    '创新能力', '创新思维', '独立工作', '主动性', '自驱力',
    '管理能力', '组织能力', '协调能力', '规划能力',
    '执行力', '应变能力', '适应能力', '服务意识'
]

# ---------- AI相关技术栈关键词 ----------
AI_KEYWORDS = [
    '大语言模型', 'LLM', 'GPT', '文心一言', 'Llama',
    '机器学习', '深度学习', '强化学习',
    '计算机视觉', '自然语言处理', 'NLP',
    'PyTorch', 'TensorFlow', 'LangChain',
    'Prompt工程', '模型微调', 'RAG', 'AI应用开发',
    'Transformer', 'BERT', 'ResNet', 'YOLO'
]

def extract_skills(text):
    """从文本中提取硬技能和软技能（仅提取明确出现的关键词）"""
    if not isinstance(text, str):
        return {'硬技能': [], '软技能': []}
    # 使用正则忽略大小写匹配
    hard = [kw for kw in HARD_SKILLS if re.search(re.escape(kw), text, re.IGNORECASE)]
    soft = [kw for kw in SOFT_SKILLS if re.search(re.escape(kw), text, re.IGNORECASE)]
    return {'硬技能': list(set(hard)), '软技能': list(set(soft))}

def extract_ai_stack(text):
    """提取AI相关技术栈（仅提取明确出现的关键词）"""
    if not isinstance(text, str):
        return []
    return list(set([kw for kw in AI_KEYWORDS if re.search(re.escape(kw), text, re.IGNORECASE)]))

def get_salary(row):
    """合并最低月薪和最高月薪"""
    low = row.get('最低月薪', '')
    high = row.get('最高月薪', '')
    if pd.notna(low) and pd.notna(high):
        return f"{int(low)}-{int(high)}" if isinstance(low, (int, float)) and isinstance(high, (int, float)) else f"{low}-{high}"
    elif pd.notna(low):
        return str(low)
    elif pd.notna(high):
        return str(high)
    return ''

def get_location(row):
    """合并工作城市和区域"""
    city = row.get('工作城市', '')
    area = row.get('工作区域', '')
    if pd.notna(area) and str(area).strip() and str(area).strip() != '-':
        return f"{city}({area})" if pd.notna(city) and str(city).strip() else area
    return city if pd.notna(city) and str(city).strip() else ''

def main():
    # 读取原始数据
    try:
        df = pd.read_excel(FILE_PATH, sheet_name=0)
    except FileNotFoundError:
        print(f"错误：找不到文件 '{FILE_PATH}'，请修改 FILE_PATH 变量为正确的路径。")
        return
    except Exception as e:
        print(f"读取文件失败：{e}")
        return

    # 随机抽取100条有效记录（跳过描述为空的行）
    df_valid = df[df['职位描述'].notna()]
    sample_size = min(100, len(df_valid))
    df_sample = df_valid.sample(n=sample_size, random_state=42)

    # 处理每条记录
    records = []
    for _, row in df_sample.iterrows():
        desc = str(row.get('职位描述', ''))
        skills = extract_skills(desc)
        ai_stack = extract_ai_stack(desc)

        # 格式化为 "硬技能：A、B；软技能：C、D"
        hard_str = '、'.join(skills['硬技能'])
        soft_str = '、'.join(skills['软技能'])
        skill_text = f"硬技能：{hard_str}；软技能：{soft_str}" if (hard_str or soft_str) else ''

        records.append({
            '职位名称': row.get('招聘岗位', ''),
            '薪资范围': get_salary(row),
            '工作地点': get_location(row),
            '技能要求': skill_text,
            '学历要求': row.get('学历要求', ''),
            '经验要求': row.get('要求经验', ''),
            'AI相关技术栈要求': '、'.join(ai_stack)
        })

    # 输出CSV
    df_out = pd.DataFrame(records)
    output_file = 'extracted_100_jobs.csv'
    # quoting=1 确保包含特殊字符的字段被正确包裹
    df_out.to_csv(output_file, index=False, encoding='utf-8-sig', quoting=1)
    print(f"成功抽取 {len(df_out)} 条记录，已保存至：{output_file}")

if __name__ == '__main__':
    main()