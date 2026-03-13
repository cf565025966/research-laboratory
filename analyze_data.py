
import os
from datetime import datetime, timedelta
import numpy as np

try:
    from nptdms import TdmsFile
    HAS_NPTDMS = True
except ImportError:
    HAS_NPTDMS = False
    print("npTDMS not installed, will try to install...")

# 文件路径
TDMS_FILE = r"D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms"
DROPS_FILE = r"D:\CZY\2025_07_22_13_19_55\2025_07_22_13_19_55.Drops.txt"
SETS_FILE = r"D:\CZY\2025_07_22_13_19_55\2025_07_22_13_19_55.Sets.txt"
DROP_FIRST = r"D:\CZY\2025_07_22_13_19_55\Set001\Drop001.dat"
DROP_LAST = r"D:\CZY\2025_07_22_13_19_55\Set001\Drop10000.dat"


def gmt_to_beijing(gmt_time):
    """将格林威治时间转换为北京时间(+8小时)"""
    return gmt_time + timedelta(hours=8)


def read_drops_file():
    """读取Drops文件获取时间信息"""
    drops_data = []
    try:
        with open(DROPS_FILE, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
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


def analyze_tdms():
    """分析TDMS文件结构"""
    if not HAS_NPTDMS:
        print("无法分析TDMS文件: 缺少npTDMS库")
        return None

    print(f"\n正在分析TDMS文件: {TDMS_FILE}")
    print(f"文件存在: {os.path.exists(TDMS_FILE)}")

    if not os.path.exists(TDMS_FILE):
        print("TDMS文件不存在!")
        return None

    try:
        with TdmsFile.open(TDMS_FILE) as tdms_file:
            print("\n=== TDMS文件结构 ===")
            print(f"组数: {len(tdms_file.groups())}")

            for group in tdms_file.groups():
                print(f"\n组名: {group.name}")
                print(f"  通道数: {len(group.channels())}")
                for channel in group.channels():
                    print(f"  通道: {channel.name}")
                    print(f"    数据类型: {channel.dtype}")
                    print(f"    数据点数: {len(channel)}")
                    if len(channel) > 0:
                        print(f"    前5个数据点: {channel[:5]}")

                    # 检查是否有时间信息
                    if hasattr(channel, 'time_track'):
                        print(f"    有时间轨道")
                    if channel.properties:
                        print(f"    属性: {channel.properties}")

            return tdms_file
    except Exception as e:
        print(f"读取TDMS文件时出错: {e}")
        import traceback
        traceback.print_exc()
        return None


def check_drop_files():
    """检查Drop文件"""
    print(f"\n=== Drop文件信息 ===")
    print(f"Drop001.dat 存在: {os.path.exists(DROP_FIRST)}")
    print(f"Drop10000.dat 存在: {os.path.exists(DROP_LAST)}")

    if os.path.exists(DROP_FIRST):
        size_first = os.path.getsize(DROP_FIRST)
        print(f"Drop001.dat 大小: {size_first} 字节")

    if os.path.exists(DROP_LAST):
        size_last = os.path.getsize(DROP_LAST)
        print(f"Drop10000.dat 大小: {size_last} 字节")


def main():
    print("=" * 60)
    print("重力数据分析仪")
    print("=" * 60)

    # 1. 检查Drop文件
    check_drop_files()

    # 2. 读取Drops文件获取时间信息
    print(f"\n=== 读取时间信息 ===")
    drops_data = read_drops_file()

    if drops_data:
        print(f"共读取到 {len(drops_data)} 条Drop记录")
        print(f"\n第一条记录:")
        print(f"  Set: {drops_data[0]['set']}")
        print(f"  格林威治时间: {drops_data[0]['gmt_time']}")
        print(f"  北京时间:     {drops_data[0]['beijing_time']}")

        if len(drops_data) > 1:
            print(f"\n最后一条记录:")
            print(f"  Set: {drops_data[-1]['set']}")
            print(f"  格林威治时间: {drops_data[-1]['gmt_time']}")
            print(f"  北京时间:     {drops_data[-1]['beijing_time']}")

            # 计算时间跨度
            time_span = drops_data[-1]['gmt_time'] - drops_data[0]['gmt_time']
            print(f"\n总时间跨度: {time_span}")

    # 3. 分析TDMS文件
    tdms_file = analyze_tdms()

    print("\n" + "=" * 60)
    print("分析完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()

