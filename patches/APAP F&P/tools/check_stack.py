#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check that the Mode APAP F&P patch coexists with the packages it is stacked on.

    python check_stack.py            (run from anywhere; reads only patch.json files and payload files)

For each of the two variants (., from_v26) and each model it rebuilds the chain of
packages behind the variant's input image by following SHA-1s (the package whose output is this input, then the
one behind that, down to the stock image) among every patch.json found in the parent "Patches" folder. Then:
  1. no byte of the Mode APAP F&P injected code is touched by any region of any package of the chain, and no
     Mode APAP F&P region touches a byte of an injected block (kind "payload") of the chain;
  2. no Mode APAP F&P byte lies in the airbreak-plus payload area 0x080FCF98-0x080FFFFE, in the other code caves
     that airbreak-plus lists for firmware 0401, or in the ranges reserved for this project's packages
     (airbreak-plus_code_caves_0401.diff);
  3. the injected code, the new strings and the Mode option records only replace erased flash (0xFF) of the input image;
  4. the three hook instructions branch into the injected code (the method-table pointers are checked by
     src/build_payload.py);
  5. sites that a package of the chain also wrote are listed (they are expected: descriptor bytes that the base
     package cleared when it reclaimed the two variables, the Mode descriptor and the creation of the Mode row,
     which the Mode PCV package changed before, the list capacity that several packages raised, the end of the
     menu registry, where each package appends its records, and the pointers and the registry record that the
     APAP Lowenstein and KairosPAP packages wrote and this package chains to).
Exit code 0 only if 1-4 hold for every variant and model.  Python 3 standard library only.
"""
import glob, importlib.util, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
PATCHES = os.path.dirname(PKG)
BASE = 0x08000000
VARIANTS = ['.', 'from_v26']
FORBIDDEN = [
    (0x080FCF98, 0x080FFFFE, 'airbreak-plus payload area'),
    (0x08054118, 0x080580C8, 'airbreak-plus cave 1 / Learn Targets payload'),
    (0x0805F770, 0x0805FBAC, 'airbreak-plus cave 2 / Full iVAPS+AutoEPAP and Roof 12cmH2O code'),
    (0x080975A4, 0x08097624, 'airbreak-plus cave 3 / Full iVAPS+AutoEPAP'),
    (0x080998CC, 0x0809993C, 'airbreak-plus cave 4 / Full iVAPS+AutoEPAP and Roof 12cmH2O code'),
]


def load(folder):
    spec = importlib.util.spec_from_file_location('ap_%d' % abs(hash(folder)), os.path.join(PKG, 'apply_patch.py'))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    mod.HERE = folder
    p = json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8')); p['_base'] = int(p['base_address'], 16)
    return mod, p


def spans(mod, p, model, side='new'):
    out = []
    for r in p['regions']:
        a = int(r['address'], 16)
        out.append((a, a + r['length'], r, mod.region_bytes(p, r, side, model)))
    return out


def bl_target(b, addr):
    h, l = struct.unpack('<HH', b)
    if (h & 0xF800) != 0xF000 or (l & 0xD000) != 0xD000: return None
    s = (h >> 10) & 1; j1 = (l >> 13) & 1; j2 = (l >> 11) & 1
    i1 = 1 - (j1 ^ s); i2 = 1 - (j2 ^ s)
    v = (s << 24) | (i1 << 23) | (i2 << 22) | ((h & 0x3FF) << 12) | ((l & 0x7FF) << 1)
    if s: v -= 1 << 25
    return addr + 4 + v


def main():
    others = {}
    for path in glob.glob(os.path.join(PATCHES, '**', 'patch.json'), recursive=True):
        folder = os.path.dirname(path)
        if os.path.commonpath([folder, PKG]) == PKG: continue
        mod, p = load(folder)
        for model, m in p['models'].items():
            others[(model, m['output_sha1'])] = (folder, mod, p, m['input_sha1'])
    ok = True
    for sub in VARIANTS:
        folder = os.path.normpath(os.path.join(PKG, sub))
        mod, p = load(folder)
        for model, m in p['models'].items():
            mine = spans(mod, p, model)
            chain = []; sha = m['input_sha1']
            while (model, sha) in others:
                f, omod, op, prev = others[(model, sha)]
                chain.append((os.path.relpath(f, PATCHES).replace(os.sep, '/'), omod, op)); sha = prev
            print('%s / %s: input %s, chain behind it: %s (starts at %s)' % (sub, model, m['input_sha1'][:8], ' <- '.join(c[0] for c in chain) or 'none found', sha[:8]))
            bad = []; shared = []
            for name, omod, op in chain:
                for a, e, r, _ in spans(omod, op, model):
                    for ma, me, mr, _ in mine:
                        if a < me and ma < e:
                            if r['kind'] == 'payload' or mr['kind'] == 'payload':
                                bad.append('0x%08X-0x%08X %s overlaps %s of %s' % (max(a, ma), min(e, me) - 1, mr['id'], r['id'], name))
                            else:
                                shared.append('0x%08X-0x%08X %s (also written by %s: %s)' % (max(a, ma), min(e, me) - 1, mr['id'], name, r['id']))
            for ma, me, mr, _ in mine:
                for a, e, what in FORBIDDEN:
                    if ma < e and a < me: bad.append('%s at 0x%08X lies in %s' % (mr['id'], ma, what))
            for ma, me, mr, new in mine:
                if mr['id'] in ('payload_code', 'new_strings', 'mode_option_records'):
                    old = mod.region_bytes(p, mr, 'old', model)
                    if set(old) != {0xFF}: bad.append('%s does not replace erased flash only' % mr['id'])
            code = [(ma, me) for ma, me, mr, _ in mine if mr['id'] == 'payload_code'][0]
            for ma, me, mr, new in mine:
                if mr['kind'] == 'hook':
                    t = bl_target(new, ma)
                    if t is None or not any(a <= t < e for a, e, r, _ in mine if r['id'] in ('payload_code', 'payload_second_area')): bad.append('%s does not branch into the injected code' % mr['id'])
            for s in sorted(set(shared)): print('    shared site  ' + s)
            for b in bad: print('    PROBLEM      ' + b)
            print('    injected code 0x%08X-0x%08X; %d regions; %s' % (code[0], code[1] - 1, len(mine), 'OK' if not bad else 'FAILED'))
            ok &= not bad
    print('RESULT: %s' % ('OK' if ok else 'FAILED'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
