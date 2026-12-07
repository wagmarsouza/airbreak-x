#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate tools/annotations.json (the input of make_patch.py) and listing/regions.tsv for the
stock -> base patch: every differing byte is assigned to a feature, and bytes are grouped into regions.

    python make_annotations.py <sources.json> <output folder>

sources.json gives the image paths and the two attribution files written by attribute.py (which
option of the airbreak-plus patcher wrote which bytes when the patcher was re-run on the parent
image).  A byte is labelled, in this order of precedence:
  1. payload:<name>   if it lies in one of the payload blocks found in the base image;
  2. <patcher option> if the re-run of the patcher changed that byte (last option that wrote it);
  3. parent:<what>    if the parent image already differs from stock at that byte;
  4. unattributed     otherwise.
"""
import json, os, struct, sys

BASE = 0x08000000

# Blocks of injected code found in the base images (address, length, name).
PAYLOADS = [
    (0x080FCF98, 32, 'tss_mode_screen'),
    (0x080FCFB8, 44, 'mop_callback_dispatcher'),
    (0x080FD498, 152, 'vid_spoof'),
    (0x080FF228, 936, 'custom_menu_hooks'),
    (0x080FFCC4, 62, 'target_rh'),
    (0x08054238, None, 'autoepap'),          # length measured from the image
]

FONT_CAVES = [(0x54118, 0x580C8), (0x5F770, 0x5FBAC), (0x975A4, 0x97624), (0x998CC, 0x9993C)]   # file offsets

PARENT_LABELS = [   # (address, length, label) for the bytes in which the parent image differs from stock
    (0x080084A8, 1, 'parent:therapy-screen-style'),
    (0x0800898C, 1, 'parent:ramp-auto-option'),
    (0x08062C64, 3, 'parent:per-mode-screen-hook-site'),
    (0x08062ED4, 3, 'parent:per-mode-screen-hook-site'),
    (0x0806317E, 3, 'parent:per-mode-screen-hook-site'),
    (0x08063318, 3, 'parent:per-mode-screen-hook-site'),
]

TITLES = {
    'parent:therapy-screen-style': 'Parent image: therapy-screen style byte',
    'parent:ramp-auto-option': 'Parent image: Ramp Time option mask (adds Auto)',
    'parent:per-mode-screen-hook-site': 'Parent image: call site redirected to the per-mode therapy-screen routine',
    'parent:for-her-product-configuration': 'For Her product configuration (CCX data of the AutoSet For Her image)',
    'payload:tss_mode_screen': 'Parent image: per-mode therapy-screen routine (32 bytes of code)',
    'payload:mop_callback_dispatcher': 'airbreak-plus payload mop_callback_dispatcher (code + handler table)',
    'payload:vid_spoof': 'airbreak-plus payload vid_spoof',
    'payload:custom_menu_hooks': 'airbreak-plus payload custom_menu_hooks (custom-menu framework)',
    'payload:target_rh': 'airbreak-plus payload target_rh',
    'payload:autoepap': 'airbreak-plus payload autoepap (code and data, in the font area freed by the font repack)',
    'unattributed': 'Not matched to a patcher option by the re-run',
}


def ranges_to_set(ranges):
    s = set()
    for a, b in ranges:
        s.update(range(a, b))
    return s


def main(src_path, out_dir):
    src = json.load(open(src_path, encoding='utf-8'))
    stock = open(src['stock'], 'rb').read()
    models = list(src['models'])
    img = {m: open(src['models'][m]['base'], 'rb').read() for m in models}
    parent = {m: open(src['models'][m]['parent'], 'rb').read() for m in models}
    attr = {m: json.load(open(src['models'][m]['attribution'], encoding='utf-8')) for m in models}
    descr = src.get('option_descriptions', {})

    # payload extents
    pay = []
    for a, n, name in PAYLOADS:
        off = a - BASE
        if n is None:
            end = off
            b = img[models[0]]
            while not all(x == 0xFF for x in b[end:end + 64]):
                end += 1
            while b[end - 1] == 0xFF:
                end -= 1
            n = (end - off + 3) & ~3
        pay.append((off, off + n, name))

    label = {m: {} for m in models}
    for m in models:
        b = img[m]
        diff = [i for i in range(len(stock)) if stock[i] != b[i] and i not in (0x3FFE, 0x3FFF, 0x3FFFE, 0x3FFFF, 0xFFFFE, 0xFFFFF)]
        opt_of = {}
        for opt, rs in attr[m].items():                 # dict order = order the options ran
            for a, e in rs:
                for i in range(a, e):
                    opt_of[i] = opt
        par = {}
        for a, n, lab in PARENT_LABELS:
            for i in range(a - BASE, a - BASE + n):
                par[i] = lab
        for i in diff:
            lab = None
            for a, e, name in pay:
                if a <= i < e:
                    lab = 'payload:' + name
            if lab is None and any(s <= i < e for s, e in FONT_CAVES):
                lab = 'patch-font-repack'            # freed font storage outside the payload block
            if lab is None and i in opt_of:
                lab = opt_of[i]
            if lab is None and parent[m][i] != stock[i]:
                lab = par.get(i, 'parent:for-her-product-configuration')
            label[m][i] = lab or 'unattributed'

    # union of differing offsets; a byte must carry the same label in every model that changes it
    allo = sorted(set().union(*[set(label[m]) for m in models]))
    lab_of = {}
    for i in allo:
        labs = {label[m][i] for m in models if i in label[m]}
        lab_of[i] = sorted(labs)[0] if len(labs) == 1 else '+'.join(sorted(labs))

    regions = []
    for i in allo:
        gap = 64 if lab_of[i] in ('patch-font-repack', 'parent:for-her-product-configuration') else 4
        if regions and regions[-1][2] == lab_of[i] and i - regions[-1][1] <= gap and \
                not any(k in lab_of for k in range(regions[-1][1], i)) and (i < 0x40000) == (regions[-1][0] < 0x40000):
            regions[-1][1] = i + 1
        else:
            regions.append([i, i + 1, lab_of[i]])

    # payload blocks become one region each, covering the whole block
    out = []
    counters = {}
    done_payload = set()
    for a, e, lab in regions:
        if lab.startswith('payload:'):
            name = lab[8:]
            if name in done_payload:
                continue
            done_payload.add(name)
            pa, pe = [(x, y) for x, y, n in pay if n == name][0]
            first = min(i for i in allo if pa <= i < pe); last = max(i for i in allo if pa <= i < pe) + 1
            out.append({'id': 'payload_' + name, 'address': '0x%08X' % (BASE + first), 'length': last - first, 'kind': 'payload',
                        'title': TITLES[lab], 'file': 'payload/%s.bin' % name, 'feature': lab})
            continue
        slug = lab.replace('patch-', '').replace('parent:', 'parent_').replace(':', '_').replace('-', '_').replace('+', '__')
        counters[slug] = counters.get(slug, 0) + 1
        kind = 'data' if (a < 0x40000 or lab == 'patch-font-repack') else 'code'
        if '+' in lab:
            title = 'Written by both: ' + ' and '.join(TITLES.get(x, 'airbreak-plus ' + x) for x in lab.split('+'))
        else:
          title = TITLES.get(lab) or ('airbreak-plus %s: %s' % (lab, descr.get(lab, '').rstrip('.')) if lab in descr else 'airbreak-plus ' + lab)
        r = {'id': '%s_%04d' % (slug, counters[slug]), 'address': '0x%08X' % (BASE + a), 'length': e - a, 'kind': kind,
             'title': title, 'feature': lab}
        same_new = len({img[m][a:e] for m in models}) == 1
        if e - a >= 256 and same_new:
            r['file'] = 'data/%s.bin' % r['id']
        out.append(r)
    out.sort(key=lambda r: int(r['address'], 16))

    ann = {'name': src['name'], 'description': src['description'],
           'models': {m: {'input': src['stock'], 'output': src['models'][m]['base']} for m in models},
           'regions': [{k: v for k, v in r.items() if k != 'feature'} for r in out]}
    os.makedirs(os.path.join(out_dir, 'tools'), exist_ok=True)
    os.makedirs(os.path.join(out_dir, 'listing'), exist_ok=True)
    with open(os.path.join(out_dir, 'tools', 'annotations.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(ann, f, ensure_ascii=False, indent=1); f.write('\n')
    with open(os.path.join(out_dir, 'listing', 'regions.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('address\tlength\tfeature\tid\n')
        for r in out:
            f.write('%s\t%d\t%s\t%s\n' % (r['address'], r['length'], r['feature'], r['id']))
    # summary
    summ = {}
    for r in out:
        s = summ.setdefault(r['feature'], [0, 0, 1 << 32, 0])
        s[0] += 1; s[1] += r['length']; s[2] = min(s[2], int(r['address'], 16)); s[3] = max(s[3], int(r['address'], 16) + r['length'])
    with open(os.path.join(out_dir, 'tools', 'feature_summary.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'features': {k: {'regions': v[0], 'bytes': v[1], 'first': '0x%08X' % v[2], 'end_exclusive': '0x%08X' % v[3]} for k, v in summ.items()},
                   'payload_blocks': [{'start': '0x%08X' % (BASE + a), 'end_exclusive': '0x%08X' % (BASE + e), 'name': n} for a, e, n in pay]},
                  f, indent=1)
    for k, v in sorted(summ.items(), key=lambda kv: -kv[1][1]):
        print('%-48s %4d regions %6d bytes  0x%08X..0x%08X' % (k, v[0], v[1], v[2], v[3]))
    print('total regions', len(out))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
