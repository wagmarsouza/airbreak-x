#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate README.md and the listing/ files from README.template.md, patch.json and the images.

    python gen_docs.py

Every address, byte string and disassembly line that ends up in README.md inside a table or a
code block is read from the images at generation time (image paths: tools/annotations.json).
Needs the Python package "capstone".  verify_docs.py re-checks the result independently.
"""
import binascii, hashlib, json, os, re, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = 0x08000000
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
ann = json.load(open(os.path.join(HERE, 'annotations.json'), encoding='utf-8'))
patch = json.load(open(os.path.join(ROOT, 'patch.json'), encoding='utf-8'))
IMG = {m: {'base': open(v['input'], 'rb').read(), 'patched': open(v['output'], 'rb').read()} for m, v in ann['models'].items()}
REGIONS = [(int(r['address'], 16), r['length'], r) for r in patch['regions']]


def o(a):
    return a - BASE


def same_in_both_models(side, a, n):
    vals = {IMG[m][side][o(a):o(a) + n] for m in IMG}
    assert len(vals) == 1, 'models differ at %08X' % a
    return next(iter(vals))


def dis_lines(side, start, end, words=(), mark=True):
    """Linear disassembly of [start, end) of the given side; addresses in 'words' are 32-bit data."""
    data = same_in_both_models(side, start, end - start + 4)
    out = []
    pc = start
    while pc < end:
        if pc in words:
            w = struct.unpack_from('<I', data, pc - start)[0]
            out.append((pc, data[pc - start:pc - start + 4], '.word', '0x%08X' % w))
            pc += 4
            continue
        ins = next(md.disasm(data[pc - start:pc - start + 4], pc), None)
        if ins is None:
            out.append((pc, data[pc - start:pc - start + 2], '.short', '0x%04X' % struct.unpack_from('<H', data, pc - start)[0]))
            pc += 2
            continue
        out.append((pc, bytes(ins.bytes), ins.mnemonic, ins.op_str))
        pc += ins.size
    res = []
    for a, b, m, ops in out:
        changed = mark and any(a < ra + rn and ra < a + len(b) for ra, rn, _ in REGIONS)
        res.append('%08X  %-8s  %-7s %s%s' % (a, b.hex(), m, ops, '   <== changed' if changed else ''))
    return res


def block(side, start, end, words=(), mark=True):
    title = '; image: %s' % side
    return '```\n' + '\n'.join([title] + dis_lines(side, start, end, words, mark)) + '\n```'


def site(start, end):
    return ('Before (base image):\n\n' + block('base', start, end) + '\n\nAfter (patched image):\n\n' + block('patched', start, end))


def region_bytes(r, side, model):
    a = int(r['address'], 16)
    return IMG[model]['base' if side == 'old' else 'patched'][o(a):o(a) + r['length']]


def region_table():
    rows = ['| # | Region id | Address | Bytes | Kind | Original bytes | New bytes |', '|---|---|---|---|---|---|---|']
    for i, (a, n, r) in enumerate(REGIONS, 1):
        old = {region_bytes(r, 'old', m) for m in IMG}; new = {region_bytes(r, 'new', m) for m in IMG}
        assert len(old) == 1 and len(new) == 1, 'region differs between models: %s' % r['id']
        old = next(iter(old)); new = next(iter(new))
        if n <= 16:
            so, sn = '`%s`' % old.hex(), '`%s`' % new.hex()
        else:
            assert set(old) == {0xFF}
            so = 'erased flash (`ff` x %d)' % n
            sn = '`%s`, SHA-1 `%s`' % (r['new']['file'], hashlib.sha1(new).hexdigest())
            assert open(os.path.join(ROOT, r['new']['file']), 'rb').read() == new
        rows.append('| %d | `%s` | `0x%08X` | %d | %s | %s | %s |' % (i, r['id'], a, n, r['kind'], so, sn))
    return '\n'.join(rows)


def crc_table():
    rows = ['| Block | Range | CRC stored at | ASV base | ASV patched | ForHer base | ForHer patched |', '|---|---|---|---|---|---|---|']
    for name, (s, n) in zip(('BLX', 'CCX', 'CDX'), patch['crc_blocks']):
        s = int(s, 16); n = int(n, 16); c = s + n - 2
        cells = []
        for m in ('ASV', 'ForHer'):
            for side in ('base', 'patched'):
                d = IMG[m][side]
                assert binascii.crc_hqx(d[s:s + n], 0xFFFF) == 0
                assert binascii.crc_hqx(d[s:c], 0xFFFF) == struct.unpack_from('>H', d, c)[0]
                cells.append('`%s`' % d[c:c + 2].hex())
        rows.append('| %s | `0x%08X`-`0x%08X` | `0x%08X` | %s |' % (name, BASE + s, BASE + s + n - 1, BASE + c, ' | '.join(cells)))
    return '\n'.join(rows)


def sha_table():
    rows = ['| Model | Role | File name | SHA-1 |', '|---|---|---|---|']
    for m, v in patch['models'].items():
        for role, k in (('input (base)', 'input'), ('output (patched)', 'output')):
            d = IMG[m]['base' if k == 'input' else 'patched']
            assert hashlib.sha1(d).hexdigest() == v[k + '_sha1']
            rows.append('| %s | %s | `%s` | `%s` |' % (m, role, v[k + '_name'], v[k + '_sha1']))
    return '\n'.join(rows)


def registry_table():
    FLAGS = {1: 'numeric', 2: 'heading', 4: 'page', 8: 'show units'}
    rows = ['| Record address | Raw bytes (patched image) | Section | Flags | Variable id | Mode mask |', '|---|---|---|---|---|---|']
    a = 0x0806377E
    while True:
        rec = same_in_both_models('patched', a, 8)
        if rec[0] == 0xFF:
            rows.append('| `0x%08X` | `%s` | end of registry | | | |' % (a, rec.hex()))
            break
        sec, fl, var, mask = struct.unpack('<BBHI', rec)
        base_rec = same_in_both_models('base', a, 8)
        note = ' (was %d in the base image)' % base_rec[0] if base_rec[0] != sec else ''
        fl_s = ' + '.join(v for k, v in FLAGS.items() if fl & k) or 'text or choice'
        rows.append('| `0x%08X` | `%s` | %d%s | `0x%02X` %s | `0x%03X` | `0x%08X` |' % (a, rec.hex(), sec, note, fl, fl_s, var, mask))
        a += 8
    return '\n'.join(rows)


def tail_map():
    rows = ['| Range | Bytes | Base image | Patched image |', '|---|---|---|---|']
    marks = sorted({0x080FCF00, 0x08100000} | {x for a, n, r in REGIONS if a >= 0x080FF000 for x in (a, a + n)})
    # non-erased runs (16-byte granularity) in either image
    def runs(d):
        i = o(0x080FCF00); res = []
        while i < len(d):
            if d[i] != 0xFF:
                j = i
                while j < len(d) and not all(x == 0xFF for x in d[j:j + 16]):
                    j += 1
                res.append((BASE + i, BASE + j)); i = j
            else:
                i += 1
        return res
    edges = set(marks)
    for side in ('base', 'patched'):
        for s, e in runs(IMG['ASV'][side]):
            assert (s, e) in runs(IMG['ForHer'][side])
            edges.update((s, e))
    # a region is one unit even if it happens to end in 0xFF bytes
    edges = sorted(x for x in edges if not any(a < x < a + n for a, n, _ in REGIONS))
    for s, e in zip(edges, edges[1:]):
        def state(side):
            d = same_in_both_models(side, s, e - s)
            return 'erased' if set(d) == {0xFF} else 'in use'
        b, p = state('base'), state('patched')
        tag = ''
        for a, n, r in REGIONS:
            if a == s and a + n == e:
                tag = ' (`%s`)' % r['id']
                p = 'in use'
        if e - s == 2 and s == 0x080FFFFE:
            tag = ' (CDX block CRC)'
        rows.append('| `0x%08X`-`0x%08X` | %d | %s | %s%s |' % (s, e - 1, e - s, b, p, tag))
    return '\n'.join(rows)


def listing_injected():
    L = ['Injected code as present in the patched image (identical in the ASV and ForHer images).',
         'Generated by tools/gen_docs.py from the image; labels are the symbols of the sources in src/.', '']
    def emit(title, start, end, labels, words=()):
        L.append('; ' + '-' * 70)
        L.append('; %s   0x%08X-0x%08X (%d bytes)' % (title, start, end - 1, end - start))
        for line in dis_lines('patched', start, end, words, mark=False):
            a = int(line[:8], 16)
            if a in labels:
                L.append('%s:' % labels[a])
            L.append('    ' + line)
        L.append('')
    emit('src/height_section5.s', 0x080FF5D0, 0x080FF5D4, {0x080FF5D0: 'height_section5_stub'})
    emit('src/divider_top_gate.s', 0x080FF664, 0x080FF674, {0x080FF664: 'divider_top_gate'})
    emit('src/divider_bottom_gate.s', 0x080FF6A0, 0x080FF6CA, {0x080FF6A0: 'divider_bottom_gate'})
    b = 0x080FF6D0
    emit('src/block_selection.s', b, b + 260, {b: 'stub1', b + 0x16: 'is_ro', b + 0x30: 'last_ro', b + 0x60: 'stub2', b + 0xBA: 'sel_r7',
                                              b + 0xC8: 'stub3', b + 0xF4: 'literal_pool'}, words=range(b + 0xF4, b + 260, 4))
    p = 0x080FF7D4
    emit('src/live_preview.s', p, p + 316, {p: 'stub_get', p + 0x58: 'stub_step', p + 0x6E: 'stub_state', p + 0x8A: 'is_tva', p + 0xA4: 'ro_kind',
                                           p + 0xBE: 'get_list', p + 0xD2: 'refresh_ro', p + 0x11C: 'literal_pool'}, words=range(p + 0x11C, p + 316, 4))
    emit('COPY_MV: relocated copy of stock 0x080770B4-0x0807712B plus epilogue', 0x080FF910, 0x080FF98E, {0x080FF910: 'COPY_MV'})
    emit('COPY_VT: relocated copy of stock 0x080771FA-0x08077285', 0x080FF992, 0x080FFA1E, {0x080FF992: 'COPY_VT'})
    emit('COPY_VK: relocated copy of stock 0x080774A4-0x080775B7', 0x080FFA20, 0x080FFB34, {0x080FFA20: 'COPY_VK', 0x080FFB30: 'literal'},
         words=(0x080FFB30,))
    return '\n'.join(L) + '\n'


def render(template):
    def repl(m):
        args = m.group(1).split()
        cmd = args[0]
        if cmd == 'REGION_TABLE': return region_table()
        if cmd == 'CRC_TABLE': return crc_table()
        if cmd == 'SHA_TABLE': return sha_table()
        if cmd == 'REGISTRY_TABLE': return registry_table()
        if cmd == 'TAIL_MAP': return tail_map()
        if cmd == 'SITE': return site(int(args[1], 16), int(args[2], 16))
        if cmd == 'DIS': return block(args[1], int(args[2], 16), int(args[3], 16), words=[int(x, 16) for x in args[4:]], mark=False)
        raise ValueError(m.group(0))
    return re.sub(r'\{\{([^}]+)\}\}', repl, template)


if __name__ == '__main__':
    tpl = open(os.path.join(HERE, 'README.template.md'), encoding='utf-8').read()
    open(os.path.join(ROOT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(render(tpl))
    os.makedirs(os.path.join(ROOT, 'listing'), exist_ok=True)
    open(os.path.join(ROOT, 'listing', 'injected_code.lst'), 'w', encoding='utf-8', newline='\n').write(listing_injected())
    print('README.md and listing/injected_code.lst written')
