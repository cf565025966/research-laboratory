
import os
from datetime import datetime, timedelta
import numpy as np
from nptdms import TdmsFile
import csv

# 文件路径
TDMS_FILE = r"D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms"
DROPS_FILE = r"D:\CZY\2025_07_22_13_19_55\2025_07_22_13_19_55.Drops.txt"

# 输出文件路径
OUTPUT_CSV = r"d:\CZY\厄特沃什\提取的数据.csv"
OUTPUT_TXT = r"d:\CZY\厄特沃什\提取的数据.txt"


def gmt_to_beijing(gmt_time):
    """将格林威治时间转换为北京时间(+8小时)"""
    return gmt_time + timedelta(hours=8)


def beijing_to_gmt(beijing_time):
    """将北京时间转换为格林威治时间(-8小时)"""
    return beijing_time - timedelta(hours=8)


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


def extract_data_from_tdms(start_time_gmt, end_time_gmt):
    """从TDMS文件中提取指定时间范围内的数据"""

    print(f"正在提取时间范围:")
    print(f"  格林威治时间: {start_time_gmt} - {end_time_gmt}")
    start_time_bj = gmt_to_beijing(start_time_gmt)
    end_time_bj = gmt_to_beijing(end_time_gmt)
    print(f"  北京时间: {start_time_bj} - {end_time_bj}")

    # 读取TDMS文件
    with TdmsFile.open(TDMS_FILE) as tdms_file:
        # 检查组是否存在
        if "AvgData" not in tdms_file.groups():
            print("未找到 AvgData 组")
            return None

        group = tdms_file["AvgData"]
        channels = {}
        for i in range(4):
            channel_name = f"CH{i}"
            if channel_name in group.channels():
                channels[channel_name] = group[channel_name]
            else:
                print(f"警告: 通道 {channel_name} 不存在")

        print(f"通道信息: {list(channels.keys())}")

        # 获取时间信息 (基于采样率和索引计算)
        sample_rate = 10.0  # Hz
        dt = 1.0 / sample_rate  # 采样间隔: 0.1秒

        # TDMS开始时间信息
        try:
            wf_start_time = group["CH0"].properties.get('wf_start_time', np.datetime64('1904-01-01T00:00:00.000000'))
            wf_start_offset = group["CH0"].properties.get('wf_start_offset', 0.0)
            print(f"TDMS文件起始时间: {wf_start_time}")
        except Exception as e:
            print(f"无法获取TDMS时间信息: {e}")

        # 数据索引范围计算
        print(f"\n=== 数据索引计算 ===")
        print(f"总数据点数: {len(channels['CH0'])}")
        total_seconds = len(channels['CH0']) * dt
        print(f"总时长: {total_seconds:.2f} 秒 ({total_seconds/3600:.2f} 小时)")

        # 确定提取范围
        # 这里我们需要确定TDMS文件相对于Drop文件的时间对应关系
        # 首先让我们读取Drop001和Drop10000的时间
        drops_data = read_drops_file()
        if drops_data:
            print(f"\n=== Drop数据时间 ===")
            print(f"Drop001 (GMT):  {drops_data[0]['gmt_time']}")
            print(f"Drop001 (北京时间): {drops_data[0]['beijing_time']}")

            last_drop = drops_data[-1]
            print(f"Drop10000 (GMT): {last_drop['gmt_time']}")
            print(f"Drop10000 (北京时间): {last_drop['beijing_time']}")

            print(f"\n时间跨度(GMT): {last_drop['gmt_time'] - drops_data[0]['gmt_time']}")
            print(f"时间跨度(北京时间): {last_drop['beijing_time'] - drops_data[0]['beijing_time']}")

            # 计算对应的数据索引
            tdms_duration = total_seconds
            drop_duration = (last_drop['gmt_time'] - drops_data[0]['gmt_time']).total_seconds()

            print(f"\n=== 时长对比 ===")
            print(f"TDMS时长: {tdms_duration:.2f} 秒")
            print(f"Drop时长: {drop_duration:.2f} 秒")
            print(f"比例: {tdms_duration / drop_duration:.2f}")

            # 确定提取范围: 使用用户提供的精确时间
            # 计算索引
            first_time = drops_data[0]['gmt_time']
            last_time = last_drop['gmt_time']

            # 这里我们假设TDMS的开始时间与Drop数据的开始时间一致
            # 首先计算起始偏移
            start_offset = (start_time_gmt - first_time).total_seconds()
            end_offset = (end_time_gmt - first_time).total_seconds()

            print(f"\n=== 时间偏移 ===")
            print(f"起始偏移: {start_offset:.2f} 秒")
            print(f"结束偏移: {end_offset:.2f} 秒")

            # 转换为索引
            start_index = int(start_offset * sample_rate)
            end_index = int(end_offset * sample_rate)

            print(f"\n=== 数据索引 ===")
            print(f"起始索引: {start_index}")
            print(f"结束索引: {end_index}")
            print(f"数据点数: {end_index - start_index + 1}")

            # 确保索引在合理范围内
            if start_index &lt; 0:
                print("警告: 起始索引小于0，将调整为0")
                start_index = 0
            if end_index &gt; len(channels['CH0']):
                print(f"警告: 结束索引大于最大索引 {len(channels['CH0'])}，将调整为最大值")
                end_index = len(channels['CH0']) - 1

            print(f"实际索引范围: {start_index} - {end_index}")
            actual_data_points = end_index - start_index + 1
            print(f"实际数据点数: {actual_data_points}")

            # 提取数据
            print("\n正在提取数据...")
            data = {}
            for ch_name, channel in channels.items():
                data[ch_name] = channel[start_index:end_index+1]

            # 生成时间数组
            time_data = []
            current_time = start_time_gmt
            for i in range(actual_data_points):
                time_data.append(current_time)
                current_time += timedelta(seconds=dt)

            return time_data, data

    return None


