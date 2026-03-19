function step3_merge_ch1_eot()
% 合并 CH1 1Hz 与 .eot，按时间先后填表，重叠时间同时写两列。

outDir = 'D:\CZY\厄特沃什\Test_nav1s_tdms_conver_csv';

% 选择 .eot
[eotFile, eotDir] = uigetfile({'*.eot','EOT Files (*.eot)'}, '选择 .eot 文件', fullfile(outDir, 'lvbo'));
if isequal(eotFile, 0)
    error('未选择 .eot 文件。');
end
eotPath = fullfile(eotDir, eotFile);

% 选择 CH1 1Hz CSV
[ch1File, ch1Dir] = uigetfile({'*.csv','CSV Files (*.csv)'}, '选择 CH1_mgal_filtered_1Hz.csv', outDir);
if isequal(ch1File, 0)
    error('未选择 CH1 CSV。');
end
ch1Path = fullfile(ch1Dir, ch1File);

% 读取 .eot（列：年 月 日 时 分 秒 经度 纬度 航向 平均航速 eot）
eotData = readmatrix(eotPath, 'FileType', 'text');
if size(eotData, 2) < 11
    error('.eot 列数不足，预期至少11列，当前 %d 列。', size(eotData,2));
end
tEot = datetime(eotData(:,1), eotData(:,2), eotData(:,3), eotData(:,4), eotData(:,5), eotData(:,6), ...
    'Format', 'yyyy-MM-dd_HH:mm:ss.SSS');
lonEot = eotData(:,7);
latEot = eotData(:,8);
headingEot = eotData(:,9);
speedEot = eotData(:,10);
valEot = eotData(:,11);
tblEot = table(tEot, lonEot, latEot, headingEot, speedEot, valEot, ...
    'VariableNames', {'time','lon','lat','heading_deg','speed_kn','eot'});

% 读取 CH1 1Hz CSV（表头 time,mGal_filtered）
tblCh1 = readtable(ch1Path, 'Delimiter', ',', 'ReadVariableNames', true, 'TextType', 'string');
if width(tblCh1) < 2
    error('CH1 CSV 列数不足。');
end
tCh1 = datetime(tblCh1{:,1}, 'InputFormat', 'yyyy-MM-dd_HH:mm:ss.SSS', 'Format', 'yyyy-MM-dd_HH:mm:ss.SSS');
valCh1 = tblCh1{:,2};
tblCh1 = table(tCh1, valCh1, 'VariableNames', {'time','mGal_filtered'});

% 外连接并按时间排序
merged = outerjoin(tblCh1, tblEot, 'Keys', 'time', 'MergeKeys', true, 'Type', 'full');
merged = sortrows(merged, 'time');

% 输出（CSV + XLSX，便于双击打开；保留 datetime 列）
timeDT  = merged.time; % datetime
timeStr = string(datetime(timeDT, 'Format', 'yyyy-MM-dd HH:mm:ss.SSS'));
outTbl = table(timeDT, timeStr, merged.mGal_filtered, merged.lon, merged.lat, ...
    merged.heading_deg, merged.speed_kn, merged.eot, ...
    'VariableNames', {'time','time_str','mGal_filtered','lon','lat','heading_deg','speed_kn','eot'});

outCsv = fullfile(outDir, 'merged_ch1_eot.csv');
outXlsx = fullfile(outDir, 'merged_ch1_eot.xlsx');
writetable(outTbl, outCsv);
writetable(outTbl, outXlsx, 'FileType', 'spreadsheet');

fprintf('完成，输出: %s 和 %s\n', outCsv, outXlsx);

% 打开交互表格+绘图界面（类似 Workspace 变量查看，可切换 Y 轴列并绘图）。
show_table_plot(outTbl);
end

function show_table_plot(outTbl)
% 交互查看 merged 表：上方表格，底部选择列绘图。

f = figure('Name','Merged CH1 + EOT','NumberTitle','off','Color','w', ...
    'Units','normalized','Position',[0.15 0.15 0.7 0.7]);

% 表格
colNames = outTbl.Properties.VariableNames;
dataCell = table2cell(outTbl);
for c = 1:numel(colNames)
    colData = outTbl{:, c};
    if isdatetime(colData)
        dataCell(:, c) = cellstr(string(datetime(colData, 'Format', 'yyyy-MM-dd HH:mm:ss.SSS')));
    elseif isstring(colData)
        dataCell(:, c) = cellstr(colData);
    end
end
uitable('Parent', f, 'Data', dataCell, ...
    'ColumnName', colNames, 'Units','normalized', 'Position', [0 0.35 1 0.65], ...
    'ColumnEditable', false(1, numel(colNames)));

% 预备时间和可选列
if isdatetime(outTbl.time)
    t = outTbl.time;
else
    t = datetime(outTbl.time, 'InputFormat', 'yyyy-MM-dd HH:mm:ss.SSS');
end
yCols = {'mGal_filtered','eot','lon','lat','heading_deg','speed_kn'};

% 控件
ax = axes('Parent', f, 'Units','normalized', 'Position', [0.08 0.08 0.8 0.22]);
uicontrol('Style','text','Parent',f,'String','Y1','Units','normalized', ...
    'Position',[0.08 0.3 0.05 0.03],'BackgroundColor','w');
popup1 = uicontrol('Style','popupmenu','Parent',f,'String',yCols, ...
    'Units','normalized','Position',[0.14 0.3 0.18 0.04]);
uicontrol('Style','text','Parent',f,'String','Y2(可选)','Units','normalized', ...
    'Position',[0.34 0.3 0.08 0.03],'BackgroundColor','w');
popup2 = uicontrol('Style','popupmenu','Parent',f,'String',['(无)', yCols], ...
    'Units','normalized','Position',[0.43 0.3 0.18 0.04]);
uicontrol('Style','pushbutton','Parent',f,'String','绘图', ...
    'Units','normalized','Position',[0.64 0.3 0.1 0.04], ...
    'Callback', @updatePlot);

updatePlot(); % 初始化一次

    function updatePlot(~, ~)
        idx1 = popup1.Value; y1 = yCols{idx1};
        idx2 = popup2.Value;
        haveY2 = idx2 > 1;
        if haveY2
            y2 = yCols{idx2 - 1};
        end
        cla(ax);
        plot(ax, t, outTbl.(y1), 'r'); hold(ax, 'on');
        legends = {y1};
        if haveY2
            plot(ax, t, outTbl.(y2), 'b');
            legends{end+1} = y2; %#ok<AGROW>
        end
        grid(ax, 'on');
        datetick(ax, 'x', 'HH:MM:ss', 'keeplimits');
        xlabel(ax, '时间');
        ylabel(ax, '数值');
        legend(ax, legends, 'Location', 'best');
    end
end