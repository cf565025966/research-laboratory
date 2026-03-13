
import os
import numpy as np
from nptdms import TdmsFile
from datetime import datetime, timedelta
import csv

# 文件路径
TDMS_FILE = r"D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms"
OUTPUT_DIR = r"d:\CZY\厄特沃什"
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "提取的数据_Trigger校正_北京时间.csv")
OUTPUT_TXT = os.path.join(OUTPUT_DIR, "提取的数据_Trigger校正_北京时间.txt")

# Trigger索引（从分析中得到）
FIRST_TRIGGER_IDX = 592
LAST_TRIGGER_IDX = 922531

# Drop数据的时间范围 (GMT) - 对应Trigger第一个索引
DROP_START_GMT = datetime(2025, 7, 22, 13, 24, 17)

SAMPLE_RATE = 10.0  # Hz
DT = 1.0 / SAMPLE_RATE  # 0.1秒


def gmt_to_beijing(gmt_time):
    """将格林威治时间转换为北京时间(+8小时)"""
    return gmt_time + timedelta(hours=8)


def main():
    print("=" * 80)
    print("使用Trigger信号提取数据 - 北京时间")
    print("=" * 80)

    # 读取TDMS文件
    print(f"\n正在读取TDMS文件: {TDMS_FILE}")

    with TdmsFile.open(TDMS_FILE) as tdms_file:
        group = tdms_file["AvgData"]

        # 获取所有通道
        channels = {}
        for ch_name in ["CH0", "CH1", "CH2", "CH3"]:
            channels[ch_name] = group[ch_name]

        # 计算提取范围
        num_samples = LAST_TRIGGER_IDX - FIRST_TRIGGER_IDX + 1
        print(f"\n提取参数:")
        print(f"  第一个Trigger索引: {FIRST_TRIGGER_IDX}")
        print(f"  最后一个Trigger索引: {LAST_TRIGGER_IDX}")
        print(f"  数据点数量: {num_samples}")

        trigger_duration = (LAST_TRIGGER_IDX - FIRST_TRIGGER_IDX) * DT
        print(f"  时间长度: {trigger_duration:.2f} 秒 ({trigger_duration / 3600:.2f} 小时)")

        # 计算时间序列
        print(f"\n时间对应关系:")
        print(f"  索引 {FIRST_TRIGGER_IDX} 对应 GMT: {DROP_START_GMT}")
        print(f"  索引 {FIRST_TRIGGER_IDX} 对应 北京时间: {gmt_to_beijing(DROP_START_GMT)}")

        # 生成时间数组
        time_gmt = []
        time_beijing = []
        current_gmt = DROP_START_GMT

        for i in range(num_samples):
            time_gmt.append(current_gmt)
            time_beijing.append(gmt_to_beijing(current_gmt))
            current_gmt += timedelta(seconds=DT)

        print(f"\n时间范围:")
        print(f"  GMT:  {time_gmt[0]} - {time_gmt[-1]}")
        print(f"  北京时间: {time_beijing[0]} - {time_beijing[-1]}")

        # 提取数据
        print(f"\n正在提取数据...")
        data = {}
        for ch_name, channel in channels.items():
            data[ch_name] = channel[FIRST_TRIGGER_IDX:LAST_TRIGGER_IDX+1]
            print(f"  {ch_name}: 提取了 {len(data[ch_name])} 个数据点")

        # 统计信息
        print(f"\n--- 数据统计 ---")
        for ch_name in ["CH0", "CH1", "CH2", "CH3"]:
            ch_data = data[ch_name]
            print(f"{ch_name}:")
            print(f"  最小值: {np.min(ch_data):.6f}")
            print(f"  最大值: {np.max(ch_data):.6f}")
            print(f"  平均值: {np.mean(ch_data):.6f}")

        # 保存为CSV
        print(f"\n正在保存CSV文件: {OUTPUT_CSV}")
        with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8-sig') as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(["TDMS索引", "时间(GMT)", "时间(北京时间)", "CH0", "CH1", "CH2", "CH3"])

            for i in range(num_samples):
                tdms_idx = FIRST_TRIGGER_IDX + i
                row = [
                    tdms_idx,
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
            txt_file.write("TDMS索引\t时间(GMT)\t时间(北京时间)\tCH0\tCH1\tCH2\tCH3\n")

            for i in range(num_samples):
                tdms_idx = FIRST_TRIGGER_IDX + i
                line = (f"{tdms_idx}\t"
                        f"{time_gmt[i].strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}\t"
                        f"{time_beijing[i].strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}\t"
                        f"{data['CH0'][i]}\t"
                        f"{data['CH1'][i]}\t"
                        f"{data['CH2'][i]}\t"
                        f"{data['CH3'][i]}\n")
                txt_file.write(line)

        print("\n" + "=" * 80)
        print("提取完成!")
        print("=" * 80)
        print(f"\n输出文件:")
        print(f"  CSV格式: {OUTPUT_CSV}")
        print(f"  TXT格式: {OUTPUT_TXT}")
        print(f"\n数据范围:")
        print(f"  TDMS索引: {FIRST_TRIGGER_IDX} - {LAST_TRIGGER_IDX}")
        print(f"  数据点: {num_samples}")
        print(f"  时间(GMT): {time_gmt[0]} - {time_gmt[-1]}")
        print(f"  北京时间: {time_beijing[0]} - {time_beijing[-1]}")
        print("=" * 80)


if __name__ == "__main__":
    main()

