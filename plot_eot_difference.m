function plot_eot_difference(varargin)
% plot_eot_difference 比较两份 eot 的滤波结果并绘制差值（CH1 - 参考）
% 可选参数:
%   plot_eot_difference(refPath, ch1Path) - 指定哪两个文件参与比较，默认比较 20250730 相关的两份文件

% ======= 1. 指定待比较的两条 eot 路径 ========
default_ref = fullfile('D:', 'CZY', '厄特沃什', '3厄特沃什滤波', '20250730153408-2025_07_30.eot');
default_ch1 = fullfile('D:', 'CZY', '厄特沃什', '3厄特沃什滤波', 'CH1_tdms_0730.eot');

if nargin >= 2
    path_ref = varargin{1};
    path_ch1 = varargin{2};
else
    path_ref = default_ref;
    path_ch1 = default_ch1;
end

% 读取数据（假设 .eot 按 %ls 格式生成的 11 列数据）
data_ref = load(path_ref);
data_ch1 = load(path_ch1);

time_ref = datenum(data_ref(:, 1:6)) * 86400;
time_ch1 = datenum(data_ch1(:, 1:6)) * 86400;

start_time = max(time_ref(1), time_ch1(1));
end_time = min(time_ref(end), time_ch1(end));

keep_ref = time_ref >= start_time & time_ref <= end_time;
keep_ch1 = time_ch1 >= start_time & time_ch1 <= end_time;

data_ref = data_ref(keep_ref, :);
data_ch1 = data_ch1(keep_ch1, :);
time_ref = time_ref(keep_ref);
time_ch1 = time_ch1(keep_ch1);

tol = 1e-4; % 容忍 0.1ms 内的时间差
[tf, idx_ch1] = ismembertol(time_ref, time_ch1, tol, 'DataScale', 1);
valid_ref_idx = find(tf);
valid_ch1_idx = idx_ch1(tf);
if isempty(valid_ref_idx)
    error('两个时间序列没有交集，无法计算差值');
end
cf = valid_ch1_idx > 0;
valid_ref_idx = valid_ref_idx(cf);
valid_ch1_idx = valid_ch1_idx(cf);
time_ref = time_ref(valid_ref_idx);
time_ch1 = time_ch1(valid_ch1_idx);
data_ref = data_ref(valid_ref_idx, :);
data_ch1 = data_ch1(valid_ch1_idx, :);

% 取第11列（滤波后的 Eötvös）做差
delta = data_ch1(:, 11) - data_ref(:, 11);

% 画图
figure;
plot(time_ref - time_ref(1), delta, 'b', 'LineWidth', 1);
grid on;
xlabel('相对时间 (秒)');
ylabel('CH1_tdms_XXXX - 参考 (.eot) (mGal)');
title('CH1 与参考文件的滤波差值');
end

