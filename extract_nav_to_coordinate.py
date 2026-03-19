#!/usr/bin/env python3
import re
import datetime
import sys
import os

timestamp_re = re.compile(r'(\d{4}-\d{2}-\d{2})_(\d{2}:\d{2}:\d{2})')
float_re = re.compile(r'^-?\d+\.\d+$')

def records_from_file(path):
    with open(path, 'r', encoding='utf-8', errors='replace') as fh:
        buf = ''
        for raw in fh:
            line = raw.rstrip('\n')
            if not line:
                continue
            if buf and not (buf.endswith(',') or line.startswith(',')):
                buf += ','
            buf += line
            if timestamp_re.search(line):
                rec = buf
                buf = ''
                yield rec
        if buf:
            yield buf

def extract_latlon_from_fields(fields):
    # CSV: fields[4]=纬度, fields[5]=经度; return (lat, lon)  
    if len(fields) > 5:
        s_lat = fields[4].strip()    # 纬度在第5列
        s_lon = fields[5].strip()    # 经度在第6列
        try:
            lat = float(s_lat)
            lon = float(s_lon)
            # Validate: lat in [-90, 90], lon in [-180, 180]
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                return s_lat, s_lon
        except:
            pass
    # fallback: find timestamp index then last two numeric tokens before it
    ts_idx = None
    for i in range(len(fields)-1, -1, -1):
        if timestamp_re.match(fields[i]):
            ts_idx = i
            break
    candidate = fields[:ts_idx] if ts_idx is not None else fields
    num_tokens = [t.strip() for t in candidate if float_re.match(t.strip())]
    if len(num_tokens) >= 2:
        # 从后往前，倒数第二个候选作 lat，倒数第一个作 lon
        for j in range(len(num_tokens)-1, 0, -1):
            try:
                lat = float(num_tokens[j-1])
                lon = float(num_tokens[j])
            except:
                continue
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                return num_tokens[j-1], num_tokens[j]
    return None, None

def process(nav_paths, start_dt, end_dt):
    matches = []
    for p in nav_paths:
        if not os.path.isfile(p):
            print(f'warning: file not found: {p}', file=sys.stderr)
            continue
        for rec in records_from_file(p):
            m = timestamp_re.search(rec)
            if not m:
                continue
            ts = m.group(0).replace('_', ' ')
            try:
                dt = datetime.datetime.strptime(ts, '%Y-%m-%d %H:%M:%S')
            except:
                continue
            if dt < start_dt or dt > end_dt:
                continue
            fields = [t.strip() for t in re.split(r',\s*', rec) if t.strip()!='']
            lat_s, lon_s = extract_latlon_from_fields(fields)
            if lat_s is None:
                continue
            # CSV has lat,lon -> output requires lon lat
            matches.append((dt, lon_s, lat_s))
    matches.sort(key=lambda x: x[0])
    return matches

def write_output(matches, out_path):
    with open(out_path, 'w', encoding='utf-8', newline='\n') as out:
        for dt, lon_s, lat_s in matches:
            # 格式：年 月 日 时 分 秒 经度 纬度
            out.write(f'{dt.year} {dt.month} {dt.day} {dt.hour} {dt.minute} {dt.second} {lon_s} {lat_s}\n')

def parse_dt(s):
    return datetime.datetime.strptime(s, '%Y-%m-%d %H:%M:%S')

if __name__ == '__main__':
    nav1 = r'D:\CZY\nav1s\nav1s_2025-07-27_04-27-42_2.csv'
    nav2 = r'D:\CZY\nav1s\nav1s_2025-07-31_19-41-06_3.csv'
    out_path = r'D:\CZY\厄特沃什\1测线分割\Coordinate.XYZ'
    start = '2025-07-30 15:34:08'
    end = '2025-08-01 05:59:44'
    start_dt = parse_dt(start)
    end_dt = parse_dt(end)
    nav_paths = [nav1, nav2]
    print(f'Processing {len(nav_paths)} files, time range {start} -> {end}')
    matches = process(nav_paths, start_dt, end_dt)
    print(f'Found {len(matches)} matching records, writing {out_path}')
    write_output(matches, out_path)
    print('Done.')