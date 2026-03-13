#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用 TDMS 数据提取脚本
用法: python extract_tdms_universal.py <TDMS文件路径> <输出目录> [北京时间起始] [预期时长秒]

例如（只需最少参数）:
  python extract_tdms_universal.py "D:\...\AvgData_20250722_132307.tdms" "D:\output"

例如（带验证参数）:
  python extract_tdms_universal.py "D:\...\AvgData_20250722_132307.tdms" "D:\output" "2025-07-22 13:24:17" 92176
"""

import os
import sys
from datetime import datetime, timedelta
from nptdms import TdmsFile
import numpy as np
import pandas as pd

def extract_tdms(tdms_path, output_dir, beijing_start_time_str=None, expected_duration=None):
    """
    通用TDMS数据提取函数
    
    参数:
        tdms_path: TDMS文件的完整路径（必需）
        output_dir: 输出目录（必需）
        beijing_start_time_str: 北京时间起始时间，格式 "YYYY-MM-DD HH:MM:SS"（可选，仅用于验证和时间标注）
        expected_duration: 预期时长（秒）（可选，仅用于验证）
    """
    
    TRIGGER_THRESHOLD = 2.0
    SAMPLING_INTERVAL = 0.1
    
    # 验证文件存在
    if not os.path.exists(tdms_path):
        print(f"✗ 错误：TDMS文件不存在: {tdms_path}")
        return False
    
    os.makedirs(output_dir, exist_ok=True)
    
    # 如果提供了北京时间，转换为UTC；否则使用trigger的起点作为参考
    if beijing_start_time_str:
        try:
            beijing_time = datetime.strptime(beijing_start_time_str, "%Y-%m-%d %H:%M:%S")
            utc_start_time = beijing_time - timedelta(hours=8)
            date_str = beijing_time.strftime("%Y%m%d")
        except ValueError:
            print(f"✗ 错误：时间格式不正确，应为 'YYYY-MM-DD HH:MM:SS'")
            return False
    else:
        # 如果没提供时间，后面会根据trigger起点计算
        utc_start_time = None
        date_str = None
    
    print("=" * 70)
    print(f"TDMS 数据提取程序")
    if date_str:
        print(f"日期: {date_str}")
    print("=" * 70)
    
    # ========== 第一步：读取 TDMS 文件 ==========
    print("\n[Step 1] 读取 TDMS 文件...")
    try:
        tdms = TdmsFile(tdms_path)
        group = tdms['AvgData']
        
        ch0 = np.array(group['CH0'].data)
        ch1 = np.array(group['CH1'].data)
        ch2 = np.array(group['CH2'].data)
        ch3 = np.array(group['CH3'].data)
        
        print(f"✓ 读取成功")
        print(f"  数据点总数: {len(ch0):,}")
        print(f"  采样率: 10Hz，采样间隔: {SAMPLING_INTERVAL}秒")
    except Exception as e:
        print(f"✗ 读取TDMS文件失败: {e}")
        return False
    
    # ========== 第二步：找出 trigger 激发区间 ==========
    print("\n[Step 2] 找出 CH0 trigger 激发区间 (>2V)...")
    
    trigger_indices = np.where(ch0 > TRIGGER_THRESHOLD)[0]
    
    if len(trigger_indices) == 0:
        print("✗ 错误：未找到任何 >2V 的点，请检查阈值设置！")
        return False
    
    i_start = trigger_indices[0]
    i_end = trigger_indices[-1]
    
    print(f"✓ 找到激发区间")
    print(f"  第一个激发点序号: {i_start:,}")
    print(f"  最后一个激发点序号: {i_end:,}")
    print(f"  激发数据点数: {i_end - i_start + 1:,}")
    
    activation_duration = (i_end - i_start) * SAMPLING_INTERVAL
    print(f"  激发时长: {activation_duration:,.1f} 秒 ({activation_duration/3600:.2f} 小时)")
    
    # ========== 第三步：验证时长是否匹配（如果提供了预期时长）==========
    if expected_duration:
        print("\n[Step 3] 验证时长是否匹配...")
        print(f"  期望时长: {expected_duration:,.1f} 秒")
        print(f"  实际时长: {activation_duration:,.1f} 秒")
        
        duration_diff = abs(activation_duration - expected_duration)
        print(f"  时长差异: {duration_diff:,.1f} 秒")
        
        if duration_diff < 1000:
            print(f"✓ 时长验证通过！误差 < 1000秒")
        else:
            print(f"⚠ 警告：时长差异较大！")
    else:
        print("\n[Step 3] 时长验证已跳过（未提供预期时长）")
        duration_diff = None
    
    # ========== 第四步：提取数据 ==========
    print("\n[Step 4] 提取 CH1、CH2、CH3 数据...")
    
    ch1_extracted = ch1[i_start:i_end+1]
    ch2_extracted = ch2[i_start:i_end+1]
    ch3_extracted = ch3[i_start:i_end+1]
    
    data_points = len(ch1_extracted)
    print(f"✓ 提取完成，共 {data_points:,} 个数据点")
    
    # ========== 第五步：生成时间戳 ==========
    print("\n[Step 5] 为每个数据点生成时间戳...")
    
    # 如果没提供北京时间，就用trigger起点作为参考
    if not utc_start_time:
        utc_start_time = datetime(2025, 1, 1)  # 默认参考点
        beijing_time_display = "（使用默认参考时间）"
    else:
        beijing_time_display = ""
    
    utc_times = [utc_start_time + timedelta(seconds=i*SAMPLING_INTERVAL) for i in range(data_points)]
    beijing_times = [t + timedelta(hours=8) for t in utc_times]
    
    print(f"✓ 时间戳生成完成 {beijing_time_display}")
    print(f"  起始时间 (UTC): {utc_times[0]}")
    print(f"  结束时间 (UTC): {utc_times[-1]}")
    print(f"  起始时间 (北京): {beijing_times[0]}")
    print(f"  结束时间 (北京): {beijing_times[-1]}")
    
    # ========== 第六步：创建输出表格 ==========
    print("\n[Step 6] 创建输出表格...")
    
    df = pd.DataFrame({
        '序号': range(data_points),
        'UTC_时间': [t.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] for t in utc_times],
        '北京时间': [t.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] for t in beijing_times],
        'CH1': ch1_extracted,
        'CH2': ch2_extracted,
        'CH3': ch3_extracted
    })
    
    print(f"✓ 表格创建完成，共 {len(df)} 行")
    
    # ========== 第七步：保存文件 ==========
    print("\n[Step 7] 保存文件...")
    
    if date_str:
        csv_filename = f"TDMS_extracted_CH123_{date_str}.csv"
        summary_filename = f"extraction_summary_{date_str}.txt"
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_filename = f"TDMS_extracted_CH123_{timestamp}.csv"
        summary_filename = f"extraction_summary_{timestamp}.txt"
    
    csv_output = os.path.join(output_dir, csv_filename)
    df.to_csv(csv_output, index=False, encoding='utf-8', float_format='%.20g')
    file_size_mb = os.path.getsize(csv_output) / 1024 / 1024
    print(f"✓ CSV 文件已保存: {csv_output}")
    print(f"  文件大小: {file_size_mb:.2f} MB")
    
    # 生成摘要报告
    summary_file = os.path.join(output_dir, summary_filename)
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write(f"TDMS 数据提取摘要\n")
        f.write("=" * 70 + "\n\n")
        f.write("1. Trigger 信号检测\n")
        f.write(f"   - 阈值: > {TRIGGER_THRESHOLD} V\n")
        f.write(f"   - 激发区间: [{i_start:,}, {i_end:,}]\n")
        f.write(f"   - 激发数据点数: {i_end - i_start + 1:,}\n\n")
        f.write("2. 时长验证\n")
        if expected_duration:
            f.write(f"   - 期望时长: {expected_duration:,.1f} 秒\n")
            f.write(f"   - 实际时长: {activation_duration:,.1f} 秒\n")
            f.write(f"   - 差异: {duration_diff:,.1f} 秒\n")
            f.write(f"   - 误差率: {duration_diff/expected_duration*100:.3f}%\n")
            if duration_diff < 1000:
                f.write(f"   - 结论: ✓ 验证通过\n\n")
            else:
                f.write(f"   - 结论: ⚠ 需检查\n\n")
        else:
            f.write(f"   - 实际时长: {activation_duration:,.1f} 秒\n")
            f.write(f"   - 验证: 未提供预期时长，跳过验证\n\n")
        f.write("3. 提取数据信息\n")
        f.write(f"   - 提取通道: CH1, CH2, CH3\n")
        f.write(f"   - 数据点数: {data_points:,}\n")
        f.write(f"   - 采样率: 10 Hz\n")
        f.write(f"   - 时间范围 (UTC): {utc_times[0]} ~ {utc_times[-1]}\n")
        f.write(f"   - 时间范围 (北京): {beijing_times[0]} ~ {beijing_times[-1]}\n\n")
        f.write("4. 输出文件\n")
        f.write(f"   - CSV: {csv_output}\n")
    
    print(f"✓ 摘要报告已保存: {summary_file}")
    
    print("\n" + "=" * 70)
    print("✓ 数据提取完成！")
    print("=" * 70)
    print(f"\n输出目录: {output_dir}")
    
    return True

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python extract_tdms_universal.py <TDMS文件路径> <输出目录> [北京时间起始] [预期时长秒]")
        print()
        print("最少参数（只提取数据）:")
        print('  python extract_tdms_universal.py "D:\\path\\AvgData_*.tdms" "D:\\output"')
        print()
        print("完整参数（含验证）:")
        print('  python extract_tdms_universal.py "D:\\path\\AvgData_*.tdms" "D:\\output" "2025-07-22 13:24:17" 92176')
        sys.exit(1)
    
    tdms_file = sys.argv[1]
    output_path = sys.argv[2]
    beijing_time = sys.argv[3] if len(sys.argv) > 3 else None
    duration = float(sys.argv[4]) if len(sys.argv) > 4 else None
    
    success = extract_tdms(tdms_file, output_path, beijing_time, duration)
    sys.exit(0 if success else 1)


import os
import sys
from datetime import datetime, timedelta
from nptdms import TdmsFile
import numpy as np
import pandas as pd

def extract_tdms(tdms_path, beijing_start_time_str, expected_duration, output_dir):
    """
    通用TDMS数据提取函数
    
    参数:
        tdms_path: TDMS文件的完整路径
        beijing_start_time_str: 北京时间起始时间，格式 "YYYY-MM-DD HH:MM:SS"
        expected_duration: 预期时长（秒）
        output_dir: 输出目录
    """
    
    TRIGGER_THRESHOLD = 2.0
    SAMPLING_INTERVAL = 0.1
    
    # 验证文件存在
    if not os.path.exists(tdms_path):
        print(f"✗ 错误：TDMS文件不存在: {tdms_path}")
        return False
    
    os.makedirs(output_dir, exist_ok=True)
    
    # 解析北京时间并转换为UTC
    try:
        beijing_time = datetime.strptime(beijing_start_time_str, "%Y-%m-%d %H:%M:%S")
        utc_start_time = beijing_time - timedelta(hours=8)
    except ValueError:
        print(f"✗ 错误：时间格式不正确，应为 'YYYY-MM-DD HH:MM:SS'")
        return False
    
    # 提取日期用于文件命名
    date_str = beijing_time.strftime("%Y%m%d")
    
    print("=" * 70)
    print(f"TDMS 数据提取程序 - {date_str}")
    print("=" * 70)
    
    # ========== 第一步：读取 TDMS 文件 ==========
    print("\n[Step 1] 读取 TDMS 文件...")
    try:
        tdms = TdmsFile(tdms_path)
        group = tdms['AvgData']
        
        ch0 = np.array(group['CH0'].data)
        ch1 = np.array(group['CH1'].data)
        ch2 = np.array(group['CH2'].data)
        ch3 = np.array(group['CH3'].data)
        
        print(f"✓ 读取成功")
        print(f"  数据点总数: {len(ch0):,}")
        print(f"  采样率: 10Hz，采样间隔: {SAMPLING_INTERVAL}秒")
    except Exception as e:
        print(f"✗ 读取TDMS文件失败: {e}")
        return False
    
    # ========== 第二步：找出 trigger 激发区间 ==========
    print("\n[Step 2] 找出 CH0 trigger 激发区间 (>2V)...")
    
    trigger_indices = np.where(ch0 > TRIGGER_THRESHOLD)[0]
    
    if len(trigger_indices) == 0:
        print("✗ 错误：未找到任何 >2V 的点，请检查阈值设置！")
        return False
    
    i_start = trigger_indices[0]
    i_end = trigger_indices[-1]
    
    print(f"✓ 找到激发区间")
    print(f"  第一个激发点序号: {i_start:,}")
    print(f"  最后一个激发点序号: {i_end:,}")
    print(f"  激发数据点数: {i_end - i_start + 1:,}")
    
    activation_duration = (i_end - i_start) * SAMPLING_INTERVAL
    print(f"  激发时长: {activation_duration:,.1f} 秒 ({activation_duration/3600:.2f} 小时)")
    
    # ========== 第三步：验证时长是否匹配 ==========
    print("\n[Step 3] 验证时长是否匹配...")
    print(f"  期望时长: {expected_duration:,.1f} 秒")
    print(f"  实际时长: {activation_duration:,.1f} 秒")
    
    duration_diff = abs(activation_duration - expected_duration)
    print(f"  时长差异: {duration_diff:,.1f} 秒")
    
    if duration_diff < 1000:
        print(f"✓ 时长验证通过！误差 < 1000秒")
    else:
        print(f"⚠ 警告：时长差异较大！")
    
    # ========== 第四步：提取数据 ==========
    print("\n[Step 4] 提取 CH1、CH2、CH3 数据...")
    
    ch1_extracted = ch1[i_start:i_end+1]
    ch2_extracted = ch2[i_start:i_end+1]
    ch3_extracted = ch3[i_start:i_end+1]
    
    data_points = len(ch1_extracted)
    print(f"✓ 提取完成，共 {data_points:,} 个数据点")
    
    # ========== 第五步：生成时间戳 ==========
    print("\n[Step 5] 为每个数据点生成时间戳...")
    
    utc_times = [utc_start_time + timedelta(seconds=i*SAMPLING_INTERVAL) for i in range(data_points)]
    beijing_times = [t + timedelta(hours=8) for t in utc_times]
    
    print(f"✓ 时间戳生成完成")
    print(f"  起始时间 (UTC): {utc_times[0]}")
    print(f"  结束时间 (UTC): {utc_times[-1]}")
    print(f"  起始时间 (北京): {beijing_times[0]}")
    print(f"  结束时间 (北京): {beijing_times[-1]}")
    
    # ========== 第六步：创建输出表格 ==========
    print("\n[Step 6] 创建输出表格...")
    
    df = pd.DataFrame({
        '序号': range(data_points),
        'UTC_时间': [t.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] for t in utc_times],
        '北京时间': [t.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] for t in beijing_times],
        'CH1': ch1_extracted,
        'CH2': ch2_extracted,
        'CH3': ch3_extracted
    })
    
    print(f"✓ 表格创建完成，共 {len(df)} 行")
    
    # ========== 第七步：保存文件 ==========
    print("\n[Step 7] 保存文件...")
    
    csv_output = os.path.join(output_dir, f"TDMS_extracted_CH123_{date_str}.csv")
    df.to_csv(csv_output, index=False, encoding='utf-8', float_format='%.20g')
    file_size_mb = os.path.getsize(csv_output) / 1024 / 1024
    print(f"✓ CSV 文件已保存: {csv_output}")
    print(f"  文件大小: {file_size_mb:.2f} MB")
    
    # 生成摘要报告
    summary_file = os.path.join(output_dir, f"extraction_summary_{date_str}.txt")
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write(f"TDMS 数据提取摘要 ({date_str})\n")
        f.write("=" * 70 + "\n\n")
        f.write("1. Trigger 信号检测\n")
        f.write(f"   - 阈值: > {TRIGGER_THRESHOLD} V\n")
        f.write(f"   - 激发区间: [{i_start:,}, {i_end:,}]\n")
        f.write(f"   - 激发数据点数: {i_end - i_start + 1:,}\n\n")
        f.write("2. 时长验证\n")
        f.write(f"   - 期望时长: {expected_duration:,.1f} 秒\n")
        f.write(f"   - 实际时长: {activation_duration:,.1f} 秒\n")
        f.write(f"   - 差异: {duration_diff:,.1f} 秒\n")
        f.write(f"   - 误差率: {duration_diff/expected_duration*100:.3f}%\n")
        if duration_diff < 1000:
            f.write(f"   - 结论: ✓ 验证通过\n\n")
        else:
            f.write(f"   - 结论: ⚠ 需检查\n\n")
        f.write("3. 提取数据信息\n")
        f.write(f"   - 提取通道: CH1, CH2, CH3\n")
        f.write(f"   - 数据点数: {data_points:,}\n")
        f.write(f"   - 采样率: 10 Hz\n")
        f.write(f"   - 时间范围 (UTC): {utc_times[0]} ~ {utc_times[-1]}\n")
        f.write(f"   - 时间范围 (北京): {beijing_times[0]} ~ {beijing_times[-1]}\n\n")
        f.write("4. 输出文件\n")
        f.write(f"   - CSV: {csv_output}\n")
    
    print(f"✓ 摘要报告已保存: {summary_file}")
    
    print("\n" + "=" * 70)
    print("✓ 数据提取完成！")
    print("=" * 70)
    print(f"\n输出目录: {output_dir}")
    
    return True

if __name__ == "__main__":
    if len(sys.argv) != 5:
        print("用法: python extract_tdms_universal.py <TDMS文件路径> <北京时间起始> <预期时长秒> <输出目录>")
        print()
        print("例如:")
        print('  python extract_tdms_universal.py "D:\\CZY\\2025_07_22_13_19_55\\JY9516TestSystem_Diff_V3\\Data\\AvgData_20250722_132307.tdms" "2025-07-22 13:24:17" 92176 "D:\\CZY\\TDMS_extracted_data_20250722"')
        sys.exit(1)
    
    tdms_file = sys.argv[1]
    start_time = sys.argv[2]
    duration = float(sys.argv[3])
    output_path = sys.argv[4]
    
    success = extract_tdms(tdms_file, start_time, duration, output_path)
    sys.exit(0 if success else 1)
