# -*- coding: utf-8 -*-
"""
Analyze file byte by byte to identify encoding issues and repair.
"""
import os

FILE_REL = os.path.join('Test_nav1s_tdms_conver_csv', 'lvbo', 'gps.lis')

def analyze_and_repair():
    base = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base, FILE_REL)
    if not os.path.exists(path):
        print('ERROR: target file not found:', path)
        return

    with open(path, 'rb') as f:
        b = f.read()

    print('File byte content:', b[:100])  # Print first 100 bytes for analysis

    try:
        # Attempt decoding with GB18030
        s = b.decode('gb18030', errors='replace')
        print('Decoded content preview:', s[:100])
        # Save as UTF-8
        with open(path, 'w', encoding='utf-8') as f:
            f.write(s)
        print('File successfully repaired and saved as UTF-8.')
    except Exception as e:
        print('ERROR during repair:', e)

if __name__ == '__main__':
    analyze_and_repair()