import pandas as pd
import json
import random

# 请将 file_path 修改为你的实际 Excel 文件路径
file_path = "岗位数据新版2024-2026_cleaned.xlsx"
df = pd.read_excel(file_path, sheet_name=0)

# 随机抽取100条（若不足100则全取）
sample_size = min(100, len(df))
df_sample = df.sample(n=sample_size, random_state=42)  # 固定种子以便复现

def get_salary(row):
    low = row.get("最低月薪", "")
    high = row.get("最高月薪", "")
    if pd.notna(low) and pd.notna(high):
        return f"{low}-{high}"
    elif pd.notna(low):
        return str(low)
    elif pd.notna(high):
        return str(high)
    else:
        return ""

def get_location(row):
    city = row.get("工作城市", "")
    area = row.get("工作区域", "")
    if pd.notna(area) and str(area).strip() and str(area).strip() != "-":
        return f"{city}({area})" if pd.notna(city) and str(city).strip() else area
    return city if pd.notna(city) and str(city).strip() else ""

def extract_skills_from_desc(desc):
    """
    仅从职位描述中提取明确提到的硬技能和软技能关键词。
    若不明确，则返回空数组，绝不推测。
    """
    if not isinstance(desc, str):
        return {"硬技能": [], "软技能": []}
    
    # 常见硬技能关键词（仅为示例，可根据实际描述扩展，但这里为了“不推测”保持精简）
    hard_keywords = [
        "Java", "Python", "C++", "Linux", "Spring", "MySQL", "Oracle",
        "Docker", "Kubernetes", "AWS", "Azure", "Hadoop", "Spark",
        "TensorFlow", "PyTorch", "React", "Vue", "Angular", "Node.js",
        "Go", "Rust", "Ruby", "PHP", ".NET", "C#", "SQL", "NoSQL",
        "Redis", "Kafka", "RabbitMQ", "Nginx", "Tomcat", "Weblogic",
        "Git", "Jenkins", "CI/CD", "DevOps", "Agile", "Scrum",
        "AI", "ML", "Deep Learning", "NLP", "Computer Vision"
    ]
    # 软技能关键词
    soft_keywords = [
        "沟通", "团队合作", "协作", "抗压", "学习能力", "解决问题",
        "分析能力", "组织能力", "管理能力", "协调能力", "表达",
        "责任心", "敬业", "主动", "创新", "思维"
    ]
    
    found_hard = [kw for kw in hard_keywords if kw.lower() in desc.lower()]
    found_soft = [kw for kw in soft_keywords if any(s in desc for s in [kw, kw.lower()])]
    
    # 去重
    found_hard = list(set(found_hard))
    found_soft = list(set(found_soft))
    
    return {"硬技能": found_hard, "软技能": found_soft}

def get_ai_stack(desc):
    """
    从职位描述中提取AI相关技术栈（如明确提及TensorFlow等）
    """
    if not isinstance(desc, str):
        return []
    ai_keywords = [
        "TensorFlow", "PyTorch", "Keras", "Caffe", "MXNet",
        "OpenAI", "GPT", "BERT", "Transformer", "LLM",
        "深度学习", "神经网络", "计算机视觉", "NLP", "自然语言处理",
        "机器学习", "强化学习", "大数据", "数据挖掘"
    ]
    found = [kw for kw in ai_keywords if kw.lower() in desc.lower()]
    return list(set(found))

records = []
for _, row in df_sample.iterrows():
    desc = row.get("职位描述", "")
    skills = extract_skills_from_desc(desc)
    ai_stack = get_ai_stack(desc)
    
    records.append({
        "职位名称": row.get("招聘岗位", ""),
        "薪资范围": get_salary(row),
        "工作地点": get_location(row),
        "技能要求": json.dumps(skills, ensure_ascii=False),  # 包含硬技能和软技能
        "学历要求": row.get("学历要求", ""),
        "经验要求": row.get("要求经验", ""),
        "AI相关技术栈要求": json.dumps(ai_stack, ensure_ascii=False)
    })

df_out = pd.DataFrame(records)
# 输出CSV（UTF-8 with BOM 便于Excel打开）
output_file = "extracted_100_jobs.csv"
df_out.to_csv(output_file, index=False, encoding="utf-8-sig")
print(f"已随机抽取 {len(df_out)} 条记录，保存至 {output_file}")