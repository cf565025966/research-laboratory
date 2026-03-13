#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从TDMS文件中提取对应Drop时间范围的数据
任务：提取UTC 2025-07-22 05:24:17 ~ 2025-07-23 07:00:33的数据（对应Drop001~Drop10000）
"""

import os
from datetime import datetime, timedelta
from nptdms import TdmsFile
import numpy as np
import pandas as pd

# 设置路径
DROP_DIR = r"D:\CZY\2025_07_22_13_19_55\Set001"
TDMS_PATH = r"D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms"
OUTPUT_DIR = r"D:\CZY\TDMS_extracted_data"

# 创建输出目录
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Step 1: 读取Drop文件的时间戳
print("=" * 60)
print("第1步：读取Drop文件时间戳")
print("=" * 60)

def read_drop_time(drop_path):
    """从DROP文件头读取时间戳"""
    with open(drop_path, 'rb') as f:
        header = f.read(500).decode('ascii', errors='ignore')
        # 查找 "Time(GMT):" 后面的时间
        for line in header.split('\n'):
            if 'Time(GMT):' in line:
                # 格式: "Time(GMT): 2025 07 22 05:24:17"
                time_str = line.split('Time(GMT):')[1].strip()
                dt = datetime.strptime(time_str, '%Y %m %d %H:%M:%S')
                return dt
    return None

drop001_time = read_drop_time(os.path.join(DROP_DIR, "Drop001.dat"))
drop10000_time = read_drop_time(os.path.join(DROP_DIR, "Drop10000.dat"))

print(f"Drop001 时间 (UTC): {drop001_time}")
print(f"Drop10000 时间 (UTC): {drop10000_time}")
print(f"北京时间 (UTC+8):")
print(f"  Drop001:  {drop001_time + timedelta(hours=8)}")
print(f"  Drop10000: {drop10000_time + timedelta(hours=8)}")

time_span = drop10000_time - drop001_time
total_seconds = time_span.total_seconds()
print(f"\n时间跨度: {time_span} = {total_seconds} 秒")

# Step 2: 查看TDMS文件信息
print("\n" + "=" * 60)
print("第2步：TDMS文件信息")
print("=" * 60)

tdms = TdmsFile(TDMS_PATH)
group = tdms['AvgData']
ch0 = group['CH0']

print(f"TDMS文件大小: {os.path.getsize(TDMS_PATH) / 1024 / 1024:.2f} MB")
print(f"数据点总数: {len(ch0.data):,}")
print(f"采样间隔: {ch0.properties['wf_increment']} 秒")
print(f"总时长: {len(ch0.data) * ch0.properties['wf_increment'] / 3600:.2f} 小时")

# Step 3: 根据时间推算数据范围
print("\n" + "=" * 60)
print("第3步：时间对应关系分析")
print("=" * 60)

# 由于不知道TDMS的绝对起始时间，我们需要做一个假设或查找其他线索
# 根据文件名中的时间戳"132307"和Drop001的时间"05:24:17"
# 推测可能是从某个时刻开始的

# 计算Drop数据的采样间隔
avg_drop_interval = total_seconds / 9999  # Drop 1到Drop 10000
print(f"平均每个Drop的时长: {avg_drop_interval:.3f} 秒")

# 提取数据后进行保存
print("\n" + "=" * 60)
print("第4步：提取关键数据")
print("=" * 60)

# 读取所有通道数据
channels_data = {}
channel_names = []
for channel in group.channels():
    channel_names.append(channel.name)
    channels_data[channel.name] = channel.data
    print(f"已读取 {channel.name}: {len(channel.data):,} 个数据点")

# 输出汇总信息到文件
summary_file = os.path.join(OUTPUT_DIR, "data_info_summary.txt")
with open(summary_file, 'w', encoding='utf-8') as f:
    f.write("TDMS数据提取任务摘要\n")
    f.write("=" * 60 + "\n\n")
    f.write("数据时间范围 (UTC):\n")
    f.write(f"  开始: Drop001 - {drop001_time}\n")
    f.write(f"  结束: Drop10000 - {drop10000_time}\n")
    f.write(f"  跨度: {time_span}\n\n")
    f.write("数据时间范围 (北京时间 UTC+8):\n")
    f.write(f"  开始: {drop001_time + timedelta(hours=8)}\n")
    f.write(f"  结束: {drop10000_time + timedelta(hours=8)}\n\n")
    f.write(f"TDMS文件信息:\n")
    f.write(f"  通道数: {len(channel_names)}\n")
    f.write(f"  通道: {', '.join(channel_names)}\n")
    f.write(f"  数据点总数: {len(ch0.data):,}\n")
    f.write(f"  采样率: 10 Hz\n")
    f.write(f"  总时长: {len(ch0.data) * ch0.properties['wf_increment'] / 3600:.2f} 小时\n")
    f.write(f"  ({len(ch0.data) * ch0.properties['wf_increment'] / 86400:.2f} 天)\n\n")
    f.write(f"Drop数据信息:\n")
    f.write(f"  Drop001到Drop10000: 9999个Drop\n")
    f.write(f"  平均每Drop占用时长: {avg_drop_interval:.3f} 秒\n")

print(f"\n汇总信息已保存到: {summary_file}")

print("\n" + "=" * 60)
print("✓ 初步分析完成！")
print("=" * 60)
print("\n下一步需要确定TDMS文件的精确起始时间。")
print("建议方案:")
print("1. 查看是否有其他配置文件记录TDMS的开始时间")
print("2. 或者基于时间对齐假设（如TDMS从Drop001开始记录）")
