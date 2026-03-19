%% ========================================================================
%                          GPS测线检查脚本 (GPS Line Check Script)
% ========================================================================
% 功能：检查分割后的GPS测线数据，生成测线统计信息和可视化文件
%
% 输入文件：
%   - line.lis (文本文件): 分割后GPS测线文件列表，格式：文件名（.txt格式）
%   - 分割后的GPS数据文件 (*.txt): 格式为年 月 日 时 分 秒 纬度 经度
%
% 输出文件：
%   - 原始测线信息表.txt: 测线统计信息表
%   - 原始测线分布图.xyz: 测线轨迹坐标文件（用于可视化）
%   - Archives.txt: 处理日志和错误信息
%   - *.dat文件: 有效测线数据文件（长度>600秒）
%
% ========================================================================

function Check_GPS_Line(line_path_name_list)

% 默认基准目录：当前脚本所在文件夹（或调用时指定的line.lis所在文件夹）
if nargin < 1 || isempty(line_path_name_list)
    baseDir = fileparts(mfilename('fullpath'));
    if isempty(baseDir)
        baseDir = pwd;
    end
    line_path_name_list = fullfile(baseDir, 'line.lis');
else
    baseDir = fileparts(line_path_name_list);
    if isempty(baseDir)
        baseDir = pwd;
    end
end

% ========================================================================
% 第1部分：文件路径定义
% ========================================================================

% 分割后GPS测线文件列表的路径
% line_path_name_list 已在函数入口处确定（默认使用baseDir下的line.lis）

% 输出文件路径
str3 = fullfile(baseDir, '原始测线信息表.txt');
str4 = fullfile(baseDir, '原始测线分布图.xyz');
str5 = fullfile(baseDir, 'Archives.txt');

% ========================================================================
% 第2部分：读取测线文件列表
% ========================================================================

% 打开测线文件列表
fid1=fopen(line_path_name_list);

% 读取所有测线文件名
filename_list=textscan(fid1,'%s');

% 关闭文件
fclose(fid1);

% ========================================================================
% 第3部分：创建输出文件
% ========================================================================

% 创建测线信息表文件
[fid3,msg] = fopen(str3,'w');

% 创建测线分布图文件
[fid4,msg] = fopen(str4,'w');

% 创建日志文件
[fid5,msg] = fopen(str5,'w');

% 写入测线信息表表头
fprintf(fid3,'%s %s %s %s %s %s %s %s %s %s %s %s\n','序号','测线名称','起始时间','终止时间','起始经度','起始纬度','终止经度','终止纬度','航向(°)','航速(kn)','长度(km)','点数');

% ========================================================================
% 第4部分：处理每个测线文件
% ========================================================================

% 循环处理每个测线文件
for i1=1:length(filename_list{1})
    % 获取当前测线文件名
    line_path_name=char(filename_list{1}(i1));

    % 调用子函数处理单个测线
    plot_data_one(line_path_name,fid3,fid4,fid5,i1);
end

% ========================================================================
% 第5部分：关闭所有文件
% ========================================================================

% 关闭所有文件
fclose(fid3);
fclose(fid4);
fclose(fid5);

% ========================================================================
% 第6部分：自动生成line.lis文件（列出所有生成的.dat文件）
% ========================================================================

% 获取输出目录中的所有.dat文件
dat_files = dir(fullfile(baseDir, '*.dat'));

% 只保留符合命名规则的文件（YYYYMMDDHHMMSS-开头）
valid_files = [];
for i = 1:length(dat_files)
    filename = dat_files(i).name;
    % 检查是否以数字开头（YYYYMMDDHHMMSS这样的14位数字）
    if length(filename) > 14 && all(isstrprop(filename(1:14), 'digit'))
        valid_files = [valid_files; dat_files(i)];
    end
end

% 构建输出目录路径
output_dir = baseDir;

% 创建line.lis文件
fid_lis = fopen(fullfile(output_dir, 'line.lis'), 'w');

% 按文件名排序（保证顺序一致）
if ~isempty(valid_files)
    [~, idx] = sort({valid_files.name});
    valid_files = valid_files(idx);
    
    % 将所有.dat文件的完整路径写入line.lis
    for i = 1:length(valid_files)
        % 获取文件名
        filename = valid_files(i).name;
        
        % 构建完整路径
        full_path = fullfile(output_dir, filename);
        
        % 写入到line.lis（每个文件一行）
        fprintf(fid_lis, '%s\n', full_path);
    end
end

