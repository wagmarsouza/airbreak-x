# -*- coding: utf-8 -*-
"""Check of a language-pack variant of the All languages package on an image (Python 3, needs the unicorn module).

    python unit_test_language_pack.py <image> <texts.json of the variant> <patch.json of the variant> [<input image>]

1. Every string record listed in texts.json is read from the image the way the firmware reads it (record -> index array -> raw pointer ->
   text, the column of a language being its position among the bits of the language mask at 0x080085F4) and compared, language by language.
2. The names of the languages are the option texts of the Language setting; every character of every text the input image did not
   have is in the menu font of the image (a text copied from another language of the image is drawn as the factory image draws it).
3. Unicorn: the two injected readers of the mask of allowed languages return the set of languages offered, whatever the factory code
   would have read; in a variant with the Language row "in place", the row routine is checked as in unit_test_languages.py.
4. With the input image given: every byte that differs lies in a region of patch.json or in the two image checksums."""
import json, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2

BASE = 0x08000000; SP = 0x2001F000; RET = 0x20000F00
SITE = 0x0806A8C4; READER = 0x08066F9E; SITE_CHECK = 0x080765F2
SITE_ROW = 0x080627B2; ROW_FACTORY = 0x08065D54; MALLOC = 0x08063D5C; INPLACE_CTOR = 0x0806645C; VAR_LANG = 0x0212
G2 = 0x08004260; RAW = 0x0801FAD0; MASK_ADDR = 0x080085F4; FONT = 0x08060DB4
AREA, AREA_END = 0x0803AF00, 0x0803B000
ok = True


def check(name, cond, detail=''):
    global ok
    ok = ok and bool(cond)
    print('%-4s %s%s' % ('ok' if cond else 'FAIL', name, ('  [%s]' % detail) if detail else ''))


def bl_target(img, addr):
    h, l = struct.unpack_from('<HH', img, addr - BASE)
    if (h & 0xF800) != 0xF000 or (l & 0xD000) != 0xD000: return None
    s = (h >> 10) & 1; i1 = 1 - (((l >> 13) & 1) ^ s); i2 = 1 - (((l >> 11) & 1) ^ s)
    off = (s << 24) | (i1 << 23) | (i2 << 22) | ((h & 0x3FF) << 12) | ((l & 0x7FF) << 1)
    if s: off -= 1 << 25
    return addr + 4 + off


def text(img, sid, column):
    ln, z, ptr = struct.unpack_from('<HHI', img, G2 - BASE + 8 * sid)
    idx = struct.unpack_from('<H', img, ptr - BASE + 2 * column)[0]
    t = struct.unpack_from('<I', img, RAW - BASE + 4 * idx)[0] - BASE
    return img[t:img.index(b'\x00', t)].decode('utf-8')


def machine(img):
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.mem_map(BASE, 0x100000); uc.mem_write(BASE, img); uc.mem_map(0x20000000, 0x20000)
    uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1)
    return uc


