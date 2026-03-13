#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TDMS 数据提取脚本 - 2025-08-06 版本
"""

import os
from datetime import datetime, timedelta
from nptdms import TdmsFile
import numpy as np
import pandas as pd

# ========== 配置信息 ==========
TDMS_PATH = r"D:\CZY\2025_08_06_15_40_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250806_154738.tdms"
OUTPUT_DIR = r"D:\CZY\TDMS_extracted_data_20250806"

TRIGGER_THRESHOLD = 2.0  # CH0 > 2V 判定为激发
EXPECTED_DURATION = 120904.0  # Drop 数据时长（秒）

# 用户提供的是北京时间，需要转换为 UTC（北京时间 - 8小时）
DROP_START_TIME = datetime(2025, 8, 6, 7, 51, 50)  # UTC 时间（北京时间 15:51:50 - 8小时）
SAMPLING_INTERVAL = 0.1  # 采样间隔（秒）

os.makedirs(OUTPUT_DIR, exist_ok=True)

print("=" * 70)
print("TDMS 数据提取程序 - 2025-08-06")
print("=" * 70)

# ========== 第一步：读取 TDMS 文件 ==========
print("\n[Step 1] 读取 TDMS 文件...")
tdms = TdmsFile(TDMS_PATH)
group = tdms['AvgData']

ch0 = np.array(group['CH0'].data)
ch1 = np.array(group['CH1'].data)
ch2 = np.array(group['CH2'].data)
ch3 = np.array(group['CH3'].data)

print(f"✓ 读取成功")
print(f"  数据点总数: {len(ch0):,}")
print(f"  采样率: 10Hz，采样间隔: {SAMPLING_INTERVAL}秒")

# ========== 第二步：找出 trigger 激发区间 ==========
print("\n[Step 2] 找出 CH0 trigger 激发区间 (>2V)...")

trigger_indices = np.where(ch0 > TRIGGER_THRESHOLD)[0]

if len(trigger_indices) == 0:
    print("✗ 错误：未找到任何 >2V 的点，请检查阈值设置！")
    exit(1)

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
print(f"  期望时长: {EXPECTED_DURATION:,.1f} 秒")
print(f"  实际时长: {activation_duration:,.1f} 秒")

duration_diff = abs(activation_duration - EXPECTED_DURATION)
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

utc_times = [DROP_START_TIME + timedelta(seconds=i*SAMPLING_INTERVAL) for i in range(data_points)]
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

csv_output = os.path.join(OUTPUT_DIR, "TDMS_extracted_CH123_20250806.csv")
df.to_csv(csv_output, index=False, encoding='utf-8', float_format='%.20g')
print(f"✓ CSV 文件已保存: {csv_output}")
print(f"  文件大小: {os.path.getsize(csv_output) / 1024 / 1024:.2f} MB")

# 生成摘要报告
summary_file = os.path.join(OUTPUT_DIR, "extraction_summary_20250806.txt")
with open(summary_file, 'w', encoding='utf-8') as f:
    f.write("TDMS 数据提取摘要 (2025-08-06)\n")
    f.write("=" * 70 + "\n\n")
    f.write("1. Trigger 信号检测\n")
    f.write(f"   - 阈值: > {TRIGGER_THRESHOLD} V\n")
    f.write(f"   - 激发区间: [{i_start:,}, {i_end:,}]\n")
    f.write(f"   - 激发数据点数: {i_end - i_start + 1:,}\n\n")
    f.write("2. 时长验证\n")
    f.write(f"   - 期望时长: {EXPECTED_DURATION:,.1f} 秒\n")
    f.write(f"   - 实际时长: {activation_duration:,.1f} 秒\n")
    f.write(f"   - 差异: {duration_diff:,.1f} 秒\n")
    f.write(f"   - 误差率: {duration_diff/EXPECTED_DURATION*100:.3f}%\n")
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
print(f"\n输出目录: {OUTPUT_DIR}")
