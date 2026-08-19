import pandas as pd
import numpy as np
from pathlib import Path

def sample_by_company_and_year(df, min_per_company=30, max_per_company=50):
    """
    按公司分组，确保每个公司每个年份都有记录，且总数控制在30-50条之间
    
    Args:
        df: 原始DataFrame
        min_per_company: 每个公司最少保留条数
        max_per_company: 每个公司最多保留条数
    
    Returns:
        清洗后的DataFrame
    """
    sampled_dfs = []
    
    for company, group in df.groupby('企业名称'):
        total = len(group)
        if total == 0:
            continue
        
        # 按年份分组
        year_groups = {}
        for year in [2024, 2025, 2026]:
            year_data = group[group['招聘发布年份'] == year]
            if not year_data.empty:
                year_groups[year] = year_data
        
        if not year_groups:
            continue
        
        print(f"处理: {company} (共{total}条, 年份: {list(year_groups.keys())})")
        
        # 如果总数量小于等于最小要求，全部保留
        if total <= min_per_company:
            print(f"  数据量{total} <= {min_per_company}，全部保留")
            sampled_dfs.append(group)
            continue
        
        # 目标总数：在 [min_per_company, max_per_company] 之间，但不能超过实际总数
        target_total = min(max_per_company, total)
        target_total = max(min_per_company, target_total)  # 确保至少min_per_company
        
        num_years = len(year_groups)
        if num_years == 0:
            continue
        
        # 先计算每年至少1条，剩余的按比例分配
        base = {year: 1 for year in year_groups}
        remaining_target = target_total - num_years
        if remaining_target < 0:
            remaining_target = 0
        
        # 计算每年可增加的最大数量（实际条数-1）
        max_extra = {year: len(yr) - 1 for year, yr in year_groups.items()}
        total_extra = sum(max_extra.values())
        
        # 按比例分配剩余名额
        if total_extra > 0 and remaining_target > 0:
            # 先按比例分配取整
            extra_assigned = {}
            assigned_sum = 0
            for year in year_groups:
                # 比例
                ratio = max_extra[year] / total_extra
                target_extra = remaining_target * ratio
                # 先取下整
                assigned = int(target_extra)
                extra_assigned[year] = assigned
                assigned_sum += assigned
            # 如果还有剩余，按小数部分从大到小分配
            diff = remaining_target - assigned_sum
            if diff > 0:
                # 计算小数部分
                fractions = {}
                for year in year_groups:
                    ratio = max_extra[year] / total_extra
                    frac = (remaining_target * ratio) - extra_assigned[year]
                    fractions[year] = frac
                sorted_years = sorted(fractions.keys(), key=lambda y: fractions[y], reverse=True)
                for i in range(diff):
                    year = sorted_years[i % len(sorted_years)]
                    # 不能超过最大可增加量
                    if extra_assigned[year] < max_extra[year]:
                        extra_assigned[year] += 1
        else:
            extra_assigned = {year: 0 for year in year_groups}
        
        # 最终采样数量
        final_sample = {}
        for year in year_groups:
            final_sample[year] = 1 + extra_assigned.get(year, 0)
            # 不能超过该年实际条数
            final_sample[year] = min(final_sample[year], len(year_groups[year]))
        
        # 由于取整可能导致总数不足或超出，调整
        current_total = sum(final_sample.values())
        if current_total < target_total:
            # 需要增加，找还能增加的年份
            need = target_total - current_total
            sorted_years = sorted(
                year_groups.keys(),
                key=lambda y: len(year_groups[y]) - final_sample[y],
                reverse=True
            )
            for year in sorted_years:
                if need <= 0:
                    break
                extra = len(year_groups[year]) - final_sample[year]
                if extra > 0:
                    add = min(need, extra)
                    final_sample[year] += add
                    need -= add
        elif current_total > target_total:
            # 需要减少，但保证每年至少1条
            need = current_total - target_total
            sorted_years = sorted(
                year_groups.keys(),
                key=lambda y: final_sample[y]  # 从数量少的开始减
            )
            for year in sorted_years:
                if need <= 0:
                    break
                if final_sample[year] > 1:
                    reduce = min(need, final_sample[year] - 1)
                    final_sample[year] -= reduce
                    need -= reduce
        
        # 最终确保每年至少1条且不超过实际条数
        for year in year_groups:
            final_sample[year] = max(1, min(final_sample[year], len(year_groups[year])))
        
        # 执行采样
        sampled_parts = []
        for year, n in final_sample.items():
            year_data = year_groups[year]
            n = min(n, len(year_data))
            if n > 0:
                sampled = year_data.sample(n=n, random_state=42)
                sampled_parts.append(sampled)
        
        result = pd.concat(sampled_parts)
        # 修正 f-string 中的括号
        year_counts = result['招聘发布年份'].value_counts()
        print(f"  抽取: {len(result)}条 (各年份: {dict(year_counts)})")
        sampled_dfs.append(result)
    
    if not sampled_dfs:
        return pd.DataFrame()
    
    return pd.concat(sampled_dfs, ignore_index=True)


