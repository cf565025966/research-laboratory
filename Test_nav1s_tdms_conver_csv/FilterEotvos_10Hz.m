function [t_ds, mgal_ds, mgal_filt] = FilterEotvos_10Hz(t10, mgal10, outDir)
% FilterEotvos_10Hz: 先做 10 Hz FIR 低通（与原 FL=300 配置一致），再降采样 1 Hz，绘图。
% - 输入：
%   t10: datetime 向量（10 Hz 时间）
%   mgal10: 10 Hz mGal 向量
%   outDir: 输出目录（用于 CSV/图）
% - 输出：
%   t_ds: 1 Hz 时间
%   mgal_ds: 10 Hz FIR 后再降采样得到的 1 Hz mGal
%   mgal_filt: 同 mgal_ds（保留兼容字段）
%
% 流程（按要求）：
%   1) FIR 低通：FL=300，wc=1/FL，exactblackman 窗，filter (因果)。
%   2) 按 10:1 取点降采样到 1 Hz（示例保持 filter 的群延迟不补偿）。
%   3) 绘图（横轴秒），不自动保存 PNG。需要手动保存可用 fig 窗口保存为 .fig。
%
% 依赖：lvbo/exactblackman.m

% =============== 参数 ===============
fs = 10;              % 输入采样率 10 Hz
F_ds = 10;            % 降采样因子 -> 1 Hz
FL = 300;             % FIR 参数，与原脚本一致
wc = 1/FL;            % 归一化截止（相对于 Nyquist=fs/2）

% =============== 路径与工具 ===============
lvboDir = fullfile(outDir, 'lvbo');
if exist('exactblackman','file') ~= 2
    if isfolder(lvboDir)
        addpath(lvboDir);
    end
end
if exist('exactblackman','file') ~= 2
    error('未找到 exactblackman.m，请确认 lvbo 目录已在路径下。');
end

% =============== FIR 低通（10 Hz） ===============
% 按示例：FL = 300; wc = 1/FL; h = fir1(FL*2,wc,exactblackman(FL*2+1)); Fir_Data_CH1 = filter(h,1,Data_CH1);
Data_CH1 = mgal10;          % 输入信号（10 Hz mGal）
FL = 300;
wc = 1/FL;
% =============== 平滑 + FIR 低通（10 Hz） ===============
% 先做 21 点平滑，再 FIR（与原 FilterEotvos 思路一致）；使用 filtfilt 消除相位延迟。
Data_CH1 = mgal10; % 输入 10 Hz mGal
Data_CH1 = smooth(Data_CH1, 21);
FL = 300;
wc = 1/FL;
h = fir1(FL*2, wc, exactblackman(FL*2+1));
Fir_Data_CH1 = filtfilt(h, 1, Data_CH1); % 零相位，减少边缘毛刺

% 剔除滤波暂态：去掉前后 FL*2 个点以避开卷积边缘
Ntot = numel(Fir_Data_CH1);
trim = FL*2;
if Ntot <= 2*trim
    error('数据长度不足以去除滤波暂态，请提供更长的记录。');
end
Fir_Data_CH1 = Fir_Data_CH1(trim + 1 : Ntot - trim);
Data_CH1 = Data_CH1(trim + 1 : Ntot - trim);
t10 = t10(trim + 1 : Ntot - trim);

% 剔除滤波暂态（参考原 FilterEotvos）：去掉前 FL*2 个点
Ntot = numel(Fir_Data_CH1);
if Ntot <= FL*2
    error('数据长度不足以去除滤波暂态，请提供更长的记录。');
end
Fir_Data_CH1 = Fir_Data_CH1(FL*2 + 1 : Ntot);
Data_CH1 = Data_CH1(FL*2 + 1 : Ntot);
t10 = t10(FL*2 + 1 : Ntot);


% =============== 降采样到 1 Hz ===============
idx_ds = 1:F_ds:numel(Fir_Data_CH1);
mgal_ds = Fir_Data_CH1(idx_ds);
t_ds = t10(idx_ds);

% 兼容字段
mgal_filt = mgal_ds;

% =============== 绘图（横坐标：秒，显示窗口，不自动保存） ===============
try
    tsec10 = seconds(t10 - t10(1));
    tsec1  = seconds(t_ds - t_ds(1));
    figure('Name','FilterEotvos 10Hz->1Hz','Visible','on');
    subplot(2,1,1);
    plot(tsec10, Data_CH1, 'r'); grid on;
    ylabel('mGal (10 Hz)'); xlabel('秒'); title('原始 10 Hz mGal');
    subplot(2,1,2);
    plot(tsec1, mgal_filt, 'b'); grid on;
    ylabel('mGal (1 Hz)'); xlabel('秒'); title('10 Hz FIR -> 1 Hz');
catch ME
    warning('绘图失败：%s', ME.message);
end
end
