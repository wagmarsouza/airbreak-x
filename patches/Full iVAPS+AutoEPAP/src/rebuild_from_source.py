#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the patched image from the assembly sources in this folder, starting from a base image.

    python rebuild_from_source.py <base.bin> <output.bin>

This is the consolidated equivalent of the seven step scripts kept in original_step_scripts/.
It needs the Arm GNU toolchain (arm-none-eabi-as, -ld, -objcopy, -nm; built with 12.2) on PATH and
the Python package "capstone" (used to relocate three stock routines).  apply_patch.py in the
parent folder needs neither: it applies the already-built bytes.

The script refuses to write unless every patched site holds the expected stock bytes, every
payload area is erased flash (0xFF), and the result has the SHA-1 recorded in ../patch.json.
It only produces a file.
"""
import binascii, hashlib, json, os, struct, subprocess, sys, tempfile
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = 0x08000000
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)

# ---- firmware addresses (SX567-0401) ------------------------------------------------------------
ADD_ITEM = 0x08064E8C            # scrollbar_add_item(list, item)
THERAPY_STUB = 0x080FF228        # section stub 0, already in the base image
CONFIG_STUB = 0x080FF238         # section stub 4, already in the base image
REGISTRY = 0x0806377E            # custom-menu registry, 8-byte records, already in the base image
DRAW_LINE = 0x0806A2BC           # line primitive used by the row frame
VARIABLE_GET = 0x08066FC6
ACCESSOR_RELEASE = 0x08066AD0
ACCESSOR_VALUE = 0x0806C9A0      # the call that reads the Target Va value inside the stock calculations

# ---- where the new code goes ---------------------------------------------------------------------
# All of it is font storage that the base's font repack left erased and that no payload slot of the
# airbreak-plus build uses, whatever options are enabled (see ../README.md, "Where the code goes"):
#   area B  0x0805F770..0x0805FBAB  block selection, live preview, two of the three copies
#   area C  0x080975A4..0x08097623  the copy of the MV calculation
#   area D  0x080998CC..0x0809993B  the section stub and the two border gates
AREA_B = (0x0805F770, 0x0805FBAC)
AREA_C = (0x080975A4, 0x08097624)
AREA_D = (0x080998CC, 0x0809993C)
SECTION5_STUB = 0x080998CC
TOP_GATE = 0x080998D4
BOTTOM_GATE = 0x080998E4
BLOCKSEL = 0x0805F770
PREVIEW = 0x0805F874
PREVIEW_END = AREA_B[1]
COPY_FIXED = {'COPY_MV': AREA_C[0]}   # this copy does not fit in area B with the rest

# (name, start, end_exclusive, address of the 'bl ACCESSOR_VALUE' that reads Target Va, bytes appended)
COPIES = [
    ('COPY_MV', 0x080770B4, 0x0807712C, 0x080770D8, bytes.fromhex('38b0bde8f087')),  # + add sp,#0xe0 ; pop.w {r4-r10,pc}
    ('COPY_VT', 0x080771FA, 0x08077286, 0x08077230, b''),
    ('COPY_VK', 0x080774A4, 0x080775B8, 0x080774FA, b''),                               # includes the literal at +0x110
]
CRC_BLOCKS = [(0x00000, 0x04000), (0x04000, 0x3C000), (0x40000, 0xC0000)]


def o(a):
    return a - BASE


def enc_branch(pc, target, link=True):
    """Thumb-2 BL (link=True) or B.W (link=False) at address pc to target."""
    off = target - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'branch out of range'
    S = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ S)) & 1; j2 = (~(i2 ^ S)) & 1
    h1 = 0xF000 | (S << 10) | ((off >> 12) & 0x3FF)
    h2 = (0xD000 if link else 0x9000) | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF)
    return struct.pack('<HH', h1, h2)


def bl_target(fw, a):
    h1, h2 = struct.unpack_from('<HH', fw, o(a))
    assert (h1 & 0xF800) == 0xF000 and (h2 & 0xD000) == 0xD000, 'not a bl at %08X' % a
    S = (h1 >> 10) & 1; j1 = (h2 >> 13) & 1; j2 = (h2 >> 11) & 1
    i1 = 1 - (j1 ^ S); i2 = 1 - (j2 ^ S)
    off = (S << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
    if S:
        off -= 1 << 25
    return a + 4 + off


def assemble(tmp, name, link_at=None, defs=None):
    """Assemble src/<name>.s.  link_at: link at that address (for sources with absolute branches)."""
    src = os.path.join(HERE, name + '.s'); obj = os.path.join(tmp, name + '.o'); out = os.path.join(tmp, name + '.bin')
    cmd = ['arm-none-eabi-as', '-o', obj]
    for k, v in (defs or {}).items():
        cmd += ['--defsym', '%s=0x%08X' % (k, v)]
    subprocess.check_call(cmd + [src])
    src_obj = obj
    if link_at is not None:
        elf = os.path.join(tmp, name + '.elf')
        subprocess.check_call(['arm-none-eabi-ld', '-Ttext=0x%08X' % link_at, '-e', '0x%08X' % link_at, '-o', elf, obj])
        src_obj = elf
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', src_obj, out])
    nm = subprocess.check_output(['arm-none-eabi-nm', obj]).decode()
    syms = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(out, 'rb').read(), syms


def relocate(fw, start, end, read_site, tail, dst):
    """Copy [start, end) to dst, re-encoding each bl for the same absolute target; the bl that
    reads the Target Va value becomes 'mov r0, r11 ; nop'."""
    body = bytearray(fw[o(start):o(end)])
    a = start
    seen_read = False
    while a < end:
        ins = next(md.disasm(bytes(fw[o(a):o(a) + 4]), a), None)
        if ins is None:                       # data after the final pop: copied as is
            a += 2
            continue
        if ins.mnemonic == 'bl':
            t = bl_target(fw, a)
            if a == read_site:
                assert t == ACCESSOR_VALUE, 'unexpected read site %08X -> %08X' % (a, t)
                body[a - start:a - start + 4] = bytes.fromhex('584600bf')   # mov r0, r11 ; nop
                seen_read = True
            else:
                body[a - start:a - start + 4] = enc_branch(dst + (a - start), t, True)
        elif ins.mnemonic.startswith('pop') and 'pc' in ins.op_str:
            a += ins.size
            break                             # end of code; anything left is data
        else:
            m = ins.mnemonic
            assert not (m.startswith('b') and m not in ('bic', 'bics', 'bfi', 'bfc')) and not m.startswith('cb'), \
                'unhandled branch at %08X: %s %s' % (a, m, ins.op_str)
            if 'pc' in ins.op_str:
                assert m == 'ldr' and (dst % 4) == (start % 4), 'unhandled pc-relative at %08X' % a
        a += ins.size
    assert seen_read, 'Target Va read not found in %08X' % start
    return bytes(body) + tail


def build(base):
    fw = bytearray(base)
    touched = set()

    def put(addr, new, old=None, what=''):
        cur = bytes(fw[o(addr):o(addr) + len(new)])
        if old is None:
            assert cur == b'\xff' * len(new), '%s: area at %08X is not erased flash' % (what, addr)
        else:
            assert cur == old, '%s: %08X holds %s, expected %s' % (what, addr, cur.hex(), old.hex())
        fw[o(addr):o(addr) + len(new)] = new
        touched.update(range(o(addr), o(addr) + len(new)))

    tmp = tempfile.mkdtemp(prefix='s10_rebuild_')

    # 1. Therapy block right after Target Va (was after Mask, the last therapy item).
    put(0x080620BE, enc_branch(0x080620BE, THERAPY_STUB), enc_branch(0x080620BE, ADD_ITEM), 'therapy hook install')
    put(0x08062414, enc_branch(0x08062414, ADD_ITEM), enc_branch(0x08062414, THERAPY_STUB), 'therapy hook restore')
    # 2. Height Units right after Temp. Units in the Configuration section (was after About).
    put(0x0806281A, enc_branch(0x0806281A, CONFIG_STUB), enc_branch(0x0806281A, ADD_ITEM), 'config hook install')
    put(0x080628D2, enc_branch(0x080628D2, ADD_ITEM), enc_branch(0x080628D2, CONFIG_STUB), 'config hook restore')
    # 3. Height second: private section 5 with one entry, hooked at the append of the hidden native Height.
    stub, _ = assemble(tmp, 'height_section5', link_at=SECTION5_STUB)
    put(SECTION5_STUB, stub, None, 'section 5 stub')
    put(0x0806207E, enc_branch(0x0806207E, SECTION5_STUB), enc_branch(0x0806207E, ADD_ITEM), 'height hook install')
    assert struct.unpack_from('<H', fw, o(REGISTRY) + 2)[0] == 0x0030, 'registry entry 0 is not Height'
    put(REGISTRY, b'\x05', b'\x00', 'height registry container')
    # 4. No divider lines inside the block Target Va / MV / Vt / Vt/kg.
    stub, _ = assemble(tmp, 'divider_top_gate', link_at=TOP_GATE)
    put(TOP_GATE, stub, None, 'top divider gate')
    put(0x0806D58A, enc_branch(0x0806D58A, TOP_GATE), enc_branch(0x0806D58A, DRAW_LINE), 'top divider hook')
    stub, _ = assemble(tmp, 'divider_bottom_gate', link_at=BOTTOM_GATE)
    assert BOTTOM_GATE + len(stub) <= AREA_D[1], 'gates do not fit in area D'
    put(BOTTOM_GATE, stub, None, 'bottom divider gate')
    put(0x0806D5A8, enc_branch(0x0806D5A8, BOTTOM_GATE), bytes.fromhex('6a1ebde8'), 'bottom divider hook')
    # 5. Block selection.
    assert bytes(fw[o(0x080F2BB8) + 0x2c:o(0x080F2BB8) + 0x30]) == bytes.fromhex('c3e40608'), 'unexpected numeric vtable'
    stub, syms = assemble(tmp, 'block_selection')
    put(BLOCKSEL, stub, None, 'block selection stubs')
    put(0x08064F5A, enc_branch(0x08064F5A, BLOCKSEL + syms['stub1']), bytes.fromhex('c96a8847'), 'dial scan hook')
    put(0x08064F62, enc_branch(0x08064F62, BLOCKSEL + syms['stub2'], link=False), bytes.fromhex('22683146'), 'selection hook')
    put(0x080651BC, enc_branch(0x080651BC, BLOCKSEL + syms['stub3']), bytes.fromhex('08f05ef9'), 'selection bar hook')
    assert BLOCKSEL + len(stub) == PREVIEW
    # 6. Value format.
    put(0x080620AC, bytes.fromhex('0122'), bytes.fromhex('0022'), 'Target Va shows its unit')
    assert bytes(fw[o(0x0800817C):o(0x0800817C) + 4]) == bytes.fromhex('07000d00'), 'unexpected Target Pt Rate descriptor'
    put(0x08008190, b'\x00', b'\x01', 'Target Pt Rate decimals')
    put(0x08018934, b'Auto EPAP\x00\x00\x00', b'AutoEPAP\x00\x00\x00\x00', 'label')
    # 7. Live preview.  Two passes: the first only measures the stub.  The placeholder addresses
    #    must be DISTINCT, otherwise the assembler merges the three literals and the stub shrinks.
    stub, _ = assemble(tmp, 'live_preview', defs={'COPY_MV': 0x08000001, 'COPY_VT': 0x08000003, 'COPY_VK': 0x08000005})
    size1 = len(stub)
    addr = PREVIEW + size1
    layout = {}; blobs = []
    for name, s, e, read_site, tail in COPIES:
        if name in COPY_FIXED:
            a = COPY_FIXED[name]
            assert (a % 4) == (s % 4)
            blob = relocate(base, s, e, read_site, tail, a)
            assert a + len(blob) <= AREA_C[1], '%s does not fit in area C' % name
            layout[name] = a | 1
            blobs.append((name, a, blob))
            continue
        addr = (addr + 3) & ~3
        if (addr % 4) != (s % 4):
            addr += 2                          # keep pc-relative literal loads aligned as in the original
        blob = relocate(base, s, e, read_site, tail, addr)
        layout[name] = addr | 1
        blobs.append((name, addr, blob))
        addr += len(blob)
    assert addr <= PREVIEW_END, 'does not fit in area B'
    stub, syms = assemble(tmp, 'live_preview', defs=layout)
    assert len(stub) == size1, 'stub size changed between passes'
    put(PREVIEW, stub, None, 'live preview stubs')
    for name, a, blob in blobs:
        put(a, blob, None, name)
    assert bl_target(base, 0x08066490) == VARIABLE_GET and bl_target(base, 0x080664F8) == ACCESSOR_RELEASE
    put(0x08066490, enc_branch(0x08066490, PREVIEW + syms['stub_get']), enc_branch(0x08066490, VARIABLE_GET), 'reload hook')
    put(0x080664F8, enc_branch(0x080664F8, PREVIEW + syms['stub_step']), enc_branch(0x080664F8, ACCESSOR_RELEASE), 'edit step hook')
    put(0x0806D524, enc_branch(0x0806D524, PREVIEW + syms['stub_state'], link=False), bytes.fromhex('257231bd'), 'state setter hook')
    for name, s, e, _, _ in COPIES:            # the stock calculations themselves are untouched
        assert fw[o(s):o(e)] == base[o(s):o(e)]
    # 8. Block CRCs.
    for a, n in CRC_BLOCKS:
        c = a + n - 2
        crc = binascii.crc_hqx(bytes(fw[a:c]), 0xFFFF)
        fw[c] = crc >> 8; fw[c + 1] = crc & 0xFF
        touched.update((c, c + 1))
        assert binascii.crc_hqx(bytes(fw[a:a + n]), 0xFFFF) == 0
    stray = [i for i in range(len(fw)) if fw[i] != base[i] and i not in touched]
    assert not stray, 'unexpected difference at %08X' % (BASE + stray[0])
    layout_report = [('live_preview stubs', PREVIEW, size1)] + [(n, a, len(b)) for n, a, b in blobs]
    return bytes(fw), layout_report


def main(argv):
    if len(argv) != 2:
        raise SystemExit(__doc__)
    src, dst = argv
    if os.path.abspath(src) == os.path.abspath(dst) or os.path.exists(dst):
        raise SystemExit('REFUSED: output must be a new file')
    patch = json.load(open(os.path.join(HERE, '..', 'patch.json'), encoding='utf-8'))
    base = open(src, 'rb').read()
    h = hashlib.sha1(base).hexdigest()
    model = next((m for m, v in patch['models'].items() if v['input_sha1'] == h), None)
    if model is None:
        raise SystemExit('REFUSED: %s is not one of the two base images (sha1 %s)' % (src, h))
    out, layout = build(base)
    got = hashlib.sha1(out).hexdigest()
    for name, a, n in layout:
        print('  %-20s 0x%08X  %4d bytes' % (name, a, n))
    if got != patch['models'][model]['output_sha1']:
        raise SystemExit('REFUSED: rebuilt image has sha1 %s, expected %s (nothing written)' % (got, patch['models'][model]['output_sha1']))
    with open(dst, 'wb') as f:
        f.write(out)
    print('%s rebuilt from source: sha1 %s, identical to the output of apply_patch.py' % (model, got))


if __name__ == '__main__':
    main(sys.argv[1:])
