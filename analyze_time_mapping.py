
import os
from datetime import datetime, timedelta
import numpy as np
from nptdms import TdmsFile

# 文件路径
TDMS_FILE = r"D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms"
DROPS_FILE = r"D:\CZY\2025_07_22_13_19_55\2025_07_22_13_19_55.Drops.txt"
SETS_FILE = r"D:\CZY\2025_07_22_13_19_55\2025_07_22_13_19_55.Sets.txt"


def gmt_to_beijing(gmt_time):
    """将格林威治时间转换为北京时间(+8小时)"""
    return gmt_time + timedelta(hours=8)


def read_drops_file():
    """读取Drops文件获取时间信息"""
    drops_data = []
    try:
        with open(DROPS_FILE, 'rb') as f:
            raw_data = f.read()
            text = raw_data.decode('utf-8', errors='replace')
            lines = text.splitlines()

            for line in lines[3:]:  # 跳过表头
                line = line.strip()
                if line:
                    parts = line.split()
                    if len(parts) >= 4:
                        try:
                            set_num = int(parts[0])
                            date_str = parts[1]
                            time_str = parts[2]
                            # 解析时间 (GMT)
                            gmt_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
                            drops_data.append({
                                'set': set_num,
                                'gmt_time': gmt_dt,
                                'beijing_time': gmt_to_beijing(gmt_dt)
                            })
                        except (ValueError, IndexError):
                            continue
    except Exception as e:
        print(f"读取Drops文件时出错: {e}")

    return drops_data


def get_tdms_info():
    """获取TDMS文件详细信息"""
    info = {}

    with TdmsFile.open(TDMS_FILE) as tdms_file:
        group = tdms_file["AvgData"]

        info['num_samples'] = len(group["CH0"])
        info['channels'] = []

        for i in range(4):
            ch_name = f"CH{i}"
            channel = group[ch_name]
            info['channels'].append({
                'name': ch_name,
                'dtype': channel.dtype,
                'length': len(channel),
                'first_10': channel[:10],
                'last_10': channel[-10:],
                'properties': channel.properties
            })

    return info


def main():
    print("=" * 70)
    print("TDMS与Drop数据时间对应关系分析")
    print("=" * 70)

    # 1. 读取Drop数据
    print("\n--- 1. Drop数据信息 ---")
    drops_data = read_drops_file()

    if not drops_data:
        print("无法读取Drop数据")
        print("将直接使用用户指定的时间范围进行处理")

        # 创建模拟的Drop数据
        user_start_time_gmt = datetime(2025, 7, 22, 13, 24, 17)
        user_end_time_gmt = datetime(2025, 7, 23, 15, 0, 33)

        drops_data = [
            {'set': 1, 'gmt_time': user_start_time_gmt, 'beijing_time': gmt_to_beijing(user_start_time_gmt)},
            {'set': 10000, 'gmt_time': user_end_time_gmt, 'beijing_time': gmt_to_beijing(user_end_time_gmt)}
        ]

    print(f"总共 {len(drops_data)} 条Drop记录")
    print(f"\n第一条:")
    print(f"  GMT:  {drops_data[0]['gmt_time']}")
    print(f"  北京时间: {drops_data[0]['beijing_time']}")

    print(f"\n最后一条:")
    print(f"  GMT:  {drops_data[-1]['gmt_time']}")
    print(f"  北京时间: {drops_data[-1]['beijing_time']}")

    # 计算时间跨度
    total_time = drops_data[-1]['gmt_time'] - drops_data[0]['gmt_time']
    print(f"\n总时间跨度: {total_time} ({total_time.total_seconds():.2f} 秒)")

    # 2. TDMS信息
    print("\n--- 2. TDMS数据信息 ---")
    tdms_info = get_tdms_info()

    sample_rate = 10.0  # Hz
    dt = 1.0 / sample_rate

    print(f"采样率: {sample_rate} Hz")
    print(f"采样间隔: {dt} 秒")
    print(f"数据点数: {tdms_info['num_samples']}")

    tdms_total_seconds = tdms_info['num_samples'] * dt
    tdms_total_hours = tdms_total_seconds / 3600
    print(f"TDMS总时长: {tdms_total_seconds:.2f} 秒 ({tdms_total_hours:.2f} 小时)")

    # 3. 对比分析
    print("\n--- 3. 时间对比 ---")
    print(f"Drop记录时长: {total_time.total_seconds():.2f} 秒")
    print(f"TDMS数据时长: {tdms_total_seconds:.2f} 秒")
    print(f"差值: {abs(total_time.total_seconds() - tdms_total_seconds):.2f} 秒")
    print(f"比值 (TDMS/Drop): {tdms_total_seconds / total_time.total_seconds():.4f}")

    # 4. 计算时间对应关系
    print("\n--- 4. 时间对应关系计算 ---")
    print("\n使用用户指定的时间范围进行提取...")

    user_start_time_gmt = datetime(2025, 7, 22, 13, 24, 17)
    user_end_time_gmt = datetime(2025, 7, 23, 15, 0, 33)

    # 计算时间对应关系
    drop_start_time = drops_data[0]['gmt_time']

    # 计算用户指定时间相对于Drop开始的偏移
    offset_start = (user_start_time_gmt - drop_start_time).total_seconds()
    offset_end = (user_end_time_gmt - drop_start_time).total_seconds()

    print(f"开始时间偏移: {offset_start:.2f} 秒")
    print(f"结束时间偏移: {offset_end:.2f} 秒")

    # 转换为索引
    idx_start = int(offset_start * sample_rate)
    idx_end = int(offset_end * sample_rate)

    print(f"TDMS起始索引: {idx_start}")
    print(f"TDMS结束索引: {idx_end}")
    print(f"数据点数量: {idx_end - idx_start + 1}")

    # 检查是否超出范围
    if idx_start < 0:
        print(f"警告: 起始索引 {idx_start} 小于0")
    if idx_end >= tdms_info['num_samples']:
        print(f"警告: 结束索引 {idx_end} 大于最大索引 {tdms_info['num_samples'] - 1}")

    # 5. 查看TDMS文件的通道示例数据
    print("\n--- 5. TDMS通道示例数据 ---")
    for ch in tdms_info['channels']:
        print(f"\n{ch['name']}:")
        print(f"  前10个点: {ch['first_10']}")
        print(f"  后10个点: {ch['last_10']}")
        print(f"  数据类型: {ch['dtype']}")

    print("\n" + "=" * 70)
    print("\n总结:")
    print("- 用户指定时间范围:")
    print(f"  GMT:  {user_start_time_gmt} - {user_end_time_gmt}")
    print(f"  北京时间: {gmt_to_beijing(user_start_time_gmt)} - {gmt_to_beijing(user_end_time_gmt)}")
    print("- TDMS数据: {} 个数据点，10Hz采样，时长 {:.2f} 秒".format(
        tdms_info['num_samples'], tdms_total_seconds))
    print("- 提取范围: TDMS索引 {} 到 {}".format(idx_start, idx_end))
    print("- 数据点数量: {}".format(idx_end - idx_start + 1))
    print("- 输出将包含北京时间 (GMT+8)")
    print("=" * 70)


if __name__ == "__main__":
    main()

