function step1_extract_tdms_ch1()
% 步骤2：从 TDMS 的 AvgData 页面提取 CH0>2 区间对应的 CH1 数据，写入 CSV。
% - 交互选择 TDMS 文件（绝对路径）。
% - 交互输入起始时间（字符串），用于首行时间；后续每行按 0.1 秒递增（10 Hz）。
% - 读取 AvgData 组的 CH0、CH1；找到 CH0>2 的第一行到最后一行，截取对应 CH1。
% - 输出 CSV 带表头：第一列表头为用户输入的起始时间字符串，第二列表头为 CH1。
% - 输出文件默认保存到脚本所在目录，文件名 CH1_segment.csv。

outDir = fileparts(mfilename('fullpath'));
if isempty(outDir)
    outDir = pwd;
end
if ~isfolder(outDir)
    mkdir(outDir);
end

% 检查 tdmsread 是否可用
if exist('tdmsread', 'file') ~= 2
    error('当前 MATLAB 未找到 tdmsread 函数，请确认版本或安装支持 TDMS 的工具箱。');
end

% 1) 选择 TDMS 文件
[fileName, fileDir] = uigetfile({ '*.tdms', 'TDMS Files (*.tdms)'; '*.*', 'All Files' }, ...
    '选择 TDMS 文件（AvgData 页包含 CH0/CH1）');
if isequal(fileName, 0)
    error('未选择 TDMS 文件，流程终止。');
end
tdmsFile = fullfile(fileDir, fileName);
if ~isfile(tdmsFile)
    error('文件不存在: %s', tdmsFile);
end

% 2) 输入起始时间（字符串）
prompt = { '起始时间 (建议格式 yyyy-MM-dd_HH:mm:ss 或含毫秒 yyyy-MM-dd_HH:mm:ss.SSS):' };
answer = inputdlg(prompt, '输入起始时间', [1 70], {''});
if isempty(answer)
    error('未提供起始时间。');
end
startStr = strtrim(answer{1});
if isempty(startStr)
    error('起始时间不能为空。');
end

% 3) 读取含 CH0/CH1 的组（默认先尝试 AvgData，如不支持参数名则自动探测）
data = [];

% 优先尝试标准调用（R2023b+ 支持 ChannelGroupName/ChannelNames）。
try
    data = tdmsread(tdmsFile, 'ChannelGroupName', 'AvgData', 'ChannelNames', {'CH0','CH1'});
catch
    % 若失败，尝试自动探测含 CH0/CH1 的组名
    try
        info = tdmsinfo(tdmsFile);
        % info.ChannelList 是表/结构，字段 ChannelGroupName / ChannelName
        grp = '';
        if isfield(info,'ChannelList')
            cl = info.ChannelList;
            % 标准化为table处理
            if istable(cl)
                names = cl.ChannelName;
                groups = cl.ChannelGroupName;
            else
                names = {cl.ChannelName}';
                groups = {cl.ChannelGroupName}';
            end
            hasCH0 = strcmpi(names,'CH0');
            hasCH1 = strcmpi(names,'CH1');
            candidateGroups = intersect(unique(groups(hasCH0)), unique(groups(hasCH1)));
            if ~isempty(candidateGroups)
                grp = candidateGroups{1};
            end
        end
        if isempty(grp)
            error('未找到同时包含 CH0 和 CH1 的通道组。');
        end
        data = tdmsread(tdmsFile, 'ChannelGroupName', grp, 'ChannelNames', {'CH0','CH1'});
    catch ME
        error('读取 TDMS 失败：%s', ME.message);
    end
end

% tdmsread 可能返回 cell/timetable，多做容错
if iscell(data)
    data = data{1};
end
if istimetable(data)
    varNames = data.Properties.VariableNames;
    idx0 = find(strcmpi(varNames, 'CH0'), 1);
    idx1 = find(strcmpi(varNames, 'CH1'), 1);
    if isempty(idx0) || isempty(idx1)
        error('未找到 CH0 或 CH1 通道。');
    end
    ch0 = data.(varNames{idx0});
    ch1 = data.(varNames{idx1});
