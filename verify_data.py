from nptdms import TdmsFile
import pandas as pd
import numpy as np

# 读取原始TDMS
tdms_path = r'D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms'
tdms = TdmsFile(tdms_path)
ch0 = np.array(tdms['AvgData']['CH0'].data)
ch1_tdms = np.array(tdms['AvgData']['CH1'].data)
ch2_tdms = np.array(tdms['AvgData']['CH2'].data)
ch3_tdms = np.array(tdms['AvgData']['CH3'].data)

trigger_indices = np.where(ch0 > 2.0)[0]
i_start = trigger_indices[0]

# 读取提取后的CSV
csv_path = r'D:\CZY\TDMS_extracted_data\TDMS_extracted_CH123_final.csv'
df = pd.read_csv(csv_path)

# 对比第一行数据
print('原始TDMS中第一个激发点（序号592）的数据：')
print(f'  CH1: {ch1_tdms[i_start]:.17g}')
print(f'  CH2: {ch2_tdms[i_start]:.17g}')
print(f'  CH3: {ch3_tdms[i_start]:.17g}')
print()
print('提取后CSV中第一行的数据：')
print(f'  CH1: {df.iloc[0]["CH1"]}')
print(f'  CH2: {df.iloc[0]["CH2"]}')
print(f'  CH3: {df.iloc[0]["CH3"]}')
print()
print('对比结果：')
print(f'  CH1相同？ {ch1_tdms[i_start] == df.iloc[0]["CH1"]}')
print(f'  CH2相同？ {ch2_tdms[i_start] == df.iloc[0]["CH2"]}')
print(f'  CH3相同？ {ch3_tdms[i_start] == df.iloc[0]["CH3"]}')
print()
print('数据差异（如果有）：')
print(f'  CH1差异: {abs(ch1_tdms[i_start] - df.iloc[0]["CH1"])}')
print(f'  CH2差异: {abs(ch2_tdms[i_start] - df.iloc[0]["CH2"])}')
print(f'  CH3差异: {abs(ch3_tdms[i_start] - df.iloc[0]["CH3"])}')
