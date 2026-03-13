from nptdms import TdmsFile

tdms_path = r'D:\CZY\2025_07_22_13_19_55\JY9516TestSystem_Diff_V3\Data\AvgData_20250722_132307.tdms'
tdms = TdmsFile(tdms_path)

print('=== 全局属性 ===')
for key, value in tdms.properties.items():
    print(f'{key}: {value}')

print('\n=== AvgData Group 属性 ===')
group = tdms['AvgData']
for key, value in group.properties.items():
    print(f'{key}: {value}')

print('\n=== CH0 信息 ===')
ch0 = tdms['AvgData']['CH0']
for key, value in ch0.properties.items():
    print(f'{key}: {value}')

total_samples = len(ch0.data)
duration_seconds = total_samples * ch0.properties['wf_increment']
print(f'\n数据点总数: {total_samples}')
print(f'总时长: {duration_seconds / 3600:.2f} 小时')
print(f'前10个数据: {ch0.data[:10]}')