def main():
    img = open(sys.argv[1], 'rb').read()
    T = json.load(open(sys.argv[2], encoding='utf-8')); P = json.load(open(sys.argv[3], encoding='utf-8'))
    numbers = T['numbers']; names = T['languages']
    mask = struct.unpack_from('<I', img, MASK_ADDR - BASE)[0]
    check('languages of the image (mask at 0x080085F4 = 0x%X): %s' % (mask, ', '.join(names)), mask == sum(1 << n for n in numbers) and numbers == sorted(numbers))
    bad = []; n_text = 0; chars = set()
    for rec in T['records']:
        had = {v[0] for v in rec['texts'].values() if v[1] == 'image'}     # the texts the input image has for this record
        for c, nm in enumerate(names):
            want = rec['texts'][nm][0]; got = text(img, rec['id'], c); n_text += 1
            if want not in had: chars |= set(want)                       # a text the input image did not have
            if got != want: bad.append((rec['id'], nm, got, want))
    check('%d string records x %d languages = %d texts read back through the tables of the image, all as listed in texts.json' % (len(T['records']), len(names), n_text), not bad, str(bad[:3]))
    how = {}
    for rec in T['records']:
        for nm in names: how.setdefault(nm, {}).setdefault(rec['texts'][nm][1].split(' (one of')[0], 0); how[nm][rec['texts'][nm][1].split(' (one of')[0]] += 1
    for nm in names: print('     %-11s %s' % (nm, ' ; '.join('%d %s' % (v, k) for k, v in sorted(how[nm].items(), key=lambda kv: -kv[1]))))
    check('the option texts of the Language setting for these numbers are %s' % ', '.join(text(img, 274 + n, 0) for n in numbers), [text(img, 274 + n, 0) for n in numbers] == names)
    pr = struct.unpack_from('<I', img, FONT - BASE + 0x1C)[0]; cov = set(); k = 0
    while pr and k < 300:
        f, l, ci, nx = struct.unpack_from('<HHII', img, pr - BASE); cov |= set(range(f, l + 1)); pr = nx; k += 1
    miss = sorted(ch for ch in chars if ord(ch) not in cov and ch != chr(10))
    check('every character of every text the input image did not have (%d different characters) is in the menu font of the image (%d characters)' % (len(chars), len(cov)), not miss, ''.join(miss))
    # ---- the two readers of the mask of allowed languages
    offered = None
    for site, label in ((SITE, 'al_lang_allowed'), (SITE_CHECK, 'al_lang_mask')):
        target = bl_target(img, site); res = []
        for stored in (0xA3, 0x00, 0x1AF, 0xFFFFFFFF):
            uc = machine(img); seen = {}
            ACC, VT, READ = 0x20004000, 0x20004100, 0x20004800
            uc.mem_write(VT + 0x40, struct.pack('<I', READ | 1)); uc.mem_write(ACC, struct.pack('<I', VT)); uc.mem_write(READ, bytes.fromhex('7047'))
            def rd(u, addr, size, _, stored=stored, seen=seen):
                seen['n'] = seen.get('n', 0) + 1
                u.reg_write(UC_ARM_REG_R0, stored)
                if addr == READER: u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
            uc.hook_add(UC_HOOK_CODE, rd, begin=READER, end=READER); uc.hook_add(UC_HOOK_CODE, rd, begin=READ, end=READ)
            if site == SITE: uc.reg_write(UC_ARM_REG_R0, 7)
            else: uc.reg_write(UC_ARM_REG_R0, ACC); uc.reg_write(UC_ARM_REG_R1, VT)
            uc.emu_start(target | 1, RET, count=2000)
            assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'routine did not return'
            res.append((uc.reg_read(UC_ARM_REG_R0), seen.get('n'), uc.reg_read(UC_ARM_REG_SP)))
        vals = {r[0] for r in res}
        if offered is None: offered = res[0][0]
        lang = ', '.join(names[numbers.index(n)] if n in numbers else 'language %d' % n for n in range(32) if offered >> n & 1)
        check('%s (0x%08X): whatever the factory code reads (0xA3, 0, 0x1AF, all bits), the languages allowed are 0x%X: %s; the factory reader is still called once' % (label, target or 0, offered, lang),
              target is not None and AREA <= target < AREA_END and vals == {offered} and all(n == 1 and sp == SP for _, n, sp in res) and offered & ~mask == 0, str([hex(r[0]) for r in res]))
    # ---- the Language row
    row = bl_target(img, SITE_ROW)
    if row == ROW_FACTORY:
        check('the Language row is created by the factory of option rows (0x08065D54): the row opens the factory page, with %d lines' % bin(offered).count('1'), True)
    else:
        out = []
        for block in (0x20003000, 0):
            uc = machine(img); seen = {'ctor': 0}
            def alloc(u, addr, size, _, block=block, seen=seen):
                seen['size'] = u.reg_read(UC_ARM_REG_R0); u.reg_write(UC_ARM_REG_R0, block); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
            def ctor(u, addr, size, _, seen=seen):
                seen['ctor'] += 1; seen['args'] = (u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_R2)); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
            uc.hook_add(UC_HOOK_CODE, alloc, begin=MALLOC, end=MALLOC); uc.hook_add(UC_HOOK_CODE, ctor, begin=INPLACE_CTOR, end=INPLACE_CTOR)
            uc.reg_write(UC_ARM_REG_R0, VAR_LANG); uc.reg_write(UC_ARM_REG_R1, 0)
            uc.emu_start(row | 1, RET, count=2000)
            out.append((seen.get('size'), seen['ctor'], seen.get('args'), uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_SP)))
        a, b = out
        check('the Language row is created "in place" (al_lang_row at 0x%08X): 0x1C bytes, constructor 0x0806645C with (block, 0x212, 0); no memory -> 0 and no constructor' % (row or 0),
              row is not None and AREA <= row < AREA_END and a[0] == 0x1C and a[1] == 1 and a[2] == (0x20003000, VAR_LANG, 0) and a[3] == 0x20003000 and a[4] == SP and b[1] == 0 and b[3] == 0, str(out))
    if len(sys.argv) > 4:
        old = open(sys.argv[4], 'rb').read()
        cover = set()
        for r in P['regions']: cover |= set(range(int(r['address'], 16), int(r['address'], 16) + r['length']))
        cover |= {0x0803FFFE, 0x0803FFFF, 0x080FFFFE, 0x080FFFFF}
        diff = [BASE + i for i in range(len(img)) if img[i] != old[i]]
        bad = [a for a in diff if a not in cover]
        check('%d bytes differ from the input image, all inside the %d regions of patch.json or the two checksums' % (len(diff), len(P['regions'])), not bad, str([hex(a) for a in bad[:6]]))
        erased = [r for r in P['regions'] if r['id'] in ('payload_code', 'new_strings')]
        check('the injected code and the language tables only replace erased flash of the input image',
              all(set(old[int(r['address'], 16) - BASE:int(r['address'], 16) - BASE + r['length']]) == {0xFF} for r in erased))
    print('RESULT: %s' % ('ALL OK' if ok else 'FAILURES'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
