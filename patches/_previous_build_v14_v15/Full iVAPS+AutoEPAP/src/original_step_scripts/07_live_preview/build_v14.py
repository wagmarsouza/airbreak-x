# -*- coding: utf-8 -*-
"""v14 = v12 + previa AO VIVO de MV / Vt / Vt-kg durante a edicao do Target Va (como no 0202/0204).

Mecanismo (nao escreve em variavel nenhuma; so no valor CACHEADO de exibicao das 3 linhas):
  SITE_GET   0x08066490  bl 0x08066FC6 -> bl STUB_GET    (item numerico vtable[+0x70]: recarrega o cache)
  SITE_STEP  0x080664F8  bl 0x08066AD0 -> bl STUB_STEP   (fim do passo de edicao 0x080664B6)
  SITE_STATE 0x0806D524  strb r5,[r4,#8]; pop -> b.w STUB_STATE (setter de estado do item 0x0806D512)
  + 3 copias realocadas das contas nativas (MV 0x080770B4, Vt 0x080771FA, Vt/kg 0x080774A4) em que a
    leitura do valor do Target Va (acessor idx 0x1CF, bl 0x0806C9A0) vira "mov r0, r11 ; nop".
As contas nativas originais NAO sao alteradas.
"""
import binascii, hashlib, os, struct, subprocess, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
BASE = 0x08000000
HERE = os.path.dirname(os.path.abspath(__file__))
CAVE = 0x080FF7D4                      # logo apos os stubs do v11 (0x080FF6D0 + 260)
CAVE_END = 0x080FFCC4
SITE_GET, OLD_GET = 0x08066490, None   # bl 0x08066FC6
SITE_STEP, OLD_STEP = 0x080664F8, None # bl 0x08066AD0
SITE_STATE, OLD_STATE = 0x0806D524, bytes.fromhex('257231bd')
GET_VALUE = 0x0806C9A0
# (nome, inicio, fim_exclusivo, endereco do 'bl 0x0806C9A0' que le o Target Va, epilogo a anexar)
COPIES = [
    ('COPY_MV', 0x080770B4, 0x0807712C, 0x080770D8, bytes.fromhex('38b0bde8f087')),  # add sp,#0xe0 ; pop.w {r4-r10,pc}
    ('COPY_VT', 0x080771FA, 0x08077286, 0x08077230, b''),
    ('COPY_VK', 0x080774A4, 0x080775B8, 0x080774FA, b''),                               # inclui o literal em +0x110
]
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)

def o(a): return a - BASE

def enc_bl(pc, t, link=True):
    off = t - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'bl fora de alcance'
    S = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    im10 = (off >> 12) & 0x3FF; im11 = (off >> 1) & 0x7FF
    j1 = (~(i1 ^ S)) & 1; j2 = (~(i2 ^ S)) & 1
    h1 = 0xF000 | (S << 10) | im10
    h2 = (0xD000 if link else 0x9000) | (j1 << 13) | (j2 << 11) | im11
    return struct.pack('<HH', h1, h2)

