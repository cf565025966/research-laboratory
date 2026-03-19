# CH1 To Eötvös Preparation

`prepare_ch1_for_filter.py` converts the `CH1` column from the TDMS-extracted CSV into a FilterEotvos-compatible `.spl` file. The script scales the voltage by 9.8/40 to produce an m/s² value (then converts to mGal), applies an anti-alias FIR filter, downsamples to 1 Hz, writes the 11-column `.spl` text, and appends the output path to the target `spl.lis` list.

## Requirements
- pandas
- numpy
- scipy

Install them via `pip install -r requirements.txt`.

## Usage

```bash
python prepare_ch1_for_filter.py \
  --input-csv "D:/CZY/TDMS_extracted_data_20250722/TDMS_extracted_CH123_20250722.csv" \
  --output-spl "D:/CZY/厄特沃什/3厄特沃什滤波/ch1_for_filter.spl" \
  --spl-list "D:/CZY/厄特沃什/2厄特沃什计算/spl.lis" \
  --lon 117.5 --lat 39.0 --heading 180 --speed 8.5
```

Adjust the placeholder `lon/lat/heading/speed` values or provide real GPS-derived numbers if available.

The script exposes `--cutoff-hz`, `--num-taps`, `--sample-rate`, and `--downsample-factor` so you can adapt the prefilter to other sampling setups before running `FilterEotvos.m`.