% 关闭line.lis文件
fclose(fid_lis);

% 显示提示信息
disp('GPS测线检查完成！');
if ~isempty(valid_files)
    disp(['已自动生成 line.lis，共 ', num2str(length(valid_files)), ' 个有效测线']);
else
    disp('警告：没有生成任何.dat文件！');
end

% ========================================================================
%                            子函数：处理单个测线
% ========================================================================

function plot_data_one(file_name,fid3,fid4,fid5,i1)

% 获取文件路径、名称和扩展名
[pathstr, name, ext] = fileparts(file_name);

% 显示当前处理的测线名称
disp(name);

% 记录处理日志
fprintf(fid5,'%s\n',file_name);

% 加载测线数据（格式：年 月 日 时 分 秒 纬度 经度）
data=load(file_name);

% ========================================================================
% 数据质量检查：时间回跳检查
% ========================================================================

% 计算时间序列（转换为秒）
time_num0=datenum(data(:,1:6))*24*60*60;

% 计算时间差分
time_num=diff(time_num0);

% 查找时间回跳点（时间差<=0）
time_num=find(time_num<=0);

% 如果存在时间回跳
if ~isempty(time_num)
    disp([name,'线时间点回跳，已删除！']);
    fprintf(fid5,'%s\n',[file_name,'线时间点回跳，已删除！']);
    % 删除回跳的数据点
    data(time_num+1,:)=[];
end

% ========================================================================
% 数据质量检查：经纬度重叠检查
% ========================================================================

% 检查经度是否有重复
lon_num=diff(data(:,7));
lon_num=lon_num==0;

% 检查纬度是否有重复
lat_num=diff(data(:,8));
lat_num=lat_num==0;

% 查找经纬度都重复的点
lonlat_num=lon_num&lat_num;

% 如果存在重叠点
if sum(lonlat_num)>0
    disp([name,'线经纬度点有重叠，已删除！']);
    fprintf(fid5,'%s\n',[file_name,'线经纬度点有重叠，已删除！']);
    % 删除重叠的数据点
    data(lonlat_num,:)=[];
end

% ========================================================================
% 有效性检查：测线长度检查
% ========================================================================

% 获取测线起始时间
startime=datestr(data(1,1:6),'yyyymmddHHMMSS');

% 重新计算清理后的时间序列
time_num0=datenum(data(:,1:6))*24*60*60;

% 如果测线总时长大于600秒，则为有效测线
if max(time_num0)-min(time_num0)> 600
    % 保存为.dat格式文件
    [fid6,msg] = fopen([pathstr,'\',name,'.dat'],'wt');
    fprintf(fid6,'%4d %02d %02d %02d %02d %02d %12.7f %11.7f\n',data');
    fclose(fid6);
else
    disp([name,'线短于600s，不是有效测线！']);
    fprintf(fid5,'%s\n',[file_name,'线短于600s，不是有效测线！']);
    return;  % 跳过无效测线
end

% ========================================================================
% 测线统计信息计算
% ========================================================================

% 提取时间、经度和纬度数据
date=data(:,1:6);
lon=data(:,7);
lat=data(:,8);

% 写入测线轨迹到.xyz文件
fprintf(fid4,'NAME=%s\n',name);
fprintf(fid4,'%13.7f,%13.7f\n',data(:,7:8)');

% 计算数据点数量
N=length(lat);

% 计算测线总距离（单位：km）
dist= m_lldist(lon,lat);
dist=sum(dist);

% 计算测线航向（使用线性拟合）
p=polyfit(lon,lat,1);
a=atan(p(1));

% 获取起始和终止时间及位置
startime=date(1,1:6);
endtime =date(end,1:6);
starlon =lon(1);
starlat =lat(1);
endlon  =lon(end);
endlat  =lat(end);

% 计算测线航向角（使用两端点）
rg = azimuth_geo(starlat,starlon,endlat,endlon);

% 计算平均航速（单位：节，1节=1.852km/h）
vn = dist/(datenum(endtime)-datenum(startime))/24/1.852;

% 格式化时间字符串
startime=datestr(startime,'yyyymmddHHMMSS');
endtime=datestr(endtime,'yyyymmddHHMMSS');

% ========================================================================
% 写入测线统计信息
% ========================================================================

fprintf(fid3,'%03d %10s %14s %14s %13.7f %13.7f %13.7f %13.7f %6.1f %5.1f %7.1f %6d\n',...
              i1,name,startime,endtime,starlon,starlat,endlon,endlat,rg,vn,dist,N);
