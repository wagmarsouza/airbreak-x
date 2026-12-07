# -*- coding: utf-8 -*-
"""Check of the All languages package on an image (Python 3, needs the unicorn module).

    python unit_test_languages.py <image with the package> [<its input image> [set=0x..,clear=0x..]]

The last argument says how the variant changes the mask of allowed languages: mask = (mask & ~clear) | set. Without it the test
expects the base variant: set = 0x1AF (the seven languages of the image), clear = 0. For the v29 -> v29i variant: set=0x8,clear=0x2.

1. Static: the call at 0x0806A8C4 leads out of the factory reader; the string of "Target RH (%)" (record 183) reads back in the seven
   languages through the image's own tables; the Language option names of the seven languages are the expected ones.
2. Unicorn: the routine the call leads to is run with the factory reader (0x08066F9E) replaced by a stub that returns a chosen mask; the
   result must be that mask OR the mask of the languages of the image, and the reader must get the same argument (7).
3. The Language row: either the factory call is untouched (the row opens the factory page), or the call leads to al_lang_row, which is run
   in Unicorn with the allocator and the "in place" constructor replaced by stubs.
4. With the input image given: every byte that differs lies in the regions of the package or in the two image checksums."""
import struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2

BASE = 0x08000000; SP = 0x2001F000; RET = 0x20000F00
SITE = 0x0806A8C4; READER = 0x08066F9E
SITE_CHECK = 0x080765F2; CHECK_FN = 0x080765B2
SITE_ROW = 0x080627B2; ROW_FACTORY = 0x08065D54; MALLOC = 0x08063D5C; INPLACE_CTOR = 0x0806645C; VAR_LANG = 0x0212
G2 = 0x08004260; RAW = 0x0801FAD0; CONFIG_LANGS = [0, 1, 2, 3, 5, 7, 8]
AREA, AREA_END = 0x0803AF00, 0x0803B000
REC = 183
WANT = ['Target RH (%)', 'HR cible (%)', 'Ziel-rF (%)', 'UR target (%)', 'HR deseada (%)', 'UR alvo (%)', 'Doel-RV (%)']
NAMES = {0: 'English', 1: 'Français', 2: 'Deutsch', 3: 'Italiano', 5: 'Español', 7: 'Português', 8: 'Nederlands'}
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
    """text of string record `sid` in the language of that column, read as the firmware does: record -> index array -> raw pointer -> text"""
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
    target = bl_target(img, SITE)
    check('the call at 0x0806A8C4 leads into the area of the package (0x%08X)' % (target or 0), target is not None and AREA <= target < AREA_END)
    got = [text(img, REC, c) for c in range(7)]
    check('string %d in the seven languages: %s' % (REC, ' | '.join(got)), got == WANT)
    names = [text(img, 274 + n, 0) for n in CONFIG_LANGS]
    check('names of the seven languages on the Language page: %s' % ', '.join(names), names == [NAMES[n] for n in CONFIG_LANGS])
    mask = sum(1 << n for n in CONFIG_LANGS)
    SET, CLEAR = mask, 0
    if len(sys.argv) > 3:
        kv = dict(x.split('=') for x in sys.argv[3].split(',')); SET, CLEAR = int(kv['set'], 0), int(kv['clear'], 0)
    change = lambda m: (m & ~CLEAR & 0xFFFFFFFF) | SET
    offered = lambda m: ', '.join(NAMES.get(n, 'language %d' % n) for n in range(32) if m >> n & 1)
    res = []
    for stored in (0xA3, 0x00, mask, 0x10, 0xFFFFFFFF):
        uc = machine(img); seen = {}
        def rd(u, addr, size, _, stored=stored, seen=seen):
            seen['arg'] = u.reg_read(UC_ARM_REG_R0); seen['n'] = seen.get('n', 0) + 1
            u.reg_write(UC_ARM_REG_R0, stored); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
        uc.hook_add(UC_HOOK_CODE, rd, begin=READER, end=READER)
        uc.reg_write(UC_ARM_REG_R0, 7)
        uc.emu_start(target | 1, RET, count=2000)
        assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'routine did not return'
        res.append((stored, seen.get('arg'), seen.get('n'), uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_SP)))
    check('al_lang_allowed: (stored mask AND NOT 0x%X) OR 0x%X; the factory reader is called once with 7; the stack is balanced' % (CLEAR, SET),
          all(a == 7 and n == 1 and r == change(s) and sp == SP for s, a, n, r, sp in res), ', '.join('0x%X -> 0x%X' % (s, r) for s, a, n, r, sp in res))
    check('with the mask of the emulated machine (0xA3: %s) the languages offered are: %s' % (offered(0xA3), offered(res[0][3])),
          res[0][3] == change(0xA3) and res[0][3] & ~mask == 0)
    # ---- the check of the language in use
    chk = bl_target(img, SITE_CHECK)
    check('the call at 0x080765F2 (check of the language in use) leads into the area of the package (0x%08X)' % (chk or 0), chk is not None and AREA <= chk < AREA_END)
    res = []
    for stored in (0xA3, 0x00, 0x10):
        uc = machine(img); seen = {}
        ACC, VT, READ = 0x20004000, 0x20004100, 0x20004800           # an accessor, its method table and its read method, all made up in RAM
        uc.mem_write(VT + 0x40, struct.pack('<I', READ | 1)); uc.mem_write(ACC, struct.pack('<I', VT)); uc.mem_write(READ, bytes.fromhex('7047'))
        def rd(u, addr, size, _, stored=stored, seen=seen):
            seen['arg'] = u.reg_read(UC_ARM_REG_R0); seen['n'] = seen.get('n', 0) + 1
            u.reg_write(UC_ARM_REG_R0, stored)
        uc.hook_add(UC_HOOK_CODE, rd, begin=READ, end=READ)
        uc.reg_write(UC_ARM_REG_R0, ACC); uc.reg_write(UC_ARM_REG_R1, VT)
        uc.emu_start(chk | 1, RET, count=2000)
        assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'routine did not return'
        res.append((stored, seen.get('arg'), seen.get('n'), uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_SP)))
    check('al_lang_mask: calls the read method at offset 0x40 of the method table once, with the accessor, and returns its answer changed in the same way; the stack is balanced',
          all(a == 0x20004000 and n == 1 and r == change(s) and sp == SP for s, a, n, r, sp in res), ', '.join('0x%X -> 0x%X' % (s, r) for s, a, n, r, sp in res))
    # ---- the Language row
    row = bl_target(img, SITE_ROW)
    in_place = row != ROW_FACTORY
    if not in_place:
        check('the Language row is created by the factory of option rows (0x08065D54): the row opens the factory page', True)
    else:
        check('the call that creates the Language row leads into the area of the package (0x%08X)' % (row or 0), row is not None and AREA <= row < AREA_END)
        out = []
        for block in (0x20003000, 0):
            uc = machine(img); seen = {'ctor': 0}
            def alloc(u, addr, size, _, block=block, seen=seen):
                seen['size'] = u.reg_read(UC_ARM_REG_R0)
                u.reg_write(UC_ARM_REG_R0, block); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
            def ctor(u, addr, size, _, seen=seen):
                seen['ctor'] += 1; seen['args'] = (u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_R2)); seen['lr'] = u.reg_read(UC_ARM_REG_LR) & ~1
                u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
            uc.hook_add(UC_HOOK_CODE, alloc, begin=MALLOC, end=MALLOC)
            uc.hook_add(UC_HOOK_CODE, ctor, begin=INPLACE_CTOR, end=INPLACE_CTOR)
            uc.reg_write(UC_ARM_REG_R0, VAR_LANG); uc.reg_write(UC_ARM_REG_R1, 0)
            uc.emu_start(row | 1, RET, count=2000)
            assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'routine did not return'
            out.append((seen.get('size'), seen['ctor'], seen.get('args'), seen.get('lr'), uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_SP)))
        a, b = out
        check('al_lang_row: allocates 0x1C bytes and runs the "in place" constructor 0x0806645C with (block, 0x212, 0), returning what it returns to the caller; the stack is balanced',
              a[0] == 0x1C and a[1] == 1 and a[2] == (0x20003000, VAR_LANG, 0) and a[3] == RET and a[4] == 0x20003000 and a[5] == SP, str(a))
        check('al_lang_row: when the allocator gives no memory it returns 0 and does not run the constructor', b[0] == 0x1C and b[1] == 0 and b[4] == 0 and b[5] == SP, str(b))
    if len(sys.argv) > 2:
        old = open(sys.argv[2], 'rb').read()
        diff = [BASE + i for i in range(len(img)) if img[i] != old[i]]
        allowed = lambda a: (AREA <= a < AREA_END or SITE <= a < SITE + 4 or SITE_CHECK <= a < SITE_CHECK + 4 or (in_place and SITE_ROW <= a < SITE_ROW + 4) or G2 + 8 * REC <= a < G2 + 8 * REC + 8
                             or a in (0x0803FFFE, 0x0803FFFF, 0x080FFFFE, 0x080FFFFF))
        bad = [a for a in diff if not allowed(a)]
        check('%d bytes differ from the input image, all in the package area, the %s hooks, the string record and the two checksums' % (len(diff), 'three' if in_place else 'two'), not bad, str([hex(a) for a in bad[:6]]))
        check('the area of the package was erased flash in the input image', set(old[AREA - BASE:AREA_END - BASE]) == {0xFF})
        check('the input image creates the Language row with the factory of option rows', bl_target(old, SITE_ROW) == ROW_FACTORY and bl_target(old, SITE) == READER)
    print('RESULT: %s' % ('ALL OK' if ok else 'FAILURES'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
