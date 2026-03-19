# -*- coding: utf-8 -*-
"""
Detect file encoding and convert the target file to UTF-8 in-place.
Usage: run this script from the repository root (it locates the file by relative path).
"""
import os
import sys

FILE_REL = os.path.join('Test_nav1s_tdms_conver_csv', 'lvbo', 'gps.lis')

def detect_encoding(b):
    # Try chardet if available
    try:
        import chardet
        res = chardet.detect(b)
        enc = res.get('encoding')
        if enc:
            return enc
    except Exception:
        pass
    candidates = ['utf-8', 'utf-8-sig', 'gb18030', 'gbk', 'cp936', 'utf-16', 'utf-16le', 'utf-16be', 'latin1', 'cp1252']
    best = None
    best_score = -10**9
    for enc in candidates:
        try:
            s = b.decode(enc)
        except Exception:
            continue
        chinese = sum(1 for ch in s if '\u4e00' <= ch <= '\u9fff')
        repl = s.count('\ufffd')
        # score favors more Chinese characters and fewer replacement chars
        score = chinese - repl*5
        if score > best_score:
            best_score = score
            best = enc
        if chinese > 0 and repl == 0:
            return enc
    return best or 'gbk'


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base, FILE_REL)
    if not os.path.exists(path):
        print('ERROR: target file not found:', path)
        sys.exit(2)
    with open(path, 'rb') as f:
        b = f.read()
    enc = detect_encoding(b)
    print('Detected encoding:', enc)
    # If already valid UTF-8, do nothing
    try:
        b.decode('utf-8')
        print('File is valid UTF-8 already; no change made.')
        return
    except Exception:
        pass
    try:
        s = b.decode(enc)
    except Exception:
        s = b.decode(enc, errors='replace')
    # Overwrite in-place as UTF-8
    with open(path, 'wb') as f:
        f.write(s.encode('utf-8'))
    print('Converted to UTF-8 and overwritten:', path)

if __name__ == '__main__':
    main()
