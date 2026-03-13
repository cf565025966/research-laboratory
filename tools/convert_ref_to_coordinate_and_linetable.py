#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
========================================================================
        GPS参考数据转换脚本 (Convert ref1s CSV to Coordinate.XYZ)
========================================================================
功能：
    将ref1s GPS参考数据CSV文件转换为Coordinate.XYZ和LineTable格式文件
    用于MATLAB厄特沃什测线分割和计算流程

输入文件：
    - ref1s CSV格式: D:\\CZY\\ref1s\\ref1s_2025-07-22_13-16-40_1.csv
    - 数据列结构：
      * col5 (index 5): 纬度（Latitude，单位：度）
      * col6 (index 6): 经度（Longitude，单位：度）
      * col16 (index 16): 日期（Date，格式：YYYYMDD，例如2025722表示2025-7-22）
      * col17 (index 17): 时间（Time，格式：HHMMSS或HHMM）

输出文件（保存到 d:\\CZY\\厄特沃什\\1测线分割\\）：
    - Coordinate.XYZ: 格式为 [Y M D h m s lon lat]（8列，空格分隔）
      * 用于MATLAB autosplit.m读取
      * 仅包含Drop测量时间范围内的数据（2025-07-22 13:24:17 ~ 2025-07-23 15:00:33）
    - LineTable.csv: 测线信息表（CSV格式）
      * 列：[Name, startYear, startMonth, startDay, startHour, startMinute, endYear, endMonth, endDay, endHour, endMinute]
    - LineTable.xlsx: LineTable的Excel格式（如果pandas可用）

时间转换：
    - ref1s数据已在北京时间（UTC+8）
    - Drop测量原始时间为GMT（UTC+0），需要+8小时转换为北京时间
    - 本脚本内的时间范围已是北京时间

数据处理步骤：
    1. 读取ref1s CSV文件
    2. 解析日期和时间（处理HHMMSS和HHMM两种格式）
    3. 处理HH>=24的情况（表示次日的时间）
    4. 提取纬度和经度
    5. 按Drop时间范围过滤数据
    6. 生成Coordinate.XYZ文件
    7. 生成LineTable.csv/xlsx文件

关键发现：
    - ref1s CSV时间列（col17）有两种格式：
      * 6位格式（HHMMSS）：标准时分秒格式，如235959（23:59:59）
      * 4位格式（HHMM）：小时分钟格式，如2400、800等
    - HH>=24时表示次日时间：
      * 2400 = 下一天 00:00
      * 315959 = 下一天 07:59:59（31:59:59在一天内超过24小时）
