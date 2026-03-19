function step1_extract_nav1s_coordinates()
% 步骤1：提取时间范围内的经纬度，并触发后续全部厄特沃什流程。
% - 交互选择输入 CSV（绝对路径）。
% - 交互输入起止时间：yyyy-MM-dd_HH:mm:ss。
% - 读取第35列时间、第6列经度、第5列纬度，筛选时间范围内的数据。
% - 写出 Coordinate.XYZ（年 月 日 时 分 秒 经度 纬度）、gps.lis、LineTable.csv。
% - 自动串行调用 autosplit / Check_GPS_Line / Check_Process_GPS_Line / GPS2Etvos / FilterEotvos，最终得到 .eot 与图表。

outDir = 'D:\CZY\厄特沃什\Test_nav1s_tdms_conver_csv\lvbo';
% 检查输出目录存在并加入搜索路径（后续脚本调用需要）。
if ~isfolder(outDir)
    error('输出目录不存在: %s', outDir);
end
addpath(outDir); % 让后续脚本可见

% 尝试从 Step1 生成的时间范围文件读取默认值
timeRangePath = fullfile(outDir, 'step2_time_range.txt');
startDefault = '';
endDefault = '';
if isfile(timeRangePath)
    fidRange = fopen(timeRangePath, 'r');
    if fidRange >= 0
        lines = textscan(fidRange, '%s', 2, 'Delimiter', '\n');
        fclose(fidRange);
        cached = lines{1};
        if numel(cached) >= 1
            startDefault = strtrim(cached{1});
        end
        if numel(cached) >= 2
            endDefault = strtrim(cached{2});
        end
        if ~isempty(startDefault)
            fprintf('Step1 预设 Step2 起止时间：%s ～ %s\n', startDefault, endDefault);
        end
    end
end

% 清理旧输出，避免历史文件混入本次流程。
clean_old_outputs(outDir);

% 1) 交互选择输入 CSV（返回绝对路径）。
[fileName, fileDir] = uigetfile({ '*.csv', 'CSV Files (*.csv)'; '*.*', 'All Files' }, ...
    '选择 CSV 文件（绝对路径）');
if isequal(fileName, 0)
    error('未选择 CSV 文件，流程终止。');
end
csvFile = fullfile(fileDir, fileName);
if ~isfile(csvFile)
    error('文件不存在: %s', csvFile);
end

% 2) 交互输入起止时间。
prompt = { '起始时间 (yyyy-MM-dd_HH:mm:ss):', '结束时间 (yyyy-MM-dd_HH:mm:ss):' };
answer = inputdlg(prompt, '输入时间范围', [1 50], {startDefault, endDefault});
if isempty(answer)
    error('未提供时间范围。');
end
startStr = strtrim(answer{1});
endStr   = strtrim(answer{2});
try
    tStart = datetime(startStr, 'InputFormat', 'yyyy-MM-dd_HH:mm:ss');
    tEnd   = datetime(endStr,   'InputFormat', 'yyyy-MM-dd_HH:mm:ss');
catch
    error('时间格式必须为 yyyy-MM-dd_HH:mm:ss。');
end
tStart.TimeZone = '';
tEnd.TimeZone   = '';
if tEnd <= tStart
    error('结束时间必须晚于起始时间。');
end

% 3) 仅按列位置读取需要的三列（第5列纬度、第6列经度、第35列时间），避免表头异常导致 Var35 不存在。
idxLat = 5; idxLon = 6; idxTime = 35;
opts = detectImportOptions(csvFile, 'Delimiter', ',');
if numel(opts.VariableNames) < idxTime
    error('文件列数不足（当前 %d 列，需至少 %d 列）。', numel(opts.VariableNames), idxTime);
end
opts.VariableNamingRule = 'preserve';
opts.SelectedVariableNames = opts.VariableNames([idxLat, idxLon, idxTime]);
opts = setvartype(opts, opts.SelectedVariableNames(1:2), 'double');
opts = setvartype(opts, opts.SelectedVariableNames(3), 'string');

tbl = readtable(csvFile, opts);
if width(tbl) ~= 3
    error('读取列数量异常，预期3列，实际%d列。', width(tbl));
