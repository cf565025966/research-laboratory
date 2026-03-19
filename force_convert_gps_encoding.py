# -*- coding: utf-8 -*-
"""
Force re-decode the file using GBK and save as UTF-8.
"""
import os

FILE_REL = os.path.join('Test_nav1s_tdms_conver_csv', 'lvbo', 'gps.lis')

def main():
    base = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base, FILE_REL)
    if not os.path.exists(path):
        print('ERROR: target file not found:', path)
        return
    try:
        with open(path, 'rb') as f:
            b = f.read()
        # Force decode with GBK
        s = b.decode('gbk', errors='replace')
        # Save as UTF-8
        with open(path, 'w', encoding='utf-8') as f:
            f.write(s)
        print('File successfully re-encoded to UTF-8:', path)
    except Exception as e:
        print('ERROR:', e)

if __name__ == '__main__':
    main()