elseif istable(data)
    varNames = data.Properties.VariableNames;
    idx0 = find(strcmpi(varNames, 'CH0'), 1);
    idx1 = find(strcmpi(varNames, 'CH1'), 1);
    if isempty(idx0) || isempty(idx1)
        error('未找到 CH0 或 CH1 通道。');
    end
    ch0 = data.(varNames{idx0});
    ch1 = data.(varNames{idx1});
elseif isnumeric(data)
    if size(data,2) < 2
        error('数值矩阵列数不足，无法找到 CH0/CH1。');
    end
    ch0 = data(:,1);
    ch1 = data(:,2);
else
    error('不支持的数据类型：%s', class(data));
end

% 4) 找到 CH0 > 2 的区间（首末行）
idx = find(ch0 > 2);
if isempty(idx)
    error('在 CH0 中未找到大于 2 的数据，无法截取。');
end
startIdx = idx(1);
endIdx   = idx(end);
ch1_seg  = ch1(startIdx:endIdx);
N = numel(ch1_seg);

% 5) 生成时间序列（0.1 秒递增）
t0 = parse_user_time(startStr);
% 生成 N 个时间点，步长 0.1 秒
secStep = seconds(0.1);
timeVec = t0 + secStep * (0:N-1);
% 输出为字符串，保留毫秒（使用 datetime 格式：MM 月份，mm 分钟，ss 秒）
fmtTimeFine = 'yyyy-MM-dd_HH:mm:ss.SSS';
timeVec.Format = fmtTimeFine;
timeStr = string(timeVec);

% 6) 电压 -> 加速度 -> mGal
acc = ch1_seg * 9.8 / 40;   % 电压转加速度
mgal = acc * 1e5;           % 加速度(m/s^2) 转 mGal

% 7) 写出 10 Hz mGal CSV
outFile = fullfile(outDir, 'CH1_segment.csv');
fid = fopen(outFile, 'w');
if fid < 0
    error('无法写入文件: %s', outFile);
end
% 表头：第一列为时间，第二列为 mGal
fprintf(fid, 'time,mGal\n');
for i = 1:N
    fprintf(fid, '%s,%.15f\n', timeStr(i), mgal(i));
end
fclose(fid);

% 8) 调用 10 Hz 滤波（抗混叠→降采样1Hz→平滑→FIR低通）并绘图
addpath(fullfile(outDir, 'lvbo')); %#ok<*MCAP>
[t_ds, mgal_ds, mgal_filt] = FilterEotvos_10Hz(timeVec, mgal, outDir);

% 9) 写出 1 Hz 滤波结果
outFileFilt = fullfile(outDir, 'CH1_mgal_filtered_1Hz.csv');
fid = fopen(outFileFilt, 'w');
if fid < 0
    error('无法写入文件: %s', outFileFilt);
end
fprintf(fid, 'time,mGal_filtered\n');
for i = 1:numel(mgal_filt)
    fprintf(fid, '%s,%.15f\n', char(datetime(t_ds(i), 'Format', 'yyyy-MM-dd_HH:mm:ss.SSS')), mgal_filt(i));
end
fclose(fid);

fprintf('完成，第2步输出：\n  10Hz mGal: %s\n  1Hz 滤波: %s\n', outFile, outFileFilt);
fprintf('数据行数：%d（时间步长 0.1 秒）\n', N);

% 9) 将 Step2 所需的起止时间写入 lvbo 目录，供第二步自动填充
% 按实际最后一条样本时间（t0 + (N-1)*0.1s），再向后扩 4 分钟，手动向上取整到最近 1 秒（兼容旧版 MATLAB）
lastSampleTime = t0 + secStep * (N-1);
step2StartTime = t0 - minutes(3);
tEndRaw = lastSampleTime + minutes(4);
tEndFloor = dateshift(tEndRaw, 'start', 'second');
if tEndRaw > tEndFloor
    step2EndTime = tEndFloor + seconds(1);  % 手动上取整
