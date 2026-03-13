
import os
import numpy as np
from nptdms import TdmsFile
from datetime import datetime, timedelta

# 文件路径
TDMS_FILE_1 = r"D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms"
TDMS_FILE_2 = r"D:\CZY\2025_07_30_15_22_28\JY9516TestSystem_Diff_V3\Data\AvgData_20250730_152541.tdms"
DROPS_FILE_2 = r"D:\CZY\2025_07_30_15_22_28\2025_07_30_15_22_28.Drops.txt"

OUTPUT_DIR = r"d:\CZY\厄特沃什"


def analyze_tdms(file_path, label=""):
    """分析单个TDMS文件"""
    result = {}
    if not os.path.exists(file_path):
        print(f"文件不存在: {file_path}")
        return None

    with TdmsFile.open(file_path) as tdms_file:
        # 获取第一个组
        group = list(tdms_file.groups())[0]

        # 获取CH0
        ch0 = None
        for channel in group.channels():
            if channel.name == "CH0":
                ch0 = channel
                break

        if ch0 is None:
            print("未找到CH0通道")
            return None

        # 统计信息
        data = ch0[:]
        result['filename'] = os.path.basename(file_path)
        result['samples'] = len(data)
        result['dt'] = ch0.properties.get('wf_increment', 0.1)
        result['duration'] = len(data) * result['dt']
        result['min_ch0'] = np.min(data)
        result['max_ch0'] = np.max(data)
        result['mean_ch0'] = np.mean(data)
        result['trigger_count'] = np.sum(data > 2.0)

        # 找出trigger范围
        trigger_indices = np.where(data > 2.0)[0]
        if len(trigger_indices) > 0:
            result['first_trigger'] = trigger_indices[0]
            result['last_trigger'] = trigger_indices[-1]
            result['trigger_samples'] = result['last_trigger'] - result['first_trigger'] + 1
            result['trigger_duration'] = result['trigger_samples'] * result['dt']
        else:
            result['first_trigger'] = None
            result['last_trigger'] = None
            result['trigger_samples'] = 0
            result['trigger_duration'] = 0

    return result


def read_drops_file(file_path):
    """读取Drops文件获取时间信息"""
    drops_info = {}
    if not os.path.exists(file_path):
        return None

    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            text = raw_data.decode('utf-8', errors='replace')
            lines = text.splitlines()

        drops_info['lines'] = len(lines)

        if len(lines) > 4:
            first_line = lines[3].strip()
            last_line = lines[-1].strip()

            if first_line:
                parts = first_line.split()
                if len(parts) >= 4:
                    try:
                        date_str = parts[1]
                        time_str = parts[2]
                        drops_info['first_time'] = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
                    except:
                        pass

            if last_line:
                parts = last_line.split()
                if len(parts) >= 4:
                    try:
                        date_str = parts[1]
                        time_str = parts[2]
                        drops_info['last_time'] = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
                    except:
                        pass

            if 'first_time' in drops_info and 'last_time' in drops_info:
                drops_info['duration'] = (drops_info['last_time'] - drops_info['first_time']).total_seconds()

    except Exception as e:
        print(f"读取Drops文件出错: {e}")

    return drops_info


def main():
    print("=" * 100)
    print("对比 07月22日 和 07月30日 的TDMS文件")
    print("=" * 100)

    # 分析两个TDMS文件
    print("\n--- 分析 07月22日 文件 ---")
    info1 = analyze_tdms(TDMS_FILE_1, "07月22日")

    print("\n--- 分析 07月30日 文件 ---")
    info2 = analyze_tdms(TDMS_FILE_2, "07月30日")

    print("\n--- 读取 07月30日 Drops文件 ---")
    drops_info2 = read_drops_file(DROPS_FILE_2)

    # 打印对比
    print("\n" + "=" * 100)
    print("对比结果")
    print("=" * 100)

    print(f"\n{'属性':<35} {'07月22日':<35} {'07月30日':<35}")
    print("-" * 100)

    if info1 and info2:
        print(f"{'文件名':<35} {info1['filename']:<35} {info2['filename']:<35}")
        print(f"{'总数据点数':<35} {info1['samples']:>15,}          {info2['samples']:>15,}")
        print(f"{'总时长 (秒)':<35} {info1['duration']:>15.2f}          {info2['duration']:>15.2f}")
        print(f"{'总时长 (小时)':<35} {info1['duration']/3600:>15.2f}          {info2['duration']/3600:>15.2f}")
        print(f"{'CH0 最小值':<35} {info1['min_ch0']:>15.6f}          {info2['min_ch0']:>15.6f}")
        print(f"{'CH0 最大值':<35} {info1['max_ch0']:>15.6f}          {info2['max_ch0']:>15.6f}")
        print(f"{'CH0 平均值':<35} {info1['mean_ch0']:>15.6f}          {info2['mean_ch0']:>15.6f}")
        print(f"{'Trigger>2V 点数':<35} {info1['trigger_count']:>15,}          {info2['trigger_count']:>15,}")

        if info1['first_trigger'] is not None:
            print(f"{'第一个Trigger索引':<35} {info1['first_trigger']:>15,}          {info2['first_trigger']:>15,}")
            print(f"{'最后一个Trigger索引':<35} {info1['last_trigger']:>15,}          {info2['last_trigger']:>15,}")
            print(f"{'Trigger范围内点数':<35} {info1['trigger_samples']:>15,}          {info2['trigger_samples']:>15,}")
            print(f"{'Trigger时长 (秒)':<35} {info1['trigger_duration']:>15.2f}          {info2['trigger_duration']:>15.2f}")
            print(f"{'Trigger时长 (小时)':<35} {info1['trigger_duration']/3600:>15.2f}          {info2['trigger_duration']/3600:>15.2f}")

    # Drops信息
    if drops_info2:
        print("\n" + "=" * 100)
        print("07月30日 Drops文件信息")
        print("=" * 100)
        print(f"总行数: {drops_info2.get('lines', 'N/A')}")
        if 'first_time' in drops_info2:
            print(f"第一个时间: {drops_info2['first_time']} (GMT)")
        if 'last_time' in drops_info2:
            print(f"最后一个时间: {drops_info2['last_time']} (GMT)")
        if 'duration' in drops_info2:
            print(f"时长: {drops_info2['duration']:.2f} 秒 ({drops_info2['duration']/3600:.2f} 小时)")

    print("\n" + "=" * 100)
    print("结论")
    print("=" * 100)

    if info1 and info2:
        ratio = info2['trigger_duration'] / info1['trigger_duration'] if info1['trigger_duration'] > 0 else 0
        print(f"\n07月30日的数据量是07月22日的 {ratio*100:.1f}%")

        if ratio < 0.5:
            print("\n【原因】07月30日的测量时间比07月22日短很多！")
            print("可能的原因:")
            print("  1. 07月30日只进行了较短时间的测量")
            print("  2. 测量过程可能被中断或提前结束")
            print("  3. 这是正常的 - 不同日期的测量时长可以不同")

    print("\n" + "=" * 100)


if __name__ == "__main__":
    main()