end

% 时间列容错解析（支持下划线或空格分隔）。
timeStr = string(tbl{:, 3});
timeCol = parse_time_col(timeStr);
latCol  = tbl{:, 1};
lonCol  = tbl{:, 2};

% 按时间范围过滤。
mask = timeCol >= tStart & timeCol <= tEnd;
subsetTime = timeCol(mask);
subsetLat  = latCol(mask);
subsetLon  = lonCol(mask);
subsetCount = numel(subsetTime);
if subsetCount == 0
    warning('在给定时间范围内没有数据行。');
end

% 按时间排序，保证后续处理顺序稳定。
[subsetTime, order] = sort(subsetTime);
subsetLat = subsetLat(order);
subsetLon = subsetLon(order);

[Y, M, D]    = ymd(subsetTime);
[H, MI, S]   = hms(subsetTime);
S            = floor(S); % drop fractional seconds if any
coordData    = [Y, M, D, H, MI, S, subsetLon, subsetLat];

% 4) 写出 Coordinate.XYZ（空格分隔，无表头）。
coordPath = fullfile(outDir, 'Coordinate.XYZ');
fid = fopen(coordPath, 'w');
if fid < 0
    error('无法写入文件: %s', coordPath);
end
fmt = '%d %d %d %d %d %d %.9f %.9f\n';
for i = 1:size(coordData, 1)
    fprintf(fid, fmt, coordData(i, :));
end
fclose(fid);

% 4.1) 重写 gps.lis，让后续脚本读取到最新的 Coordinate.XYZ。
gpsListPath = fullfile(outDir, 'gps.lis');
fid = fopen(gpsListPath, 'w');
if fid < 0
    error('无法写入文件: %s', gpsListPath);
end
fprintf(fid, '%s\n', coordPath);
fclose(fid);

% 5) 写出 LineTable.csv，按照示例格式记录起止时间（忽略秒）。
lineTablePath = fullfile(outDir, 'LineTable.csv');
startTag = datestr(tStart, 'yyyy_mm_dd');
lineRow = sprintf('%s,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d', ...
    startTag, year(tStart), month(tStart), day(tStart), hour(tStart), minute(tStart), ...
    year(tEnd), month(tEnd), day(tEnd), hour(tEnd), minute(tEnd));
fid = fopen(lineTablePath, 'w');
if fid < 0
    error('无法写入文件: %s', lineTablePath);
end
fprintf(fid, '%s\n', lineRow);
fclose(fid);

fprintf('完成。Coordinate.XYZ 行数: %d\n', size(coordData, 1));
fprintf('输出文件:\n  %s\n  %s\n  %s\n', coordPath, gpsListPath, lineTablePath);

% =====================================================================
% 后续全流程自动运行（split -> QC -> integer second -> Eotvos -> filter）
% =====================================================================
oldDir = pwd;
cleanupObj = onCleanup(@() cd(oldDir)); %#ok<NASGU>
cd(outDir);

% 1) 分割测线
evalin('base', sprintf('run(''%s'');', fullfile(outDir, 'autosplit.m')));

% 2) 质检 -> .dat + line.lis
Check_GPS_Line(fullfile(outDir, 'line.lis'));

% 3) 只保留整数秒
Check_Process_GPS_Line(fullfile(outDir, 'line.lis'));

% 4) 计算 Eotvos (.spl + spl.lis)
evalin('base', sprintf('run(''%s'');', fullfile(outDir, 'GPS2Etvos.m')));

% 5) 滤波输出 .eot + eot.lis
evalin('base', sprintf('run(''%s'');', fullfile(outDir, 'FilterEotvos.m')));

% 6) 简要汇总
elist = fullfile(outDir, 'eot.lis');
if isfile(elist)
    fid = fopen(elist, 'r');
    firstLine = fgetl(fid);
    fclose(fid);
    fprintf('\n完成全流程。eot 列表: %s\n', elist);
    if ischar(firstLine)
        fprintf('首条 eot 文件: %s\n', firstLine);
    end
else
    warning('未找到 eot.lis，请检查前序步骤输出。');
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
