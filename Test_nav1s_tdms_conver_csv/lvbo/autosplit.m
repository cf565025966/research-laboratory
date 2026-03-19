%% ========================================================================
%                          GPS测线分割脚本 (GPS Line Splitting Script)
% ========================================================================
% 功能：根据测线时间范围，将合并的GPS数据按测线分割成单独的文件
% 
% 输入文件：
%   - gps.lis (文本文件): GPS数据文件列表，单位：度/分秒/毫秒
%   - LineTable.xls (Excel文件): 各测线的开始和结束时间，单位：年月日时分秒
%   - 各GPS原始数据文件 (*.txt): 格式为年 月 日 时 分 秒 纬度 经度
%
% 输出文件：
%   - 按测线名称分割的GPS数据文件 (*.txt): 格式为年 月 日 时 分 秒 纬度 经度，单位：度
%
% ========================================================================

clear;clc  % 清空工作空间和命令窗口

% 基准目录：使用当前脚本所在文件夹，避免硬编码路径
baseDir = fileparts(mfilename('fullpath'));
if isempty(baseDir)
    baseDir = pwd;
end

% ========================================================================
% 第1部分：文件路径定义
% ========================================================================

% GPS数据文件列表的路径（包含所有GPS数据文件名）
filenamelist_GPS = fullfile(baseDir, 'gps.lis');

% 测线信息表的路径（包含测线名称和时间范围）
filenamelist_Line = fullfile(baseDir, 'LineTable.csv');

% 输出文件存储目录路径
fpath = [baseDir filesep];

% ========================================================================
% 第2部分：读取GPS数据文件列表
% ========================================================================

% 打开gps.lis文件
fid=fopen(filenamelist_GPS);

% 读取文件中的所有GPS数据文件名（以字符串形式存储）
filename_GPS=textscan(fid,'%s');

% 关闭文件
fclose(fid);

% ========================================================================
% 第3部分：合并所有GPS数据文件
% ========================================================================

% 初始化数据矩阵（用于存储所有GPS数据）
data_all=[];

% 循环读取每个GPS数据文件
for i1=1:length(filename_GPS{1})
    
    % 获取当前GPS数据文件名
    file_one_line=filename_GPS{1}{i1};
    
    % 加载当前GPS数据文件（数据格式：年 月 日 时 分 秒 纬度 经度）
    data=load(file_one_line);
    
    % 如果是第一个文件，直接赋值给data_all
    if i1==1
        data_all=data;
    else
        % 如果不是第一个文件，将数据追加到data_all的末尾
        data_all(end+1:end+length(data(:,1)),:)=data;
    end
    
    % 清空当前文件的数据变量
    clear data
end

% ========================================================================
% 第4部分：读取测线信息（测线名称和时间范围）
% ========================================================================

% 从CSV文件中读取测线信息
% 使用readcell读取CSV文件（包含字符串和数值）
cell_data = readcell(filenamelist_Line);
Linename = cell_data(:, 1);  % 提取第一列（测线名称）
% 提取数值列（年月日时分）：columns 2-11，转换为数值数组
Timespan = cell2mat(cell_data(:, 2:11));

% ========================================================================
% 第5部分：时间索引转换
% ========================================================================

% 计算所有GPS数据的相对时间索引（相对于第一条GPS记录的时间，单位：天）
Data_index=datenum(data_all(:,1:6))-datenum(data_all(1,1:6));

% 计算各测线开始时间的相对时间索引（单位：天）
% Timespan(:,1:5) 包含年月日时分信息
    Linestart_index=datenum([Timespan(:,1:5)  zeros(length( Timespan(:,1)),1)])-datenum(data_all(1,1:6));

% 计算各测线结束时间的相对时间索引（单位：天）
% Timespan(:,6:10) 包含年月日时分信息
Lineend_index=datenum([Timespan(:,6:10)  zeros(length( Timespan(:,1)),1)])-datenum(data_all(1,1:6));

% 调整测线开始时间（提前1分钟，单位：天）
Linestart_index=Linestart_index-1/24/60;

% 调整测线结束时间（延后1分钟，单位：天）
Lineend_index=Lineend_index+1/24/60;

% ========================================================================
% 第6部分：按测线分割GPS数据并输出
% ========================================================================

% 循环处理每条测线
for i=1:length(Linestart_index)
    
    % 查找落在当前测线时间范围内的GPS数据索引
    out_index=find(Data_index(:)>=Linestart_index(i)&Data_index(:)<=Lineend_index(i));
    
    % 如果没有找到数据，跳过当前测线
    if isempty(out_index)
        continue;
    end
    
    % 根据第一条数据的时间戳生成输出文件名
    % 时间戳格式：年月日时分秒（整数形式，便于文件名排序）
    fdtime=data_all(out_index(1),1)*10^10+data_all(out_index(1),2)*10^8+data_all(out_index(1),3)*10^6+data_all(out_index(1),4)*10^4;
    fdtime=fdtime+data_all(out_index(1),5)*10^2+floor(data_all(out_index(1),6));
    
    % 构建输出文件的完整路径和文件名（格式：时间戳-测线名.txt）
    fname = fullfile(fpath, [num2str(fdtime), '-', Linename{i}, '.txt']);
    
    % 打开输出文件
    fid2 = fopen(fname,'w');
    
    % 将测线数据写入文件（格式：%04d %02d %02d %02d %02d %4.2f %12.8f %12.8f）
    % 对应：年 月 日 时 分 秒 纬度 经度
    fprintf(fid2,'%04d %02d %02d %02d %02d %4.2f %12.8f %12.8f\n',data_all(out_index,:)');
    
    % 关闭输出文件
    fclose(fid2);
    
    % 清空当前测线的索引变量
    clear out_index;
end

% 关闭所有打开的文件
fclose all;

% ========================================================================
% 第7部分：自动生成line.lis文件（列出所有生成的.txt文件）
% ========================================================================

% 获取输出目录中的所有.txt文件
txt_files = dir(fullfile(fpath, '*.txt'));

% 只保留符合命名规则的文件（YYYYMMDDHHMMSS-开头）
valid_files = [];
for i = 1:length(txt_files)
    filename = txt_files(i).name;
    % 检查是否以数字开头（YYYYMMDDHHMMSS这样的14位数字）
    if length(filename) > 14 && all(isstrprop(filename(1:14), 'digit'))
        valid_files = [valid_files; txt_files(i)];
    end
end

% 创建line.lis文件
fid_lis = fopen(fullfile(fpath, 'line.lis'), 'w');

% 将所有符合规则的.txt文件的完整路径写入line.lis
for i = 1:length(valid_files)
    % 获取文件名
    filename = valid_files(i).name;
    
    % 构建完整路径
    full_path = fullfile(fpath, filename);
    
    % 写入到line.lis（每个文件一行）
    fprintf(fid_lis, '%s\n', full_path);
end

% 关闭line.lis文件
fclose(fid_lis);

% 显示提示信息
disp(['成功生成 line.lis，共 ', num2str(length(valid_files)), ' 个测线文件']);

% ========================================================================
%                            脚本执行完成
% ========================================================================
% 输出文件已保存至：d:\CZY\厄特沃什\1测线分割\
% 文件命名规则：时间戳-测线名.txt
% 数据格式：年 月 日 时 分 秒 纬度 经度
% line.lis文件已自动生成，列出所有.txt文件的完整路径
% ======================================================================== 
 