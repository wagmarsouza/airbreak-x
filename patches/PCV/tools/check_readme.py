# -*- coding: utf-8 -*-
"""Check a patch README against the images.
usage: check_readme.py <README.md> <in_ASV> <out_ASV> <in_ForHer> <out_ForHer>
 - every 'ADDR  hexbytes' pair found in a code block must match the input or the output image at ADDR
   (both models are checked; a pair has to match in both);
 - every table row '| `0xADDR` | n | `id` | `hex` | `hex` |' must match input (before) and output (after);
 - prints the CRC bytes and the diff counts for copying into the text.
"""
import re, sys
BASE = 0x08000000
readme = open(sys.argv[1], encoding='utf-8').read()
img = {'ASV': (open(sys.argv[2], 'rb').read(), open(sys.argv[3], 'rb').read()),
       'ForHer': (open(sys.argv[4], 'rb').read(), open(sys.argv[5], 'rb').read())}
bad = 0
blocks = re.findall(r'```\n(.*?)```', readme, re.S)
pairs = []
for b in blocks:
    pairs += re.findall(r'\b(08[0-9A-Fa-f]{6})  ((?:[0-9a-f]{2} ?)+)(?=\s)', b)
n_in = n_out = 0
for a, h in pairs:
    addr = int(a, 16); raw = bytes.fromhex(h.replace(' ', ''))
    for m, (i, o) in img.items():
        mi = i[addr - BASE:addr - BASE + len(raw)] == raw
        mo = o[addr - BASE:addr - BASE + len(raw)] == raw
        if not (mi or mo):
            bad += 1; print('MISMATCH code line %s %s (%s)' % (a, h, m))
        elif m == 'ASV':
            n_in += mi; n_out += mo
print('code lines checked: %d (match input %d, match output %d)' % (len(pairs), n_in, n_out))
rows = re.findall(r'\| `0x(08[0-9A-Fa-f]{6})` \| (\d+) \| `[^`]+` \| `([0-9a-f]+)`(?: × \d+)? \| `([^`]+)` \|', readme)
for a, n, old, new in rows:
    addr = int(a, 16); n = int(n)
    for m, (i, o) in img.items():
        ob = i[addr - BASE:addr - BASE + n]
        if old == 'ff' and n > 8:
            ok_old = ob == b'\xff' * n
        else:
            ok_old = ob.hex() == old
        ok_new = True if '/' in new else o[addr - BASE:addr - BASE + n].hex() == new
        if not (ok_old and ok_new):
            bad += 1; print('MISMATCH table row %s (%s): old %s new %s' % (a, m, ok_old, ok_new))
print('table rows checked: %d' % len(rows))
for m, (i, o) in img.items():
    d = [k for k in range(len(i)) if i[k] != o[k]]
    crc = [k for k in d if k in (0x3FFE, 0x3FFF, 0x3FFFE, 0x3FFFF, 0xFFFFE, 0xFFFFF)]
    print('%s: %d bytes differ, of which %d checksum bytes; CRCs in %s %s %s -> out %s %s %s' % (
        m, len(d), len(crc), i[0x3FFE:0x4000].hex(), i[0x3FFFE:0x40000].hex(), i[0xFFFFE:0x100000].hex(),
        o[0x3FFE:0x4000].hex(), o[0x3FFFE:0x40000].hex(), o[0xFFFFE:0x100000].hex()))
# every 4-hex CRC value quoted as `xxxx` in a row that mentions an arrow
for m in re.findall(r'`([0-9a-f]{4})` → `([0-9a-f]{4})`', readme):
    found = any(i[k:k + 2].hex() == m[0] and o[k:k + 2].hex() == m[1] for (i, o) in img.values() for k in (0x3FFE, 0x3FFFE, 0xFFFFE))
    if not found:
        bad += 1; print('MISMATCH crc pair', m)
print('RESULT:', 'OK' if not bad else '%d problem(s)' % bad)
