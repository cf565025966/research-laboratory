"""准备 CH1 数据，生成 FilterEotvos 可用的 .spl 文件。"""
# 该脚本完成从 TDMS 提取 CSV 到 FilterEotvos .spl 的完整预处理流程

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd
from scipy.signal import filtfilt, firwin


def build_parser() -> argparse.ArgumentParser:
    # 构建命令行参数，用户可指定输入文件、输出目标与滤波参数
    parser = argparse.ArgumentParser(
        description="Convert CH1 voltage to mGal, downsample to 1 Hz, and emit a .spl for FilterEotvos.m",
    )
    parser.add_argument(
        "--input-csv",
        type=Path,
        required=True,
        help="TDMS-extracted CSV that contains the CH1 column.",
    )
    parser.add_argument(
        "--output-spl",
        type=Path,
        required=True,
        help="Target .spl file to feed into FilterEotvos.m.",
    )
    parser.add_argument(
        "--spl-list",
        type=Path,
        required=True,
        help="spl.lis that lists every .spl for FilterEotvos.m to read.",
    )
    parser.add_argument("--lon", type=float, default=0.0, help="Longitude for every sample (degrees).")
    parser.add_argument("--lat", type=float, default=0.0, help="Latitude for every sample (degrees).")
    parser.add_argument("--heading", type=float, default=0.0, help="Heading for every sample (degrees).")
    parser.add_argument("--speed", type=float, default=0.0, help="Average speed for every sample (knots).")
    parser.add_argument(
        "--downsample-factor",
        type=int,
        default=10,
        help="Factor to reduce sampling rate (10 Hz -> 1 Hz by default).",
    )
    parser.add_argument("--sample-rate", type=float, default=10.0, help="Source sampling rate in Hz.")
    parser.add_argument(
        "--cutoff-hz",
        type=float,
        default=0.5,
        help="Anti-aliasing filter cutoff frequency in Hz before downsampling.",
    )
    parser.add_argument(
        "--num-taps",
        type=int,
        default=101,
        help="Number of taps for the FIR low-pass used in the prefilter.",
    )
    return parser


def design_filter(num_taps: int, cutoff_hz: float, fs: float) -> np.ndarray:
    # 设计归一化 FIR 滤波器，便于按采样率 fs 设置截止频率
    nyquist = fs / 2.0
    normalized_cutoff = cutoff_hz / nyquist
    if not 0 < normalized_cutoff < 1:
        raise ValueError("Normalized cutoff must be between 0 and 1")
    return firwin(num_taps, normalized_cutoff)


def format_spl_line(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    second: float,
    lon: float,
    lat: float,
    heading: float,
    speed: float,
    eot: float,
) -> str:
    # 按照 GPS2Etvos/FilterEotvos 要求的 11 列格式组织每行数据
    return (
        "{year:4d} {month:02d} {day:02d} {hour:02d} {minute:02d} {second:4.2f} "
        "{lon:11.7f} {lat:10.7f} {heading:6.2f} {speed:5.2f} {eot:5.2f}\n"
    ).format(
        year=year,
        month=month,
        day=day,
        hour=hour,
        minute=minute,
        second=second,
        lon=lon,
        lat=lat,
        heading=heading,
        speed=speed,
        eot=eot,
    )


def main() -> None:
    # 入口：解析命令行参数
    parser = build_parser()
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 读取 CSV，提取北京时间与 CH1 电压列
    # ------------------------------------------------------------------
    df = pd.read_csv(args.input_csv, usecols=["北京时间", "CH1"])
    df["北京时间"] = pd.to_datetime(df["北京时间"])
    ch1 = df["CH1"].astype(float)

    # 使用 9.8/40 的比例校准 CH1，将电压转换为加速度，然后转换为 mGal
    # 注意：当前固定比例，不再暴露可配置参数
    acceleration = ch1 * (9.8 / 40.0)
    eot_series = acceleration * 1e5

    # 根据命令行参数构建 FIR 抗混叠滤波器并用 filtfilt 进行零相位滤波
    fir_coeffs = design_filter(args.num_taps, args.cutoff_hz, args.sample_rate)
    filtered = filtfilt(fir_coeffs, 1.0, eot_series.to_numpy())

    # 每隔 downsample_factor 个样本取一次，降采样到 1 Hz
    indices = np.arange(0, len(filtered), args.downsample_factor)
    downsampled_eot = filtered[indices]
    downsampled_times = df["北京时间"].iloc[indices]

    # 构建 FilterEotvos 所需的 .spl 输出行
    lines: List[str] = []
    for timestamp, value in zip(downsampled_times, downsampled_eot):
        second = timestamp.second + timestamp.microsecond / 1_000_000
        lines.append(
            format_spl_line(
                year=timestamp.year,
                month=timestamp.month,
                day=timestamp.day,
                hour=timestamp.hour,
                minute=timestamp.minute,
                second=second,
                lon=args.lon,
                lat=args.lat,
                heading=args.heading,
                speed=args.speed,
                eot=value,
            )
        )

    # 保存生成的 .spl 文件
    args.output_spl.parent.mkdir(parents=True, exist_ok=True)
    args.output_spl.write_text("".join(lines), encoding="utf-8")

    # 将文件路径写入 spl.lis，确保 FilterEotvos 能读取
    args.spl_list.parent.mkdir(parents=True, exist_ok=True)
    with args.spl_list.open("a", encoding="utf-8") as lis_file:
        lis_file.write(f"{args.output_spl.resolve()}\n")


if __name__ == "__main__":
    main()

# 脚本结束，以上流程保证 CH1 数据完成到 .spl 的转换。