def bl_target(fw, a):
    h1, h2 = struct.unpack_from('<HH', fw, o(a))
    assert (h1 & 0xF800) == 0xF000 and (h2 & 0xD000) == 0xD000, 'nao e bl em %08X' % a
    S = (h1 >> 10) & 1; j1 = (h2 >> 13) & 1; j2 = (h2 >> 11) & 1
    i1 = 1 - (j1 ^ S); i2 = 1 - (j2 ^ S)
    off = (S << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
    if S: off -= 1 << 25
    return a + 4 + off

def relocate(fw, start, end, read_site, tail, dst):
    """Copia [start,end) para dst re-encodando cada bl para o mesmo alvo absoluto."""
    body = bytearray(fw[o(start):o(end)])
    a = start
    code_end = end if not tail else end        # tudo e codigo linear ate o pop final
    seen_read = False
    while a < end:
        ins = next(md.disasm(bytes(fw[o(a):o(a) + 4]), a), None)
        if ins is None:                         # dados (literal) apos o pop: copia como esta
            a += 2; continue
        if ins.mnemonic == 'bl':
            t = bl_target(fw, a)
            if a == read_site:
                assert t == GET_VALUE, 'site de leitura inesperado %08X -> %08X' % (a, t)
                body[a - start:a - start + 4] = bytes.fromhex('584600bf')   # mov r0, r11 ; nop
                seen_read = True
            else:
                body[a - start:a - start + 4] = enc_bl(dst + (a - start), t, True)
        elif ins.mnemonic.startswith('pop') and 'pc' in ins.op_str:
            a += ins.size
            break                               # fim do codigo; o resto (se houver) e dado
        else:
            m = ins.mnemonic
            assert not (m.startswith('b') and m not in ('bic', 'bics', 'bfi', 'bfc')) and not m.startswith('cb'), \
                'desvio nao tratado em %08X: %s %s' % (a, m, ins.op_str)
            if 'pc' in ins.op_str:
                assert m == 'ldr' and (dst % 4) == (start % 4), 'pc-relativo nao tratado em %08X' % a
        a += ins.size
    assert seen_read, 'nao achei a leitura do Target Va em %08X' % start
    return bytes(body) + tail

def assemble(defs):
    src = os.path.join(HERE, 'stub_v14.s'); obj = os.path.join(HERE, 'stub_v14.o'); out = os.path.join(HERE, 'stub_v14.bin')
    cmd = ['arm-none-eabi-as', '-o', obj, '--defsym', 'DBG=%s' % os.environ.get('DBG', '0')] + sum((['--defsym', '%s=0x%08X' % kv] for kv in defs.items()), []) + [src]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', obj, out])
    nm = subprocess.check_output(['arm-none-eabi-nm', obj]).decode()
    syms = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(out, 'rb').read(), syms

def build(src, out, quiet=False):
    orig = open(src, 'rb').read(); fw = bytearray(orig)
    assert bl_target(fw, SITE_GET) == 0x08066FC6 and bl_target(fw, SITE_STEP) == 0x08066AD0
    assert fw[o(SITE_STATE):o(SITE_STATE) + 4] == OLD_STATE
    # 1a passada: tamanho do stub
    # valores DISTINTOS na 1a passada: iguais seriam fundidos no literal pool e o stub sairia menor
    stub, syms = assemble({'COPY_MV': 0x08000001, 'COPY_VT': 0x08000003, 'COPY_VK': 0x08000005})
    len1 = len(stub)
    addr = CAVE + len(stub); layout = {}
    blobs = []
    for name, s, e, rs, tail in COPIES:
        addr = (addr + 3) & ~3
        if (addr % 4) != (s % 4): addr += 2
        blob = relocate(fw, s, e, rs, tail, addr)
        layout[name] = addr | 1; blobs.append((addr, blob)); addr += len(blob)
    assert addr <= CAVE_END, 'nao cabe na cave: %08X' % addr
    stub, syms = assemble(layout)
    assert len(stub) == len1, 'stub mudou de tamanho entre as passadas (%d -> %d)' % (len1, len(stub))
    assert CAVE + len(stub) <= blobs[0][0], 'stub invade a 1a copia'
    assert fw[o(CAVE):o(addr)] == b'\xff' * (addr - CAVE), 'cave ocupada'
    fw[o(CAVE):o(CAVE) + len(stub)] = stub
    allowed = set(range(o(CAVE), o(CAVE) + len(stub)))
    for a, blob in blobs:
        fw[o(a):o(a) + len(blob)] = blob; allowed |= set(range(o(a), o(a) + len(blob)))
    for site, sym, link in ((SITE_GET, 'stub_get', True), (SITE_STEP, 'stub_step', True), (SITE_STATE, 'stub_state', False)):
        fw[o(site):o(site) + 4] = enc_bl(site, CAVE + syms[sym], link); allowed |= set(range(o(site), o(site) + 4))
    for a, b in [(0x00000, 0x04000), (0x04000, 0x3C000), (0x40000, 0xC0000)]:
        c = a + b - 2; cr = binascii.crc_hqx(bytes(fw[a:c]), 0xFFFF); fw[c] = (cr >> 8) & 0xFF; fw[c + 1] = cr & 0xFF; allowed |= {c, c + 1}
    diffs = [i for i in range(len(orig)) if orig[i] != fw[i]]; extra = [i for i in diffs if i not in allowed]
    assert not extra, 'fora: %s' % [hex(BASE + x) for x in extra]
    # as contas nativas originais ficam intactas
    for name, s, e, rs, tail in COPIES: assert fw[o(s):o(e)] == orig[o(s):o(e)]
    open(out, 'wb').write(fw)
    if not quiet:
        print('  stub %d B @%08X | copias: %s | fim %08X (livre ate %08X)' % (len(stub), CAVE, ' '.join('%s@%08X(%dB)' % (n, a, len(b)) for (n, _, _, _, _), (a, b) in zip(COPIES, blobs)), addr, CAVE_END))
    print('  diff vs v12: %d | fora: 0 | sha1 %s -> %s  %s' % (len(diffs), hashlib.sha1(orig).hexdigest()[:8], hashlib.sha1(bytes(fw)).hexdigest()[:8], os.path.basename(out)))

NOVOS = r'C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\Novos'
V12 = {'ASV': 'MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v12_Altura2_Agrupado_BlocoSel_Formato.bin',
       'ForHer': 'MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v12_Altura2_Agrupado_BlocoSel_Formato.bin'}
if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'test'
    if mode == 'test':
        sfx = ('_d' + os.environ['DBG']) if os.environ.get('DBG', '0') != '0' else ''
        build(os.path.join(NOVOS, V12['ASV']), os.path.join(HERE, 'ASV_v14%s.bin' % sfx))
        if not sfx: build(os.path.join(NOVOS, V12['ForHer']), os.path.join(HERE, 'FH_v14.bin'), quiet=True)
    elif mode == 'final':
        for name, fn in V12.items():
            build(os.path.join(NOVOS, fn), os.path.join(NOVOS, fn.replace('v12_Altura2_Agrupado_BlocoSel_Formato', 'v14_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo')), quiet=True)
