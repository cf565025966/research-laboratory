# -*- coding: utf-8 -*-
"""
Advanced retry: Detect encoding line by line and save as UTF-8.
"""
import os

FILE_REL = os.path.join('Test_nav1s_tdms_conver_csv', 'lvbo', 'gps.lis')
ENCODINGS = ['gb18030', 'utf-16', 'utf-16le', 'utf-16be', 'latin1', 'cp1252']

def detect_and_convert():
    base = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base, FILE_REL)
    if not os.path.exists(path):
        print('ERROR: target file not found:', path)
        return

    with open(path, 'rb') as f:
        b = f.read()

    for enc in ENCODINGS:
        try:
            print(f'Trying encoding: {enc}')
            lines = b.decode(enc).splitlines()
            # Save as UTF-8
            with open(path, 'w', encoding='utf-8') as f:
                for line in lines:
                    f.write(line + '\n')
            print('File successfully re-encoded to UTF-8 using:', enc)
            return
        except Exception as e:
            print(f'Failed with encoding {enc}:', e)

    print('ERROR: All encoding attempts failed.')

if __name__ == '__main__':
    detect_and_convert()