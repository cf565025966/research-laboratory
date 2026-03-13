
import os
import numpy as np
from nptdms import TdmsFile
from datetime import datetime, timedelta

# 文件路径
TDMS_FILE = r"D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms"
SAMPLE_RATE = 10.0  # Hz
DT = 1.0 / SAMPLE_RATE  # 0.1秒

# 用户指定的Drop数据时间范围 (GMT)
DROP_START_GMT = datetime(2025, 7, 22, 13, 24, 17)
DROP_END_GMT = datetime(2025, 7, 23, 15, 0, 33)


def gmt_to_beijing(gmt_time):
    """将格林威治时间转换为北京时间(+8小时)"""
    return gmt_time + timedelta(hours=8)


def main():
    print("=" * 80)
    print("CH0 Trigger信号分析")
    print("=" * 80)

    # 读取TDMS文件
    print(f"\n正在读取TDMS文件: {TDMS_FILE}")

    with TdmsFile.open(TDMS_FILE) as tdms_file:
        group = tdms_file["AvgData"]
        ch0 = group["CH0"]
        ch1 = group["CH1"]
        ch2 = group["CH2"]
        ch3 = group["CH3"]

        total_samples = len(ch0)
        print(f"总数据点数: {total_samples}")
        print(f"总时长: {total_samples * DT:.2f} 秒 ({total_samples * DT / 3600:.2f} 小时)")

        # 分析CH0数据
        print(f"\n--- 1. 分析CH0 (Trigger信号) ---")
        ch0_data = ch0[:]
        print(f"CH0 数据类型: {ch0_data.dtype}")
        print(f"CH0 最小值: {np.min(ch0_data):.6f}")
        print(f"CH0 最大值: {np.max(ch0_data):.6f}")
        print(f"CH0 平均值: {np.mean(ch0_data):.6f}")

        # 统计CH0值分布
        print(f"\nCH0值的分布统计:")
        thresholds = [0, 0.1, 0.5, 1, 1.5, 2, 2.5, 3]
        for th in thresholds:
            count = np.sum(ch0_data > th)
            print(f"  > {th} V: {count} 个点")

        # 找出CH0大于2V的索引
        threshold = 2.0
        print(f"\n--- 2. 找出CH0 > {threshold} V 的索引 ---")
        trigger_indices = np.where(ch0_data > threshold)[0]

        if len(trigger_indices) == 0:
            print("没有找到CH0 > 2V的点!")
            print("尝试降低阈值...")
            threshold = 1.0
            trigger_indices = np.where(ch0_data > threshold)[0]
            print(f"使用阈值 {threshold}V，找到 {len(trigger_indices)} 个点")

        if len(trigger_indices) > 0:
            first_trigger_idx = trigger_indices[0]
            last_trigger_idx = trigger_indices[-1]

            print(f"\n第一个trigger索引: {first_trigger_idx}")
            print(f"最后一个trigger索引: {last_trigger_idx}")
            print(f"Trigger范围内的点数: {last_trigger_idx - first_trigger_idx + 1}")

            # 计算时间
            trigger_duration = (last_trigger_idx - first_trigger_idx) * DT
            print(f"Trigger信号时长: {trigger_duration:.2f} 秒 ({trigger_duration / 3600:.2f} 小时)")

            # 查看这两个索引处的CH0值
            print(f"\nCH0[{first_trigger_idx}] = {ch0_data[first_trigger_idx]:.6f} V")
            print(f"CH0[{last_trigger_idx}] = {ch0_data[last_trigger_idx]:.6f} V")

            # 查看trigger信号周围的数据
            print(f"\n--- 3. 查看第一个trigger附近的数据 ---")
            check_start = max(0, first_trigger_idx - 20)
            check_end = min(total_samples, first_trigger_idx + 20)
            print(f"索引范围: {check_start} - {check_end}")
            print(f"{'索引':>8} {'CH0':>12} {'CH1':>12} {'CH2':>12} {'CH3':>12}")
            print("-" * 60)
            for i in range(check_start, check_end):
                marker = " <-- TRIGGER" if i == first_trigger_idx else ""
                print(f"{i:8d} {ch0_data[i]:12.6f} {ch1[i]:12.6f} {ch2[i]:12.6f} {ch3[i]:12.6f}{marker}")

            print(f"\n--- 4. 查看最后一个trigger附近的数据 ---")
            check_start = max(0, last_trigger_idx - 20)
            check_end = min(total_samples, last_trigger_idx + 20)
            print(f"索引范围: {check_start} - {check_end}")
            print(f"{'索引':>8} {'CH0':>12} {'CH1':>12} {'CH2':>12} {'CH3':>12}")
            print("-" * 60)
            for i in range(check_start, check_end):
                marker = " <-- TRIGGER" if i == last_trigger_idx else ""
                print(f"{i:8d} {ch0_data[i]:12.6f} {ch1[i]:12.6f} {ch2[i]:12.6f} {ch3[i]:12.6f}{marker}")

            # 5. 与Drop数据的时间范围对比
            print(f"\n--- 5. 与Drop数据时间范围对比 ---")
            drop_duration = (DROP_END_GMT - DROP_START_GMT).total_seconds()
            print(f"Drop数据时长: {drop_duration:.2f} 秒")
            print(f"Trigger信号时长: {trigger_duration:.2f} 秒")
            print(f"差值: {abs(drop_duration - trigger_duration):.2f} 秒")
            print(f"比例: {trigger_duration / drop_duration:.6f}")

            print(f"\nDrop数据时间范围:")
            print(f"  GMT:  {DROP_START_GMT} - {DROP_END_GMT}")
            print(f"  北京时间: {gmt_to_beijing(DROP_START_GMT)} - {gmt_to_beijing(DROP_END_GMT)}")

            # 假设trigger第一个索引对应Drop开始时间，计算时间对应关系
            print(f"\n--- 6. 时间对应关系 ---")
            print(f"假设 Trigger[0] 对应 Drop开始时间 (GMT): {DROP_START_GMT}")

            # 计算第一个trigger索引对应的时间
            trigger_start_gmt = DROP_START_GMT
            trigger_end_gmt = trigger_start_gmt + timedelta(seconds=trigger_duration)

            print(f"Trigger范围对应的时间:")
            print(f"  GMT:  {trigger_start_gmt} - {trigger_end_gmt}")
            print(f"  北京时间: {gmt_to_beijing(trigger_start_gmt)} - {gmt_to_beijing(trigger_end_gmt)}")

            # 7. 查看trigger范围内的统计信息
            print(f"\n--- 7. Trigger范围内的统计信息 ---")
            trigger_ch0 = ch0_data[first_trigger_idx:last_trigger_idx+1]
            trigger_ch1 = ch1[first_trigger_idx:last_trigger_idx+1]
            trigger_ch2 = ch2[first_trigger_idx:last_trigger_idx+1]
            trigger_ch3 = ch3[first_trigger_idx:last_trigger_idx+1]

            print(f"CH0: 最小值={np.min(trigger_ch0):.6f}, 最大值={np.max(trigger_ch0):.6f}, 平均值={np.mean(trigger_ch0):.6f}")
            print(f"CH1: 最小值={np.min(trigger_ch1):.6f}, 最大值={np.max(trigger_ch1):.6f}, 平均值={np.mean(trigger_ch1):.6f}")
            print(f"CH2: 最小值={np.min(trigger_ch2):.6f}, 最大值={np.max(trigger_ch2):.6f}, 平均值={np.mean(trigger_ch2):.6f}")
            print(f"CH3: 最小值={np.min(trigger_ch3):.6f}, 最大值={np.max(trigger_ch3):.6f}, 平均值={np.mean(trigger_ch3):.6f}")

            print("\n" + "=" * 80)
            print("关键信息:")
            print(f"  第一个trigger索引: {first_trigger_idx}")
            print(f"  最后一个trigger索引: {last_trigger_idx}")
            print(f"  Trigger点数: {last_trigger_idx - first_trigger_idx + 1}")
            print(f"  Trigger时长: {trigger_duration:.2f} 秒")
            print("=" * 80)

            return first_trigger_idx, last_trigger_idx

    return None, None


if __name__ == "__main__":
    main()