def clean_recruitment_data(input_path, output_path=None, min_per_company=30, max_per_company=50):
    # 同之前的 clean_recruitment_data 函数，保持不变
    if output_path is None:
        input_file = Path(input_path)
        output_path = input_file.parent / f"{input_file.stem}_cleaned.xlsx"
    
    print(f"读取文件: {input_path}")
    
    # 读取所有sheet
    all_sheets = pd.read_excel(input_path, sheet_name=None, header=0)
    
    print(f"发现 {len(all_sheets)} 个sheet")
    
    # 合并所有sheet
    dfs = []
    for sheet_name, df in all_sheets.items():
        # 检查是否有必要的列
        if '企业名称' in df.columns and '招聘发布年份' in df.columns:
            dfs.append(df)
        else:
            print(f"  跳过sheet '{sheet_name}': 缺少必要列")
    
    if not dfs:
        print("错误: 没有找到有效的sheet")
        return
    
    combined_df = pd.concat(dfs, ignore_index=True)
    print(f"合并后总数据量: {len(combined_df)}条")
    print(f"年份分布: {dict(combined_df['招聘发布年份'].value_counts().sort_index())}")
    print(f"公司数量: {combined_df['企业名称'].nunique()}")
    
    # 只保留2024-2026年的数据
    combined_df = combined_df[combined_df['招聘发布年份'].between(2024, 2026)].copy()
    print(f"过滤后数据量: {len(combined_df)}条")
    
    if combined_df.empty:
        print("没有2024-2026年的数据")
        return
    
    # 执行采样
    cleaned_df = sample_by_company_and_year(
        combined_df, 
        min_per_company=min_per_company,
        max_per_company=max_per_company
    )
    
    if cleaned_df.empty:
        print("没有数据被保留")
        return
    
    print(f"\n清洗后数据量: {len(cleaned_df)}条")
    print(f"年份分布: {dict(cleaned_df['招聘发布年份'].value_counts().sort_index())}")
    print(f"公司数量: {cleaned_df['企业名称'].nunique()}")
    
    # 按公司统计
    print("\n各公司保留条数:")
    for company, count in cleaned_df['企业名称'].value_counts().items():
        years = cleaned_df[cleaned_df['企业名称'] == company]['招聘发布年份'].value_counts().sort_index()
        year_str = ', '.join([f"{y}:{c}" for y, c in years.items()])
        print(f"  {company}: {count}条 ({year_str})")
    
    # 保存
    cleaned_df.to_excel(output_path, index=False)
    print(f"\n已保存到: {output_path}")


if __name__ == "__main__":
    input_file = "岗位数据新版2024-2026.xlsx"
    clean_recruitment_data(input_file)