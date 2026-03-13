# 通用 TDMS 数据提取脚本使用说明

## 概述
`extract_tdms_universal.py` 是一个通用脚本，可以对任何日期的 TDMS 文件进行相同的数据提取处理，无需修改代码。

## 脚本位置
```
d:\CZY\厄特沃什\extract_tdms_universal.py
```

## 使用方法

### 基本用法
```bash
python extract_tdms_universal.py <TDMS文件路径> <北京时间起始> <预期时长秒> <输出目录>
```

### 参数说明

| 参数 | 说明 | 示例 |
|------|------|------|
| `<TDMS文件路径>` | TDMS 文件的完整路径 | `D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms` |
| `<北京时间起始>` | 数据起始时间（北京时间），格式 `YYYY-MM-DD HH:MM:SS` | `2025-07-22 13:24:17` |
| `<预期时长秒>` | Drop 数据的时长（单位：秒） | `92176` |
| `<输出目录>` | 保存 CSV 和摘要报告的目录 | `D:\CZY\TDMS_extracted_data_20250722` |

## 实际例子

### 2025-07-22 数据
```bash
python d:\CZY\厄特沃什\extract_tdms_universal.py "D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms" "2025-07-22 13:24:17" 92176 "D:\CZY\TDMS_extracted_data_20250722"
```

### 2025-07-30 数据
```bash
python d:\CZY\厄特沃什\extract_tdms_universal.py "D:\CZY\2025_07_30_15_22_28\JY9516TestSystem_Diff_V3\Data\AvgData_20250730_152541.tdms" "2025-07-30 15:34:08" 138336 "D:\CZY\TDMS_extracted_data_20250730"
```

### 2025-08-06 数据
```bash
python d:\CZY\厄特沃什\extract_tdms_universal.py "D:\CZY\2025_08_06_15_40_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250806_154738.tdms" "2025-08-06 15:51:50" 120904 "D:\CZY\TDMS_extracted_data_20250806"
```

## 输出文件

每次运行会在指定的输出目录中生成：

1. **TDMS_extracted_CH123_YYYYMMDD.csv** - 提取的数据表
   - 包含 6 列：序号、UTC_时间、北京时间、CH1、CH2、CH3
   - 精度：保留 20 位有效数字

2. **extraction_summary_YYYYMMDD.txt** - 提取过程摘要
   - 包含 trigger 信号检测结果
   - 包含时长验证信息
   - 包含数据统计信息

## 工作流程

脚本自动执行以下步骤：

1. **读取 TDMS 文件** - 加载所有数据点
2. **检测 trigger 激发区间** - 找出所有 >2V 的点
3. **验证时长** - 对比激发时长与预期时长
4. **提取数据** - 从激发区间提取 CH1、CH2、CH3
5. **生成时间戳** - 为每个数据点生成 UTC 和北京时间
6. **保存文件** - 输出 CSV 和摘要报告

## 优势

- ✅ 无需修改代码，只改参数
- ✅ 自动处理所有重复步骤
- ✅ 清晰的进度显示
- ✅ 自动验证数据完整性
- ✅ 统一的输出格式
- ✅ 可复用性强

## 后续新数据提取

只需按照具体的日期、文件路径、起始时间和预期时长，修改命令中的参数即可。

例如要提取 2025-09-10 的数据（假设参数为：时长 150000 秒）：

```bash
python d:\CZY\厄特沃什\extract_tdms_universal.py "D:\CZY\2025_09_10_...\AvgData_20250910_....tdms" "2025-09-10 XX:XX:XX" 150000 "D:\CZY\TDMS_extracted_data_20250910"
```

---

**注意：** 
- 北京时间需要是正确的数据开始时间（来自 Drop001）
- 预期时长 需要是从 Drop001 到 Drop10000 的秒数
- TDMS 文件路径必须完整且正确
