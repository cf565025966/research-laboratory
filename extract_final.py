
import os
from datetime import datetime, timedelta
import numpy as np
from nptdms import TdmsFile
import csv

# 文件路径
TDMS_FILE = r"D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms"

# 输出文件路径
OUTPUT_DIR = r"d:\CZY\厄特沃什"
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "提取的数据_北京时间.csv")
OUTPUT_TXT = os.path.join(OUTPUT_DIR, "提取的数据_北京时间.txt")

# 用户指定的时间范围 (GMT)
START_TIME_GMT = datetime(2025, 7, 22, 13, 24, 17)   # Drop001时间
END_TIME_GMT = datetime(2025, 7, 23, 15, 0, 33)       # Drop10000时间

SAMPLE_RATE = 10.0  # Hz
DT = 1.0 / SAMPLE_RATE  # 采样间隔 0.1秒


def gmt_to_beijing(gmt_time):
    """将格林威治时间转换为北京时间(+8小时)"""
    return gmt_time + timedelta(hours=8)


def main():
    print("=" * 70)
    print("TDMS数据提取工具 - 北京时间")
    print("=" * 70)

    # 计算时间范围
    start_time_bj = gmt_to_beijing(START_TIME_GMT)
    end_time_bj = gmt_to_beijing(END_TIME_GMT)
    duration = END_TIME_GMT - START_TIME_GMT
    duration_sec = duration.total_seconds()

    print(f"\n提取时间范围:")
    print(f"  格林威治时间 (GMT): {START_TIME_GMT} - {END_TIME_GMT}")
    print(f"  北京时间 (GMT+8):  {start_time_bj} - {end_time_bj}")
    print(f"  时长: {duration} ({duration_sec:.2f} 秒)")

    # 计算数据点数量
    num_samples = int(duration_sec * SAMPLE_RATE) + 1
    print(f"\n数据点数量: {num_samples} (10 Hz 采样率)")

    # 读取TDMS文件
    print(f"\n正在读取TDMS文件: {TDMS_FILE}")

    if not os.path.exists(TDMS_FILE):
        print("错误: TDMS文件不存在!")
        return

    try:
        with TdmsFile.open(TDMS_FILE) as tdms_file:
            print("  文件已打开")

            group = tdms_file["AvgData"]
            print(f"  组名: {group.name}")

            # 获取所有通道
            all_channels = list(group.channels())
            print(f"  通道数: {len(all_channels)}")
            for ch in all_channels:
                print(f"    - {ch.name} (长度: {len(ch)})")

            # 获取所有通道数据
            channels = {}
            channel_names = ["CH0", "CH1", "CH2", "CH3"]

            for ch_name in channel_names:
                ch_found = None
                for ch in all_channels:
                    if ch.name == ch_name:
                        ch_found = ch
                        break

                if ch_found is not None:
                    channels[ch_name] = ch_found
                    print(f"  通道 {ch_name}: {len(channels[ch_name])} 个数据点")
                else:
                    print(f"警告: 通道 {ch_name} 不存在!")
                    return

            # 检查数据范围
            max_idx = len(channels["CH0"]) - 1
            end_idx = num_samples - 1

            if end_idx > max_idx:
                print(f"警告: 请求的结束索引 {end_idx} 超出最大索引 {max_idx}")
                print(f"将只提取到索引 {max_idx}")
                end_idx = max_idx
                num_samples = end_idx + 1

            print(f"\n提取索引范围: 0 - {end_idx} (共 {num_samples} 个数据点)")

            # 提取数据
            print("\n正在提取数据...")
            data = {}
            for ch_name, channel in channels.items():
                data[ch_name] = channel[0:end_idx+1]
                print(f"  通道 {ch_name}: 提取了 {len(data[ch_name])} 个数据点")

            # 生成时间序列
            print("\n正在生成时间序列...")
            time_gmt = []
            time_beijing = []
            current_time = START_TIME_GMT

            for i in range(num_samples):
                time_gmt.append(current_time)
                time_beijing.append(gmt_to_beijing(current_time))
                current_time += timedelta(seconds=DT)

            # 保存为CSV
            print(f"\n正在保存CSV文件: {OUTPUT_CSV}")
            with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8-sig') as csv_file:
                writer = csv.writer(csv_file)

                # 表头
                header = ["索引", "时间(GMT)", "时间(北京时间)", "CH0", "CH1", "CH2", "CH3"]
                writer.writerow(header)

                # 数据行
                for i in range(num_samples):
                    row = [
                        i,
                        time_gmt[i].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                        time_beijing[i].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                        data["CH0"][i],
                        data["CH1"][i],
                        data["CH2"][i],
                        data["CH3"][i]
                    ]
                    writer.writerow(row)

            # 保存为TXT
            print(f"正在保存TXT文件: {OUTPUT_TXT}")
            with open(OUTPUT_TXT, 'w', encoding='utf-8') as txt_file:
                txt_file.write("索引\t时间(GMT)\t时间(北京时间)\tCH0\tCH1\tCH2\tCH3\n")

                for i in range(num_samples):
                    line = (f"{i}\t"
                            f"{time_gmt[i].strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}\t"
                            f"{time_beijing[i].strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}\t"
                            f"{data['CH0'][i]}\t"
                            f"{data['CH1'][i]}\t"
                            f"{data['CH2'][i]}\t"
                            f"{data['CH3'][i]}\n")
                    txt_file.write(line)

            # 输出统计信息
            print("\n" + "=" * 70)
            print("提取完成!")
            print("=" * 70)
            print(f"\n统计信息:")
            print(f"  数据点数: {num_samples}")
            print(f"  时间范围:")
            print(f"    GMT:  {time_gmt[0]} - {time_gmt[-1]}")
            print(f"    北京时间: {time_beijing[0]} - {time_beijing[-1]}")

            for ch_name in channel_names:
                ch_data = data[ch_name]
                print(f"  {ch_name}:")
                print(f"    最小值: {np.min(ch_data):.6f}")
                print(f"    最大值: {np.max(ch_data):.6f}")
                print(f"    平均值: {np.mean(ch_data):.6f}")

            print(f"\n输出文件:")
            print(f"  CSV格式: {OUTPUT_CSV}")
            print(f"  TXT格式: {OUTPUT_TXT}")
            print("=" * 70)

    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

