#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the SX567-0401 payloads of an airbreak-plus checkout without GNU make.

    python build_payloads_0401.py <airbreak-plus checkout>

It repeats, for firmware version 0401 only, what the upstream Makefile does:
  1. compile every payload object with the Makefile's CFLAGS and -DCDX_VER_0401;
  2. link each payload at the probe address 0x08000000 and measure its size;
  3. run patches/generate_payload_layout.awk over patches/s10_code_caves.tsv and the sizes
     to get build/payload_layout_0401.tsv;
  4. link each payload at its assigned address and write build/<payload>_0401.{elf,bin}.
Needs arm-none-eabi-gcc/ld/objcopy and awk on PATH.
"""
import os, subprocess, sys

VER = '0401'
PAYLOADS = None   # read from the checkout's Makefile (PAYLOADS_0302, which PAYLOADS_0401 aliases)
CODE_PAYLOADS = ('graph', 'squarewave', 'wrapper_limit_max_pdiff')       # link against common_code symbols
CFLAGS = ('-g -Os -mcpu=cortex-m4 -mhard-float -mfp16-format=ieee -mthumb -W -Wall -Wno-unused-result '
          '-Wno-unused-parameter -Wno-unused-variable -nostdlib -nostdinc -ffreestanding').split()
PROBE = '0x08000000'


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if r.returncode:
        print(' '.join(cmd)); print(r.stdout); raise SystemExit(1)
    return r.stdout


def main(repo):
    global PAYLOADS
    mk = open(os.path.join(repo, 'Makefile'), encoding='utf-8').read()
    joined = mk.replace(chr(92) + chr(10), ' ')              # fold backslash-continued lines
    var = dict(l.split(' := ', 1) for l in joined.splitlines() if l.startswith('PAYLOADS_0') and ' := ' in l)
    val = var['PAYLOADS_0401'].strip()
    while val.startswith('$(PAYLOADS_'):
        val = var[val[2:-1]].strip()
    PAYLOADS = val.split()
    src = 'patches'; b = 'build'
    os.makedirs(os.path.join(repo, b), exist_ok=True)
    ex = lambda p: os.path.exists(os.path.join(repo, p))

    def cc(out, source, versioned=True):
        run(['arm-none-eabi-gcc'] + CFLAGS + (['-DCDX_VER_' + VER] if versioned else []) + ['-c', '-o', out, source], repo)

    cc('%s/s10_%s_stubs.o' % (b, VER), '%s/s10_%s_stubs.S' % (src, VER), versioned=False)
    objs = {}
    for p in PAYLOADS:
        if p == 'mop_callback_dispatcher':
            o = '%s/%s_%s.o' % (b, p, VER); cc(o, '%s/%s.S' % (src, p), versioned=False); objs[p] = [o]; continue
        source = '%s/%s.c' % (src, p) if ex('%s/%s.c' % (src, p)) else '%s/%s.S' % (src, p)
        o = '%s/%s_%s.o' % (b, p, VER); cc(o, source); lst = [o]
        if p == 'custom_menu_hooks':
            e = '%s/custom_menu_hooks_entry_%s.o' % (b, VER); cc(e, '%s/custom_menu_hooks_entry.S' % src); lst = [e, o]
        elif ex('%s/%s_abi.S' % (src, p)):
            a = '%s/%s_abi_%s.o' % (b, p, VER); cc(a, '%s/%s_abi.S' % (src, p)); lst.append(a)
        if p != 'mop_callback_dispatcher':
            lst.append('%s/s10_%s_stubs.o' % (b, VER))
        objs[p] = lst

    def link(p, addr, suffix):
        out = '%s/%s_%s%s.elf' % (b, p, VER, suffix)
        cmd = ['arm-none-eabi-ld', '--nostdlib', '--no-dynamic-linker', '--Ttext', addr]
        if p in CODE_PAYLOADS:
            cmd += ['--just-symbols=%s/common_code_%s%s.elf' % (b, VER, suffix)]
        if p == 'common_code':
            cmd += ['--entry', '0', '--sort-section=name']
        elif p == 'custom_menu_hooks':
            cmd += ['--entry', 'custom_menu_hook_therapy']
        elif p == 's10_lcd_ili9325':
            cmd += ['--entry', 'lcd_board_init', '--sort-section=name']
        else:
            cmd += ['--entry', 'start', '--sort-section=name']
        run(cmd + ['-o', out] + objs[p], repo)
        binp = out[:-4] + '.bin'
        run(['arm-none-eabi-objcopy', '-Obinary', out, binp], repo)
        return os.path.getsize(os.path.join(repo, binp))

    order = ['common_code'] + [p for p in PAYLOADS if p != 'common_code']
    sizes = {}
    for p in order:
        sizes[p] = link(p, PROBE, '.probe')
    with open(os.path.join(repo, b, 'payload_sizes_%s.tsv' % VER), 'w', newline='\n') as f:
        for p in PAYLOADS:
            f.write('%s\t%d\tcdx\n' % (p, sizes[p]))
    layout = run(['awk', '-v', 'version=' + VER, '-f', '%s/generate_payload_layout.awk' % src,
                  '%s/s10_code_caves.tsv' % src, '%s/payload_sizes_%s.tsv' % (b, VER)], repo)
    with open(os.path.join(repo, b, 'payload_layout_%s.tsv' % VER), 'w', newline='\n') as f:
        f.write(layout)
    addr = {l.split()[0]: l.split()[1] for l in layout.splitlines() if l and not l.startswith('#')}
    for p in order:
        n = link(p, addr[p], '')
        assert n == sizes[p], '%s: final size %d differs from probe size %d' % (p, n, sizes[p])
    print(layout)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(os.path.abspath(sys.argv[1]))