def save_to_csv(time_data, data):
    """保存数据到CSV文件"""
    print(f"\n正在保存到CSV文件: {OUTPUT_CSV}")
    with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)

        # 表头
        header = ["索引", "时间(GMT)", "时间(北京时间)", "CH0", "CH1", "CH2", "CH3"]
        writer.writerow(header)

        for i in range(len(time_data)):
            beijing_time = gmt_to_beijing(time_data[i])
            row = [
                i,
                time_data[i].strftime("%Y-%m-%d %H:%M:%S.%f"),
                beijing_time.strftime("%Y-%m-%d %H:%M:%S.%f"),
                data["CH0"][i],
                data["CH1"][i],
                data["CH2"][i],
                data["CH3"][i]
            ]
            writer.writerow(row)

    print(f"CSV文件已保存: {OUTPUT_CSV}")


def save_to_txt(time_data, data):
    """保存数据到文本文件"""
    print(f"\n正在保存到文本文件: {OUTPUT_TXT}")
    with open(OUTPUT_TXT, 'w', encoding='utf-8') as f:
        f.write("索引\t时间(GMT)\t时间(北京时间)\tCH0\tCH1\tCH2\tCH3\n")

        for i in range(len(time_data)):
            beijing_time = gmt_to_beijing(time_data[i])
            line = (f"{i}\t{time_data[i].strftime('%Y-%m-%d %H:%M:%S.%f')}"
                    f"\t{beijing_time.strftime('%Y-%m-%d %H:%M:%S.%f')}"
                    f"\t{data['CH0'][i]}\t{data['CH1'][i]}"
                    f"\t{data['CH2'][i]}\t{data['CH3'][i]}\n")
            f.write(line)

    print(f"文本文件已保存: {OUTPUT_TXT}")


def main():
    print("=" * 60)
    print("TDMS数据提取工具")
    print("=" * 60)

    # 用户提供的时间范围 (GMT)
    user_start_time_gmt = datetime(2025, 7, 22, 13, 24, 17)
    user_end_time_gmt = datetime(2025, 7, 23, 15, 0, 33)

    print(f"用户指定时间范围:")
    print(f"  格林威治时间: {user_start_time_gmt} - {user_end_time_gmt}")
    print(f"  北京时间: {gmt_to_beijing(user_start_time_gmt)} - {gmt_to_beijing(user_end_time_gmt)}")
    print(f"  时长: {user_end_time_gmt - user_start_time_gmt}")

    # 读取Drops文件信息
    drops_data = read_drops_file()
    if drops_data:
        print(f"\nDrops文件信息:")
        print(f"  记录数: {len(drops_data)}")
        print(f"  实际时间范围:")
        print(f"    GMT: {drops_data[0]['gmt_time']} - {drops_data[-1]['gmt_time']}")
        print(f"    北京时间: {drops_data[0]['beijing_time']} - {drops_data[-1]['beijing_time']}")

    # 提取数据
    result = extract_data_from_tdms(user_start_time_gmt, user_end_time_gmt)
    if result:
        time_data, data = result
        print(f"\n提取完成!")
        print(f"数据点数量: {len(time_data)}")

        # 保存数据
        save_to_csv(time_data, data)
        save_to_txt(time_data, data)

        print(f"\n成功保存到以下文件:")
        print(f"  CSV格式: {OUTPUT_CSV}")
        print(f"  文本格式: {OUTPUT_TXT}")
    else:
        print("\n提取数据失败!")

    print("\n" + "=" * 60)
    print("数据提取完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()

