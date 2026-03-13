
import os
import numpy as np
from nptdms import TdmsFile
from datetime import timedelta

# 第二个TDMS文件路径
TDMS_FILE_2 = r"D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250730_152541.tdms"
TDMS_FILE_1 = r"D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms"
OUTPUT_DIR = r"d:\CZY\厄特沃什"


def analyze_tdms(file_path, label=""):
    """分析TDMS文件"""
    print("=" * 70)
    print(f"分析TDMS文件{label}: {os.path.basename(file_path)}")
    print("=" * 70)

    if not os.path.exists(file_path):
        print(f"文件不存在: {file_path}")
        return

    with TdmsFile.open(file_path) as tdms_file:
        # 文件信息
        print(f"\n--- 文件信息 ---")
        print(f"文件路径: {file_path}")
        print(f"组数: {len(tdms_file.groups())}")

        for group in tdms_file.groups():
            group_name = group.name
            print(f"\n--- 组: {group_name} ---")
            print(f"  通道数: {len(group.channels())}")

            for channel in group.channels():
                channel_name = channel.name
                print(f"\n  通道: {channel_name}")
                print(f"    数据类型: {channel.dtype}")
                print(f"    长度: {len(channel):,}")
                print(f"    属性: {list(channel.properties.keys())}")

                if len(channel) > 0:
                    # 统计信息
                    data = channel[:]
                    print(f"    最小值: {np.min(data):.6f}")
                    print(f"    最大值: {np.max(data):.6f}")
                    print(f"    平均值: {np.mean(data):.6f}")
                    print(f"    前5个值: {data[:5]}")

                    # 时间信息
                    if 'wf_increment' in channel.properties:
                        dt = channel.properties['wf_increment']
                        duration = len(data) * dt
                        print(f"    采样间隔: {dt:.3f} 秒")
                        print(f"    总时长: {duration:.0f} 秒 ({duration/3600:.2f} 小时)")
                        if duration > 3600:
                            hours = int(duration // 3600)
                            minutes = int((duration % 3600) // 60)
                            seconds = duration % 60
                            print(f"    时长(小时:分钟:秒): {hours:02d}:{minutes:02d}:{seconds:.1f}")

    print("\n" + "=" * 70)
    print("分析完成!")
    print("=" * 70)


def compare_tdms_files():
    """对比两个TDMS文件"""
    print("=" * 70)
    print("对比两个TDMS文件")
    print("=" * 70)

    results = []

    for file_path in [TDMS_FILE_1, TDMS_FILE_2]:
        filename = os.path.basename(file_path)
        if not os.path.exists(file_path):
            print(f"{filename}: 文件不存在")
            continue

        with TdmsFile.open(file_path) as tdms_file:
            # 获取第一个组
            group = list(tdms_file.groups())[0]

            # 获取CH0通道
            ch0 = None
            for channel in group.channels():
                if channel.name == "CH0":
                    ch0 = channel
                    break

            if ch0 is not None:
                total_samples = len(ch0)
                duration = total_samples * 0.1
                min_ch0 = np.min(ch0)
                max_ch0 = np.max(ch0)
                count_ch0_trigger = np.sum(ch0[:] > 2.0)

                results.append({
                    'filename': filename,
                    'samples': total_samples,
                    'duration': duration,
                    'min_ch0': min_ch0,
                    'max_ch0': max_ch0,
                    'trigger_count': count_ch0_trigger
                })

    print(f"\n{'文件':<40} {'数据点数':>15} {'时长(小时)':>15} {'CH0(Min-Max)':<20} {'Trigger>2V':>12}")
    print("-" * 120)

    for r in results:
        print(f"{r['filename']:<40} {r['samples']:>15,} {r['duration']/3600:>15.2f} {r['min_ch0']:.4f}-{r['max_ch0']:.4f}  {r['trigger_count']:>12,}")

    print("\n" + "=" * 70)


def main():
    print("\n--- 第一个文件分析 ---")
    analyze_tdms(TDMS_FILE_1, " (旧)")

    print("\n--- 第二个文件分析 ---")
    analyze_tdms(TDMS_FILE_2, " (新)")

    print("\n--- 对比两个文件 ---")
    compare_tdms_files()


if __name__ == "__main__":
    main()