========================================================================
"""
import csv
import os
import sys
from datetime import datetime

# ========================================================================
# 配置参数 (Configuration Parameters)
# ========================================================================

# 输入文件路径
REF_CSV = r"D:\CZY\ref1s\ref1s_2025-07-22_13-16-40_1.csv"  # ref1s参考GPS数据
PRJ_TXT = r"D:\CZY\2025_07_22_13_19_55\2025_07_22_13_19_55.Prj.txt"  # 项目文件（预留，暂未使用）

# 输出目录和文件路径
OUT_DIR = r"D:\CZY\厄特沃什\1测线分割"  # 输出目录
COORD_OUT = os.path.join(OUT_DIR, 'Coordinate.XYZ')  # 输出坐标文件
LINETABLE_OUT_XLSX = os.path.join(OUT_DIR, 'LineTable.xlsx')  # Excel格式输出
LINETABLE_OUT_XLS = os.path.join(OUT_DIR, 'LineTable.xls')  # XLS格式输出
LINETABLE_OUT_CSV = os.path.join(OUT_DIR, 'LineTable.csv')  # CSV格式输出

# Drop数据的时间范围（北京时间UTC+8）
# 这是GPS测量的实际开始和结束时间
# Drop001.dat 开始时间: 2025-07-22 05:24:17 GMT → 13:24:17 北京时间(+8h)
# Drop10000.dat 结束时间: 2025-07-23 07:00:33 GMT → 15:00:33 北京时间(+8h)
DROP_START_TIME = datetime(2025, 7, 22, 13, 24, 17)  # 北京时间开始时间
DROP_END_TIME = datetime(2025, 7, 23, 15, 0, 33)  # 北京时间结束时间

# ========================================================================
# 辅助函数 (Helper Functions)
# ========================================================================

def parse_row_datetime(cols):
    """
    从CSV行数据中解析日期和时间
    
    参数：
        cols (list): CSV行的所有列数据
    
    返回值：
        datetime: 解析后的日期时间对象，或None（解析失败）
    
    数据格式（ref1s CSV）：
        col16 (index 16): 日期，格式YYYYMMD或YYYYMMDD
                          例如：2025722 = 2025年7月22日
        col17 (index 17): 时间，格式HHMMSS(6位)或HHMM(4位)
                          例如：235959 = 23:59:59（6位）
                                2400 = 00:00(次日)（4位）
                                800 = 08:00（4位）
    
    时间处理规则：
        - HH < 24: 同一天的标准时间
        - HH >= 24: 表示次日的时间
                    例如2400表示第二天的00:00
                    例如315959表示第二天的07:59:59（31:59:59-24:00:00）
    
    采样频率：
        ref1s CSV采样频率为4Hz（每秒4个数据点）
        时间间隔为0.25秒
    """
    try:
        # 提取col16（日期）和col17（时间），注意Python列表从0开始索引
        date_str = cols[16].strip() if len(cols) > 16 else ""
        time_str = cols[17].strip() if len(cols) > 17 else ""
        
        # 验证时间字符串必须为纯数字
        if not date_str or not time_str or not time_str.isdigit():
            return None
        
        # ====== 日期解析 ======
        # 支持两种格式：
        # 1. 7位格式 YYYYMMD (例如：2025722 = 2025年7月22日)
        # 2. 8位格式 YYYYMMDD (例如：20250722)
        if len(date_str) == 7 and date_str.isdigit():
            # YYYYMMD 格式
            y = int(date_str[0:4])  # 年份（4位）
            m = int(date_str[4])     # 月份（1位）
            d = int(date_str[5:7])   # 日期（2位）
        elif len(date_str) == 8 and date_str.isdigit():
            # YYYYMMDD 格式
            y = int(date_str[0:4])   # 年份（4位）
            m = int(date_str[4:6])   # 月份（2位）
            d = int(date_str[6:8])   # 日期（2位）
        else:
            # 无法识别的日期格式
            return None
        
        # ====== 时间解析 ======
        # 支持两种格式：
        # 1. 6位格式 HHMMSS (标准时分秒)
        # 2. 4位格式 HHMM (仅小时和分钟)
        if len(time_str) == 6:
            # HHMMSS 格式（标准时分秒）
            h = int(time_str[0:2])   # 小时（2位）
            mm = int(time_str[2:4])  # 分钟（2位）
            s = int(time_str[4:6])   # 秒（2位）
        elif len(time_str) == 4:
            # HHMM 格式（仅小时和分钟，秒为0）
            h = int(time_str[0:2])   # 小时（2位）
            mm = int(time_str[2:4])  # 分钟（2位）
            s = 0                    # 秒数设为0
        else:
            # 无法识别的时间格式
            return None
        
        # ====== 处理HH>=24的情况（次日时间） ======
        day_offset = 0  # 天数偏移（0=当天，1=次日）
        if h >= 24:
            # 当小时数>=24时，表示次日的时间
            # 例如2400表示次日的00:00，315959表示次日的07:59:59
            day_offset = 1  # 标记需要加1天
            h = h - 24     # 调整小时（例如24->0，31->7）
        
        # ====== 范围验证 ======
        # 验证所有时间分量是否在合理范围内
        if not (1 <= m <= 12 and 1 <= d <= 31 and 0 <= h <= 23 and 0 <= mm <= 59 and 0 <= s <= 59):
            return None
        
        # ====== 创建datetime对象 ======
        # 使用Python datetime模块创建日期时间对象
        dt = datetime(y, m, d, h, mm, s)
        
        # ====== 应用天数偏移 ======
        # 如果需要加天数（HH>=24的情况），使用timedelta加法
        if day_offset > 0:
            from datetime import timedelta
            dt = dt + timedelta(days=day_offset)
        
        return dt
    except (IndexError, ValueError, TypeError):
        # 捕获所有可能的异常（列索引超出、数值转换失败、类型错误等）
        return None


def read_ref_csv(path):
    """
    读取ref1s参考GPS数据CSV文件
    
    参数：
        path (str): CSV文件的完整路径
    
    返回值：
        list: 包含所有行数据的列表，每行是一个字典：
              {'cols': 原始列列表, 'lat': 纬度, 'lon': 经度, 'dt': 日期时间}
    
    处理流程：
        1. 逐行读取CSV文件
        2. 解析纬度(col5)和经度(col6)
        3. 解析日期和时间
        4. 验证坐标范围
        5. 返回包含所有数据的列表
    
    编码：
        使用UTF-8编码读取，并忽略无法解码的字符
    """
    rows = []
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            # 移除行尾的换行符
            line = line.strip('\n')
            if not line:
                continue  # 跳过空行
            
            # 使用Python的csv模块解析CSV行
            # 这可以正确处理带引号的字段和嵌入的逗号
            cols = list(csv.reader([line]))[0]
            
            # ====== 提取纬度和经度 ======
            # ref1s CSV格式：
            # col5 (index 5) = 纬度（Latitude，单位：度）
            # col6 (index 6) = 经度（Longitude，单位：度）
            lat = None
            lon = None
            try:
                lat = float(cols[5])  # 提取纬度
                lon = float(cols[6])  # 提取经度
                
                # 验证坐标在合理范围内
                # 纬度范围：-90 ~ 90度
                # 经度范围：-180 ~ 180度
                if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    lat = None
                    lon = None
            except (IndexError, ValueError):
                # 捕获异常：列索引超出或数值转换失败
                pass
            
            # 使用parse_row_datetime函数解析日期时间
            dt = parse_row_datetime(cols)
            
            # 将当前行的所有数据添加到rows列表
            rows.append({
                'cols': cols,      # 原始CSV列数据（备用）
                'lat': lat,        # 纬度
                'lon': lon,        # 经度
                'dt': dt           # 日期时间
            })
    
    return rows


def write_coordinate_xyz(rows, outpath):
    """
    将解析后的GPS数据写入Coordinate.XYZ文件
    
    参数：
        rows (list): 从read_ref_csv返回的行数据列表
        outpath (str): 输出文件的完整路径
    
    输出文件格式：
        Y M D h m s lon lat
        即：年 月 日 时 分 秒 经度 纬度（8列，空格分隔）
    
    时间范围过滤：
        只写入Drop测量时间范围内的数据
        起始时间：2025-07-22 13:24:17（北京时间）
        终止时间：2025-07-23 15:00:33（北京时间）
    
    坐标精度：
        经度和纬度均输出6位小数精度（约11厘米精度）
    
    选择标准：
        仅包含以下条件全部满足的记录：
        1. 日期时间已成功解析（dt not None）
        2. 纬度已成功提取且在有效范围内（lat not None）
        3. 经度已成功提取且在有效范围内（lon not None）
        4. 时间在Drop测量范围内（DROP_START_TIME <= dt <= DROP_END_TIME）
    """
    with open(outpath, 'w', encoding='utf-8') as f:
        for r in rows:
            # 提取当前行的数据
            dt = r['dt']
            lat = r['lat']
            lon = r['lon']
            
            # 跳过不完整的数据（任何必要字段为None）
            if dt is None or lat is None or lon is None:
                continue
            
            # 仅写入Drop时间范围内的数据
            # 这确保了Coordinate.XYZ文件的时间覆盖与GPS测量的实际时间范围相符
            if not (DROP_START_TIME <= dt <= DROP_END_TIME):
                continue
            
            # 写入一行数据：行格式为 "Y M D h m s lon lat"
            f.write(f"{dt.year} {dt.month} {dt.day} {dt.hour} {dt.minute} {dt.second} {lon:.6f} {lat:.6f}\n")


def build_linetable(rows, out_xlsx, out_csv):
    """
    生成LineTable测线信息表
    
    参数：
        rows (list): 从read_ref_csv返回的行数据列表（用于对齐）
        out_xlsx (str): 输出XLSX文件的路径
        out_csv (str): 输出CSV文件的路径
    
    LineTable格式：
        11列，分别为：Name, sY, sM, sD, sH, sMin, eY, eM, eD, eH, eMin
        其中：
        - Name: 测线名称（根据开始日期生成，格式YYYY_MM_DD）
        - sY, sM, sD, sH, sMin: 测线开始时间（年月日时分）
        - eY, eM, eD, eH, eMin: 测线结束时间（年月日时分）
    
    时间范围：
        使用DROP_START_TIME和DROP_END_TIME作为测线的开始和结束时间
        这确保了与Coordinate.XYZ文件的时间范围一致
    
    输出文件格式：
        - CSV: 标准逗号分隔值格式，可用于MATLAB readcell函数
        - XLSX: Excel格式（如果pandas库可用）
        - XLS: XLS格式（预留，暂未使用）
    
    MATLAB兼容性：
        生成的LineTable.csv可直接用于MATLAB autosplit.m和GPS2Etvos.m脚本
    """
    # ====== 获取测线时间范围 ======
    start = DROP_START_TIME  # 测线开始时间
    end = DROP_END_TIME      # 测线结束时间
    
    # ====== 生成测线名称 ======
    # 格式：YYYY_MM_DD（基于开始日期）
    # 例如：2025_07_22
    linename = f"{start.year}_{start.month:02d}_{start.day:02d}"
    
    # ====== 构造CSV行数据 ======
    # 顺序：[Name, 开始年月日时分, 结束年月日时分]
    csv_row = [
        linename,           # 列1: 测线名称
        start.year,         # 列2: 开始年（sY）
        start.month,        # 列3: 开始月（sM）
        start.day,          # 列4: 开始日（sD）
        start.hour,         # 列5: 开始时（sH）
        start.minute,       # 列6: 开始分（sMin）
        end.year,           # 列7: 结束年（eY）
        end.month,          # 列8: 结束月（eM）
        end.day,            # 列9: 结束日（eD）
        end.hour,           # 列10: 结束时（eH）
        end.minute          # 列11: 结束分（eMin）
    ]
    
    # ====== 写入CSV文件 ======
    # CSV格式可被MATLAB的readcell函数正确读取
    import csv as csv_module
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv_module.writer(f)
        w.writerow(csv_row)  # 写入一行数据（CSV无列标题）
    
    # ====== 写入XLSX文件（如果pandas可用） ======
    # 尝试使用pandas库生成Excel格式文件
    # 如果pandas不可用，会被捕获并输出警告信息
    try:
        import pandas as pd
        # 创建DataFrame，指定列名
        df = pd.DataFrame(
            [[linename, start.year, start.month, start.day, start.hour, start.minute,
              end.year, end.month, end.day, end.hour, end.minute]],
            columns=['Name','sY','sM','sD','sH','sMin','eY','eM','eD','eH','eMin']
        )
        # 将DataFrame写入XLSX文件（不包含行索引）
        df.to_excel(out_xlsx, index=False)
        print('Wrote', out_xlsx)
    except Exception as e:
        # pandas不可用或Excel写入失败，使用CSV作为备选方案
        print('pandas not available or excel write failed, wrote CSV fallback:', out_csv)


def main():
    """
    主函数：协调整个数据转换流程
    
    执行步骤：
        1. 确定输入CSV文件路径（可从命令行参数或使用默认值）
        2. 创建输出目录（如果不存在）
        3. 读取ref1s CSV文件的所有行数据
        4. 生成Coordinate.XYZ文件
        5. 生成LineTable.csv和LineTable.xlsx文件
        6. 输出完成信息
    
    命令行用法：
        python convert_ref_to_coordinate_and_linetable.py [输入CSV文件路径]
        如果不指定文件路径，使用REF_CSV常量中的默认值
    """
    # ====== 获取输入文件路径 ======
    # 如果命令行提供了参数，使用该参数；否则使用默认的REF_CSV值
    ref = REF_CSV if len(sys.argv) < 2 else sys.argv[1]
    out_dir = OUT_DIR
    
    # ====== 创建输出目录 ======
    # 使用os.makedirs创建不存在的目录
    if not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    
    # ====== 读取ref1s CSV文件 ======
    # 返回所有行数据的列表
    rows = read_ref_csv(ref)
    if not rows:
        print('No rows found in', ref)
        return
    
    # ====== 生成Coordinate.XYZ文件 ======
    # 包含所有时间范围内的GPS点数据
    write_coordinate_xyz(rows, COORD_OUT)
    print('Wrote Coordinate.XYZ ->', COORD_OUT)
    
    # ====== 生成LineTable文件 ======
    # 包含测线的时间范围和名称信息
    build_linetable(rows, LINETABLE_OUT_XLSX, LINETABLE_OUT_CSV)
    
    # ====== 输出完成信息 ======
    print('Done. Review files and run MATLAB pipeline.')


# ========================================================================
# 脚本入口 (Script Entry Point)
# ========================================================================
if __name__ == '__main__':
    """
    检查是否作为主程序运行（而不是被导入为模块）
    如果是主程序，执行main()函数
    """
    main()
