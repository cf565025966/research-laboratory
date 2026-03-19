import csv
from collections import defaultdict
from datetime import datetime

def check_sampling_rate():
    # 打开CSV文件
    filename = "提取的数据_北京时间.csv"

    # 统计每个秒级时间戳的数据量
    second_counts = defaultdict(int)

    try:
        with open(filename, 'r', encoding='utf-8') as csv_file:
            csv_reader = csv.DictReader(csv_file)

            # 读取前200行数据
            for i, row in enumerate(csv_reader):
                if i >= 200:
                    break

                # 提取GMT时间列（用户要求的是13:24:17，这是GMT时间）
                gmt_time_str = row['时间(GMT)']

                try:
                    # 解析时间字符串，格式为 "2025-07-22 HH:MM:SS.mmm"
                    dt = datetime.strptime(gmt_time_str, "%Y-%m-%d %H:%M:%S.%f")

                    # 构建秒级时间戳（去除毫秒部分）
                    second_key = dt.strftime("%Y-%m-%d %H:%M:%S")

                    # 统计每个秒级时间戳的数据量
                    second_counts[second_key] += 1

                except ValueError as e:
                    print(f"解析时间时出错（第{i+1}行）: {e}")
                    continue

        # 输出统计结果
        print("=== 采样频率分析结果 ===")
        print(f"分析了前 {len(second_counts)} 个秒级时间段的 {sum(second_counts.values())} 条数据")
        print()

        # 检查每个秒级时间段的数据量是否为10条（10Hz采样）
        all_valid = True
        for time_str, count in sorted(second_counts.items()):
            # 只检查从13:24:17开始的时间（GMT时间）
            if "13:24:" not in time_str and "13:25:" not in time_str:
                continue

            print(f"{time_str} 数据量: {count}条")

            if count != 10:
                all_valid = False
                print("   [ERROR] 数据量不符合要求（应为10条）")

        print()

        if all_valid:
            print("[OK] 所有分析的秒级时间段都恰好有10条数据")
            print("确认采样频率为 10Hz")
        else:
            print("[ERROR] 发现不符合要求的秒级时间段")
            print("采样频率可能不是严格的10Hz")

        # 显示数据总量统计
        print()
        print("=== 详细统计 ===")
        print(f"秒级时间段总数: {len(second_counts)}")
        print(f"数据总数: {sum(second_counts.values())}")

    except FileNotFoundError:
        print(f"错误：未找到文件 '{filename}'")
    except Exception as e:
        print(f"错误：{e}")

if __name__ == "__main__":
    check_sampling_rate()
