#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Re-run the airbreak-plus patcher and measure how closely it reproduces a base image.

    python reproduce.py <airbreak-plus checkout at 8bdccf4> <stock image> <ASV|ForHer> <work folder>

What it does (nothing outside <work folder> and the checkout's build/ folder is written):
  1. builds the "parent" image of the chosen model from the stock image with parent_delta.json (the
     hand-made changes that the base images inherited; see README section 3) and checks its SHA-1;
  2. checks that the checkout's code-cave table starts the 0401 tail cave at 0x080FCFB8 (the parent
     image keeps 32 bytes of its own code at 0x080FCF98) and builds the payloads without GNU make
     (build_payloads_0401.py);
  3. runs the patcher on the parent with the option set in upstream_options.txt, recording which
     option wrote which bytes (attribute.py);
  4. builds the real base image with ../apply_patch.py and compares.

The comparison is reported in three parts: bytes inside the injected payload blocks, bytes outside
them that hold an address inside a payload block (branch offsets, pointers), and everything else.
An exact reproduction of the third part is what establishes the origin of the base images; the
first two depend on the compiler that built the payloads.
Needs: git-free checkout is fine; arm-none-eabi-gcc/ld/objcopy/nm/objdump, awk, Python 3.
"""
import hashlib, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = 0x08000000
CAVES = [(0x54118, 0x580C8), (0xFCF98, 0xFFFFE)]      # font cave used for payloads, tail cave (file offsets)
SID = range(0x4000A, 0x40010)                          # build-identity suffix of the software ID
CRC = (0x3FFE, 0x3FFF, 0x3FFFE, 0x3FFFF, 0xFFFFE, 0xFFFFF)


def main(repo, stock_path, model, work):
    repo = os.path.abspath(repo); work = os.path.abspath(work)
    os.makedirs(work, exist_ok=True)
    sys.path.insert(0, ROOT)
    import apply_patch as ap
    ap.HERE = ROOT
    p = ap.load_patch()
    stock = open(stock_path, 'rb').read()
    assert hashlib.sha1(stock).hexdigest() == p['models'][model]['input_sha1'], 'not the stock image of this patch'
    base = ap.transform(p, stock, model, 'old', 'new')
    assert hashlib.sha1(base).hexdigest() == p['models'][model]['output_sha1']

    delta = json.load(open(os.path.join(HERE, 'parent_delta.json'), encoding='utf-8'))['models'][model]
    parent = bytearray(stock)
    for off, hexbytes in delta['ranges']:
        raw = bytes.fromhex(hexbytes)
        parent[int(off, 16):int(off, 16) + len(raw)] = raw
    assert hashlib.sha1(parent).hexdigest() == delta['sha1'], 'parent image does not have the recorded sha1'
    parent_path = os.path.join(work, 'parent_%s.bin' % model)
    open(parent_path, 'wb').write(parent)
    print('parent image: sha1 %s, %d bytes differ from stock' % (hashlib.sha1(parent).hexdigest(),
                                                               sum(1 for a, b in zip(stock, parent) if a != b)))

    caves = open(os.path.join(repo, 'patches', 's10_code_caves.tsv'), encoding='ascii').read()
    if not any(l.split()[:3] == ['0401', 'cdx', '0x080FCFB8'] for l in caves.splitlines() if l and not l.startswith('#')):
        raise SystemExit('edit patches/s10_code_caves.tsv in the checkout first: the 0401 row that starts at\n'
                         '0x080FCF98 must start at 0x080FCFB8 (see s10_code_caves_0401.diff)')
    subprocess.check_call([sys.executable, os.path.join(HERE, 'build_payloads_0401.py'), repo], stdout=subprocess.DEVNULL)
    opts = open(os.path.join(HERE, 'upstream_options.txt'), encoding='ascii').read().split()
    out_path = os.path.join(work, 'patcher_%s.bin' % model)
    js = os.path.join(work, 'attribution_%s.json' % model)
    subprocess.check_call([sys.executable, os.path.join(HERE, 'attribute.py'), repo, parent_path, out_path, js] + opts,
                          stdout=open(os.path.join(work, 'patcher_%s.log' % model), 'w'))
    ours = open(out_path, 'rb').read()

    in_payload = addr = sid = other = 0
    for i in range(len(base)):
        if ours[i] == base[i] or i in CRC:
            continue
        if any(a <= i < e for a, e in CAVES):
            in_payload += 1
        elif i in SID:
            sid += 1
        else:
            w = i & ~1
            cands = [int.from_bytes(base[k:k + 4], 'little') & ~1 for k in (i & ~3,)]
            is_ptr = any(any(BASE + a <= c < BASE + e for a, e in CAVES) for c in cands)
            is_bl = False
            for k in (w - 2, w):
                h1 = int.from_bytes(base[k:k + 2], 'little'); h2 = int.from_bytes(base[k + 2:k + 4], 'little')
                if (h1 & 0xF800) == 0xF000 and (h2 & 0x8000) == 0x8000:
                    s = (h1 >> 10) & 1; j1 = (h2 >> 13) & 1; j2 = (h2 >> 11) & 1
                    off = (s << 24) | ((1 - (j1 ^ s)) << 23) | ((1 - (j2 ^ s)) << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
                    if s:
                        off -= 1 << 25
                    t = BASE + k + 4 + off
                    is_bl |= any(BASE + a <= t < BASE + e for a, e in CAVES)
            if is_ptr or is_bl:
                addr += 1
            else:
                other += 1
                print('  unexplained difference at 0x%08X: patcher %02x, base %02x' % (BASE + i, ours[i], base[i]))
    total = sum(1 for a, b in zip(parent, base) if a != b)
    print('%s: the base differs from its parent in %d bytes' % (model, total))
    print('  differences between the patcher output and the base:')
    print('    inside the payload caves (compiler-dependent code)        %6d' % in_payload)
    print('    addresses of payload code held outside the caves          %6d' % addr)
    print('    build-identity suffix of the software ID (0x0804000A)     %6d' % sid)
    print('    anything else                                             %6d' % other)
    return 0 if other == 0 else 1


if __name__ == '__main__':
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    sys.exit(main(*sys.argv[1:]))
