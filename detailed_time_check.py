import csv
from datetime import datetime

def detailed_time_check():
    filename = "提取的数据_北京时间.csv"

    print("=== 详细时间检查（前100行） ===")
    print()
    print("行号 | GMT时间                  | 秒级时间   | 毫秒部分")
    print("-----|--------------------------|------------|---------")

    second_groups = {}
    all_times = []

    try:
        with open(filename, 'r', encoding='utf-8') as csv_file:
            csv_reader = csv.DictReader(csv_file)

            for i, row in enumerate(csv_reader):
                if i >= 200:
                    break

                gmt_time_str = row['时间(GMT)']
                all_times.append(gmt_time_str)

                try:
                    dt = datetime.strptime(gmt_time_str, "%Y-%m-%d %H:%M:%S.%f")
                    second_key = dt.strftime("%H:%M:%S")
                    millis = dt.microsecond // 1000

                    # 打印前100行的详细信息
                    if i < 100:
                        print(f"{i:4d} | {gmt_time_str} | {second_key} | {millis:3d}ms")

                    # 分组统计
                    if second_key not in second_groups:
                        second_groups[second_key] = []
                    second_groups[second_key].append((i, millis))

                except ValueError as e:
                    print(f"解析时间时出错（第{i+1}行）: {e}")
                    continue

        print()
        print("=== 各秒级时间段详细统计 ===")
        print()
        print("秒级时间 | 数据量 | 毫秒分布")
        print("---------|--------|----------")

        for second_key in sorted(second_groups.keys()):
            times = second_groups[second_key]
            count = len(times)
            millis_list = [t[1] for t in times]

            # 检查是否从13:24开始
            if "13:24:" not in second_key and "13:25:" not in second_key:
                continue

            status = "OK" if count == 10 else "ERROR"
            print(f"{second_key} | {count:4d} | {sorted(millis_list)} {status if count !=10 else ''}")

        # 特别检查用户提到的时间段
        print()
        print("=== 特别检查用户提到的时间段 ===")
        target_seconds = ["13:24:17", "13:24:23", "13:24:24"]

        for target in target_seconds:
            if target in second_groups:
                times = second_groups[target]
                print(f"\n{target} (共{len(times)}条):")
                for idx, millis in times:
                    gmt_time = all_times[idx]
                    print(f"  行{idx}: {gmt_time} ({millis}ms)")

    except FileNotFoundError:
        print(f"错误：未找到文件 '{filename}'")
    except Exception as e:
        print(f"错误：{e}")

if __name__ == "__main__":
    detailed_time_check()
