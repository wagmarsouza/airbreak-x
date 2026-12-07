#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate README.md, tools/base_allocation.json and listing/injected_code.lst.

    python gen_docs.py

The prose comes from tools/README.template.md; every table and code block marked {{NAME}} in it is
computed here from the images (paths: tools/sources.json), patch.json, listing/regions.tsv and the
patcher log kept in src/reproduction/.  verify_docs.py re-checks the result.  Needs "capstone".
"""
import binascii, hashlib, json, os, re, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = 0x08000000
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
src = json.load(open(os.path.join(HERE, 'sources.json'), encoding='utf-8'))
patch = json.load(open(os.path.join(ROOT, 'patch.json'), encoding='utf-8'))
summ = json.load(open(os.path.join(HERE, 'feature_summary.json'), encoding='utf-8'))
stock = open(src['stock'], 'rb').read()
MODELS = list(src['models'])
base = {m: open(src['models'][m]['base'], 'rb').read() for m in MODELS}
parent = {m: open(src['models'][m]['parent'], 'rb').read() for m in MODELS}
B = base['ASV']
BLOCKS = [(int(b['start'], 16), int(b['end_exclusive'], 16), b['name']) for b in summ['payload_blocks']]
DESCR = src['option_descriptions']

LATER = [   # ranges used by the two later packages (address, end exclusive, owner)
    (0x08057A78, 0x080580C8, 'Learn Targets patch'),
    (0x0805F770, 0x0805FB54, 'Full iVAPS+AutoEPAP patch'), (0x080975A4, 0x08097622, 'Full iVAPS+AutoEPAP patch'),
    (0x080998CC, 0x0809990E, 'Full iVAPS+AutoEPAP patch'),
]
FONT_CAVES = [(0x08054118, 0x080580C8), (0x0805F770, 0x0805FBAC), (0x080975A4, 0x08097624), (0x080998CC, 0x0809993C)]
TAIL = (0x080FCF00, 0x08100000)


def o(a):
    return a - BASE


def dis(img, start, end, tag):
    out = ['; image: %s' % tag]
    a = start
    while a < end:
        ins = next(md.disasm(img[o(a):o(a) + 4], a), None)
        if ins is None:
            out.append('%08X  %-9s .short' % (a, img[o(a):o(a) + 2].hex())); a += 2; continue
        out.append(('%08X  %-9s %-7s %s' % (a, ins.bytes.hex(), ins.mnemonic, ins.op_str)).rstrip()); a += ins.size
    return '```\n' + '\n'.join(out) + '\n```'


def branch_target(img, a):
    h1, h2 = struct.unpack_from('<HH', img, o(a))
    if (h1 & 0xF800) != 0xF000 or (h2 & 0x8000) != 0x8000 or (h2 & 0x5000) == 0x4000:
        return None
    s = (h1 >> 10) & 1; j1 = (h2 >> 13) & 1; j2 = (h2 >> 11) & 1
    off = (s << 24) | ((1 - (j1 ^ s)) << 23) | ((1 - (j2 ^ s)) << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
    if s:
        off -= 1 << 25
    return ('bl' if h2 & 0x4000 else 'b.w'), a + 4 + off


def block_of(addr):
    for s, e, n in BLOCKS:
        if s <= addr < e:
            return n, addr - s
    return None, None


def crc_of(img, a, n):
    return '%04x' % struct.unpack_from('>H', img, a + n - 2)[0]


def t_sha():
    rows = ['| Model | Role | File name | SHA-1 |', '|---|---|---|---|']
    for m in MODELS:
        mm = patch['models'][m]
        rows.append('| %s | input (stock) | `%s` | `%s` |' % (m, mm['input_name'], mm['input_sha1']))
        rows.append('| %s | output (base) | `%s` | `%s` |' % (m, mm['output_name'], mm['output_sha1']))
    return '\n'.join(rows)


def nd(a, b, lo=0, hi=None):
    hi = len(a) if hi is None else hi
    return sum(1 for i in range(lo, hi) if a[i] != b[i])


def t_lineage():
    rows = ['| From | To | Differing bytes | of which in the bootloader / configuration / application block |', '|---|---|---|---|']
    def row(n1, a, n2, b):
        rows.append('| %s | %s | %s | %d / %d / %d |' % (n1, n2, format(nd(a, b), ','), nd(a, b, 0, 0x4000), nd(a, b, 0x4000, 0x40000), nd(a, b, 0x40000)))
    for m in MODELS:
        row('stock', stock, '%s parent' % m, parent[m])
        row('%s parent' % m, parent[m], '%s base' % m, base[m])
        row('stock', stock, '%s base' % m, base[m])
    row('ASV parent', parent['ASV'], 'ForHer parent', parent['ForHer'])
    row('ASV base', base['ASV'], 'ForHer base', base['ForHer'])
    return '\n'.join(rows)


def t_parent_sha():
    rows = ['| Model | Parent image (not part of this folder) | SHA-1 |', '|---|---|---|']
    d = json.load(open(os.path.join(ROOT, 'src', 'parent_delta.json'), encoding='utf-8'))['models']
    for m in MODELS:
        rows.append('| %s | `%s` | `%s` |' % (m, d[m]['file_name'], d[m]['sha1']))
    return '\n'.join(rows)


def t_features():
    order = sorted(summ['features'].items(), key=lambda kv: int(kv[1]['first'], 16))
    rows = ['| Feature | Regions | Bytes in regions | First address | What it is |', '|---|---|---|---|---|']
    names = {'parent:therapy-screen-style': 'parent image: therapy-screen style byte',
             'parent:ramp-auto-option': 'parent image: Ramp Time option mask',
             'parent:per-mode-screen-hook-site': 'parent image: call sites of the per-mode therapy-screen routine',
             'parent:for-her-product-configuration': 'For Her product configuration (ForHer model only)',
             'payload:tss_mode_screen': 'parent image: per-mode therapy-screen routine',
             'patch-mop-callback-dispatcher': 'patcher finalisation: mode-change callback slot',
             'patch-variable-callbacks': 'patcher finalisation: extended variable-callback table'}
    for k, v in order:
        if k.startswith('payload:') and k != 'payload:tss_mode_screen':
            what = 'airbreak-plus payload `%s`' % k[8:]
        elif '+' in k:
            what = 'bytes written by the For Her configuration in one model and by `patch-custom-settings` in the other'
        elif k in names:
            what = names[k]
        else:
            what = 'airbreak-plus option `--%s`: %s' % (k, DESCR.get(k, '').rstrip('.'))
        rows.append('| `%s` | %d | %s | `%s` | %s |' % (k, v['regions'], format(v['bytes'], ','), v['first'], what))
    return '\n'.join(rows)


def t_blocks():
    rows = ['| Block | Address range | Bytes | Origin |', '|---|---|---|---|']
    origin = {'tss_mode_screen': 'parent image (hand-made)', 'mop_callback_dispatcher': 'airbreak-plus `patches/mop_callback_dispatcher.S`',
              'vid_spoof': 'airbreak-plus `patches/vid_spoof.c`', 'custom_menu_hooks': 'airbreak-plus `patches/custom_menu_hooks.c` + `custom_menu_hooks_entry.S`',
              'target_rh': 'airbreak-plus `patches/target_rh.c`', 'autoepap': 'airbreak-plus `patches/autoepap.c` + `patches/autoepap/*.c`'}
    for s, e, n in sorted(BLOCKS):
        rows.append('| `%s` | `0x%08X`-`0x%08X` | %d | %s |' % (n, s, e - 1, e - s, origin[n]))
    return '\n'.join(rows)


def hooks():
    log = open(os.path.join(ROOT, 'src', 'reproduction', 'patcher_verbose_ASV.log'), encoding='utf-8').read()
    out = []
    for name, site in re.findall(r'Installed hook: (.+?) at 0x([0-9A-Fa-f]{8}) -> 0x[0-9A-Fa-f]{8}', log):
        a = int(site, 16)
        bt = branch_target(B, a) if a % 2 == 0 else None
        if bt and block_of(bt[1])[0]:
            kind, tgt = bt
            raw_new = B[o(a):o(a) + 4].hex(); raw_old = stock[o(a):o(a) + 4].hex()
        else:
            w = struct.unpack_from('<I', B, o(a))[0]
            kind, tgt = 'pointer', w & ~1
            raw_new = B[o(a):o(a) + 4].hex(); raw_old = stock[o(a):o(a) + 4].hex()
        blk, off = block_of(tgt)
        out.append((a, name, kind, raw_old, raw_new, tgt, blk, off))
    # one redirection the patcher does not print as a hook
    a = 0x080D2B80
    kind, tgt = branch_target(B, a)
    blk, off = block_of(tgt)
    out.append((a, 'climate target-RH routine (not named in the log)', kind, stock[o(a):o(a) + 4].hex(), B[o(a):o(a) + 4].hex(), tgt, blk, off))
    return out


def t_hooks():
    rows = ['| Site | Upstream name of the hook | Kind | Stock bytes | Base bytes | Target in the base | Block + offset |', '|---|---|---|---|---|---|---|']
    for a, name, kind, ro, rn, tgt, blk, off in sorted(hooks()):
        rows.append('| `0x%08X` | %s | %s | `%s` | `%s` | `0x%08X` | `%s` + 0x%X |' % (a, name, kind, ro, rn, tgt, blk, off))
    return '\n'.join(rows)


def t_mop():
    s = [x for x in BLOCKS if x[2] == 'mop_callback_dispatcher'][0][0] + 20
    rows = ['| Table entry | Value | Points into |', '|---|---|---|']
    for k in range(6):
        w = struct.unpack_from('<I', B, o(s + 4 * k))[0]
        if w == 0xFFFFFFFF:
            rows.append('| `0x%08X` | `0xFFFFFFFF` | (end of list) |' % (s + 4 * k)); break
        blk, off = block_of(w & ~1)
        rows.append('| `0x%08X` | `0x%08X` | %s |' % (s + 4 * k, w, ('`%s` + 0x%X' % (blk, off)) if blk else 'stock code'))
    return '\n'.join(rows)


def t_registry():
    rows = ['| Record address | Raw bytes | Section | Flags | Variable id | Mode mask |', '|---|---|---|---|---|---|']
    a = 0x0806377E
    while True:
        raw = B[o(a):o(a) + 8]
        if raw == b'\xff' * 8:
            rows.append('| `0x%08X` | `%s` | end of registry | | | |' % (a, raw.hex())); break
        sec, fl, var, mask = struct.unpack('<BBHI', raw)
        rows.append('| `0x%08X` | `%s` | %d | `0x%02X` | `0x%03X` | `0x%08X` |' % (a, raw.hex(), sec, fl, var, mask))
        a += 8
    return '\n'.join(rows)


def runs(img, lo, hi):
    out = []; i = lo
    while i < hi:
        used = img[o(i)] != 0xFF
        j = i
        while j < hi and (img[o(j)] != 0xFF) == used:
            j += 1
        out.append([i, j, used]); i = j
    # absorb short erased gaps (< 8 bytes) that sit inside in-use data
    merged = []
    for r in out:
        if merged and not r[2] and r[1] - r[0] < 8 and r[1] < hi:
            merged[-1][1] = r[1]
        elif merged and merged[-1][2] == r[2]:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    return merged


def owner_of(a, e):
    for s, x, n in BLOCKS:
        if a < x and e > s:
            return n
    if a >= 0x080FFFFE:
        return 'application-block checksum'
    return None


def allocation():
    cuts = sorted({TAIL[0], TAIL[1]} | {x for s, e, n in BLOCKS if TAIL[0] <= s for x in (s, e)} | {x for s, e, n in LATER for x in (s, e) if TAIL[0] <= x <= TAIL[1]} | {0x080FFFFE})
    rows = []
    for a, e in zip(cuts, cuts[1:]):
        for s, x, used in runs(B, a, e):
            st_used = any(v != 0xFF for v in stock[o(s):o(x)])
            own = owner_of(s, x) if used else None
            later = [n for ls, le, n in LATER if s < le and x > ls]
            rows.append({'start': s, 'end': x, 'stock_in_use': st_used, 'base_in_use': used, 'owner': own, 'later': later[0] if later else None})
    return rows


def t_tail():
    rows = ['| Range | Bytes | Stock image | Base image | Used by a later package |', '|---|---|---|---|---|']
    for r in allocation():
        rows.append('| `0x%08X`-`0x%08X` | %d | %s | %s | %s |' % (
            r['start'], r['end'] - 1, r['end'] - r['start'], 'in use' if r['stock_in_use'] else 'erased',
            ('in use: `%s`' % r['owner'] if r['owner'] and r['owner'] != 'application-block checksum' else 'in use: ' + (r['owner'] or 'not identified')) if r['base_in_use'] else 'erased',
            r['later'] or ''))
    return '\n'.join(rows)


def t_caves():
    rows = ['| Font-storage range freed by the repack | Bytes | In the base image | Used by a later package |', '|---|---|---|---|']
    for s, e in FONT_CAVES:
        parts = []
        for a, x, used in runs(B, s, e):
            parts.append('`0x%08X`-`0x%08X` %s' % (a, x - 1, ('in use: `%s`' % owner_of(a, x)) if used else 'erased (%d bytes)' % (x - a)))
        later = '; '.join('`0x%08X`-`0x%08X` %s' % (ls, le - 1, n) for ls, le, n in LATER if s <= ls and le <= e)
        rows.append('| `0x%08X`-`0x%08X` | %d | %s | %s |' % (s, e - 1, e - s, '; '.join(parts), later))
    return '\n'.join(rows)


def t_crc():
    rows = ['| Block | Range | Checksum at | Stock | ASV base | ForHer base |', '|---|---|---|---|---|---|']
    for name, a, n in (('bootloader', 0, 0x4000), ('configuration', 0x4000, 0x3C000), ('application', 0x40000, 0xC0000)):
        rows.append('| %s | `0x%08X`-`0x%08X` | `0x%08X` | `%s` | `%s` | `%s` |' % (
            name, BASE + a, BASE + a + n - 1, BASE + a + n - 2, crc_of(stock, a, n), crc_of(base['ASV'], a, n), crc_of(base['ForHer'], a, n)))
    return '\n'.join(rows)


def t_heap():
    rows = ['| Word at | Meaning | Stock | Base |', '|---|---|---|---|']
    for a, what in ((0x08072934, 'heap start'), (0x08072938, 'heap end'), (0x08068E28, 'destructor registry start'), (0x08068E2C, 'destructor registry end')):
        rows.append('| `0x%08X` | %s | `0x%08X` | `0x%08X` |' % (a, what, struct.unpack_from('<I', stock, o(a))[0], struct.unpack_from('<I', B, o(a))[0]))
    return '\n'.join(rows)


def parent_listing():
    P = parent['ASV']
    parts = ['The routine (identical in both parent images):\n', dis(P, 0x080FCF98, 0x080FCFB8, 'base'), '']
    for a in (0x08062C64, 0x08062ED4, 0x0806317E, 0x08063318):
        s = a - 2 if a % 4 == 2 else a
        parts.append('Call site `0x%08X`, before and after:\n' % a)
        parts.append(dis(stock, a - 6, a + 4, 'stock')); parts.append(dis(B, a - 6, a + 4, 'base')); parts.append('')
    return '\n'.join(parts)


def t_parent_bytes():
    rows = ['| Address | Stock | Base | Meaning |', '|---|---|---|---|']
    for a, n, what in ((0x080084A8, 1, 'therapy-screen style byte of the product configuration'),
                       (0x0800898C, 1, 'allowed-values mask of the Ramp Time variable (adds the value Auto)')):
        rows.append('| `0x%08X` | `%s` | `%s` | %s |' % (a, stock[o(a):o(a) + n].hex(), B[o(a):o(a) + n].hex(), what))
    return '\n'.join(rows)


def write_allocation_json():
    rows = allocation()
    inj = [{'start': '0x%08X' % s, 'end_exclusive': '0x%08X' % e, 'owner': n, 'kind': 'code'} for s, e, n in sorted(BLOCKS)]
    inj.append({'start': '0x0803FF80', 'end_exclusive': '0x08040000', 'owner': 'variable-callback table and thunks (patch-variable-callbacks), ends with the configuration-block checksum', 'kind': 'table'})
    inj.append({'start': '0x0806377E', 'end_exclusive': '0x080639D4', 'owner': 'custom-menu registry and custom-settings group table, in the reclaimed Reminders page (patch-custom-settings)', 'kind': 'table'})
    free = [{'start': '0x%08X' % r['start'], 'end_exclusive': '0x%08X' % r['end'], 'bytes': r['end'] - r['start'], 'area': 'end of the application block'}
            for r in rows if not r['base_in_use'] and r['end'] - r['start'] >= 8]
    for s, e in FONT_CAVES:
        for a, x, used in runs(B, s, e):
            if not used:
                free.append({'start': '0x%08X' % a, 'end_exclusive': '0x%08X' % x, 'bytes': x - a, 'area': 'font storage freed by the repack'})
    doc = {'note': 'Flash ranges the base images use for injected code and tables, and the ranges still erased after the base. '
                   'Addresses are flash addresses. Identical for the ASV and ForHer base images.',
           'injected': inj, 'free_after_base': free,
           'used_by_later_packages': [{'start': '0x%08X' % s, 'end_exclusive': '0x%08X' % e, 'owner': n} for s, e, n in LATER],
           'upstream_allocator': 'The airbreak-plus build assigns a slot to every payload of the firmware version, enabled or not, in Makefile order, '
                                 'first in the cave at the end of the application block and then in the freed font storage. The erased gaps in the '
                                 'end-of-block cave are the slots of payloads that were not enabled. A rebuild of the base with more options enabled '
                                 'would write into those gaps. The two later packages use none of them: their code is in freed font storage that no payload '
                                 'slot of the build covers (the remainder of the first range after autoepap, and the three smaller ranges).'}
    with open(os.path.join(HERE, 'base_allocation.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, indent=1); f.write('\n')


def write_listing():
    with open(os.path.join(ROOT, 'listing', 'injected_code.lst'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('; Disassembly of the injected code blocks, taken from the ASV base image (identical in the ForHer base).\n')
        f.write('; Data embedded in the code (literal pools, tables, strings) is shown as instructions or .short where it does not decode.\n')
        for s, e, n in sorted(BLOCKS):
            f.write('\n; ===== %s  0x%08X-0x%08X  %d bytes =====\n' % (n, s, e - 1, e - s))
            a = s
            while a < e:
                ins = next(md.disasm(B[o(a):o(a) + 4], a), None)
                if ins is None:
                    f.write('%08X  %-9s .short\n' % (a, B[o(a):o(a) + 2].hex())); a += 2
                else:
                    f.write(('%08X  %-9s %-7s %s' % (a, ins.bytes.hex(), ins.mnemonic, ins.op_str)).rstrip() + '\n'); a += ins.size


def main():
    tpl = open(os.path.join(HERE, 'README.template.md'), encoding='utf-8').read()
    total_regions = len(patch['regions']); total_bytes = sum(r['length'] for r in patch['regions'])
    fill = {'SHA_TABLE': t_sha(), 'LINEAGE_TABLE': t_lineage(), 'PARENT_SHA_TABLE': t_parent_sha(), 'FEATURE_TABLE': t_features(),
            'BLOCK_TABLE': t_blocks(), 'HOOK_TABLE': t_hooks(), 'MOP_TABLE': t_mop(), 'REGISTRY_TABLE': t_registry(),
            'TAIL_TABLE': t_tail(), 'CAVE_TABLE': t_caves(), 'CRC_TABLE': t_crc(), 'HEAP_TABLE': t_heap(),
            'PARENT_LISTING': parent_listing(), 'PARENT_BYTES_TABLE': t_parent_bytes(),
            'N_REGIONS': str(total_regions), 'N_REGION_BYTES': format(total_bytes, ','),
            'N_DIFF_ASV': format(nd(stock, base['ASV']), ','), 'N_DIFF_FH': format(nd(stock, base['ForHer']), ','),
            'OPTIONS': '```\n' + open(os.path.join(ROOT, 'src', 'upstream_options.txt'), encoding='ascii').read().strip() + '\n```'}
    for k, v in fill.items():
        assert '{{%s}}' % k in tpl, 'template lacks {{%s}}' % k
        tpl = tpl.replace('{{%s}}' % k, v)
    left = re.findall(r'\{\{[A-Z_]+\}\}', tpl)
    assert not left, left
    with open(os.path.join(ROOT, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(tpl)
    write_allocation_json(); write_listing()
    print('README.md, tools/base_allocation.json and listing/injected_code.lst written')


if __name__ == '__main__':
    main()