else
    step2EndTime = tEndFloor;
end
lvboDir = fullfile(outDir, 'lvbo');
if ~isfolder(lvboDir)
    mkdir(lvboDir);
end
rangePath = fullfile(lvboDir, 'step2_time_range.txt');
fidRange = fopen(rangePath, 'w');
if fidRange >= 0
    fmtCache = 'yyyy-MM-dd_HH:mm:ss';
    fprintf(fidRange, '%s\n%s\n', char(datetime(step2StartTime, 'Format', fmtCache)), ...
        char(datetime(step2EndTime, 'Format', fmtCache)));
    fclose(fidRange);
    % 再次读取以验证格式正确，避免月/分混淆
    cached = fileread(rangePath);
    lines = regexp(strtrim(cached), '\n', 'split');
    try
        datetime(lines, 'InputFormat', fmtCache); %#ok<DTCH>
    catch
        error('step2_time_range.txt 写入后格式异常，请检查: %s', cached);
    end
    fprintf('Step2 时间范围已写入：%s ~ %s (目录: %s)\n', char(datetime(step2StartTime, 'Format', fmtCache)), ...
        char(datetime(step2EndTime, 'Format', fmtCache)), rangePath);
else
    warning('无法写入 Step2 时间范围：%s', rangePath);
end
end

function timeCol = parse_time_col(timeStr)
fmtList = { ...
    'yyyy-MM-dd_HH:mm:ss', ...
    'yyyy-MM-dd HH:mm:ss', ...
    'yyyy/MM/dd HH:mm:ss' ...
    };
lastErr = '';
for k = 1:numel(fmtList)
    try
        timeCol = datetime(timeStr, 'InputFormat', fmtList{k}, ...
            'TimeZone', '', 'Format', 'yyyy-MM-dd HH:mm:ss');
        return;
    catch ME
        lastErr = ME.message; %#ok<NASGU>
    end
end
error('时间列无法解析为 datetime，请检查时间格式是否为 yyyy-MM-dd_HH:mm:ss 或相近格式。');
end

function dt = parse_user_time(timeStr)
    fmtList = {
        'yyyy-MM-dd_HH:mm:ss.SSS',
        'yyyy-MM-dd_HH:mm:ss',
        'yyyy-MM-dd HH:mm:ss',
        'yyyy/MM/dd HH:mm:ss'
        };
    for k = 1:numel(fmtList)
        try
            dt = datetime(timeStr, 'InputFormat', fmtList{k}, 'TimeZone', '', 'Format', 'yyyy-MM-dd_HH:mm:ss');
            return;
        catch
            % try next format
        end
    end
    error('起始时间格式无法解析，请用 yyyy-MM-dd_HH:mm:ss 或带毫秒的格式。');
end

function clean_old_outputs(outDir)
% 删除常见的历史输出文件，确保每次只处理本次输入的数据。
patterns = { ...
    '20*.txt', '20*.dat', '20*.spl', '20*.eot', ...
    'line.lis', 'spl.lis', 'eot.lis', ...
    'Coordinate.XYZ', 'gps.lis', 'LineTable.csv', ...
    '原始测线信息表.txt', '测线信息表.txt', 'Archives.txt', ...
    '原始测线分布图.xyz', 'Line_GM.xyz', 'step2_time_range.txt' ...
    };
for i = 1:numel(patterns)
    files = dir(fullfile(outDir, patterns{i}));
    for k = 1:numel(files)
        if files(k).isdir
            continue;
        end
        target = fullfile(outDir, files(k).name);
        try
            delete(target);
        catch ME %#ok<NASGU>
            warning('无法删除旧文件: %s', target);
        end
    end
end
fprintf('已清理旧输出，目录: %s\n', outDir);
end
