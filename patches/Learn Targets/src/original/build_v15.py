# -*- coding: utf-8 -*-
"""GERADOR DOS v15 (entregaveis para TESTE do usuario; NAO FLASHAR sem decisao dele - R84): v14 + item Learn Targets + paginas 15 (Learn Targets) e 16 (Targets Learnt).
Compila lt_pages.c com arm-none-eabi-gcc no bloco FF 0xFD530.. do v14, aplica a receita de paginas extras do airbreak
(python/patch-airsense.py custom_patch_menu_hooks, SX567-0401: 5 pontos) e os dois ganchos. Fonte = v14 (so leitura)."""
import binascii, hashlib, os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = 0x08000000
N = r'C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\Novos'
SRC = {'ASV': N + r'\MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v14_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo.bin',
       'ForHer': N + r'\MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v14_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo.bin'}
SHA = {'ASV': '7d6839e1', 'ForHer': '53d5671c'}
PAYLOAD = 0x080FD530; PAYLOAD_MAX = 0x080FF228
SYMS = {'fw_malloc': 0x08063D5D, 'fw_add_item': 0x08064E8D, 'fw_gui_create_menus': 0x08061435, 'fw_scrollbar_init': 0x08065359,
        'fw_page_action': 0x08063C29, 'fw_back_button': 0x08065605, 'fw_text_or_float': 0x08065D55, 'fw_numeric_var': 0x0806645D,
        'fw_static_string': 0x08065FD5, 'fw_setvar_action': 0x08063BD9, 'fw_var_button': 0x0806568F, 'fw_memcpy': 0x0806852D,
        'fw_variable_set': 0x08066E7F, 'fw_variable_get': 0x08066FC7, 'fw_snprintf': 0x0806D499, 'fw_item_draw_bg': 0x0806D55F, 'fw_style_for_state': 0x0806B287, 'fw_gui_set_color': 0x0806A215, 'fw_item_draw_icon': 0x0806E3C9, 'fw_gui_set_text_mode': 0x0806A21D, 'fw_gui_font_default': 0x0806B243, 'fw_gui_set_text_align': 0x0806A221, 'fw_item_height': 0x0806D47D, 'fw_gui_disp_string_at': 0x0806A23B, 'fw_language': 0x0806D161, 'fw_static_draw': 0x08066015, 'fw_setvar_bit_clear': 0x0806710B, 'fw_goto_default_page': 0x08063C53}
SITE_MASK = 0x08062414; SITE_CREATE = 0x0806E28C; SITE_DEFPAGE = 0x08063C58
SITE_PAGEVAR = 0x0806E2F6; SITE_ITEMVAR = 0x0806E314; FW_VARIABLE_GET = 0x08066FC6
TWIN = None   # (literal_120000_novo, canal5D_novo) para a gemea de tempo encurtado
RECIPE = [  # (file_off, antes, depois, nome) - identico ao patcher do airbreak
    (0x6E342, '207804eb80002946c06b', 'e06b227850f822002946', 'page_direct'),
    (0x6E362, '207804eb80000021c06b7047', 'e06b227850f8220000217047', 'page_zero'),
    (0x6E378, '207804eb8000c06b7047', 'e06b227850f822007047', 'page_get'),
    (0x6E382, '207804eb8000c06b0168c96a0847', 'e06b217850f821000168c96a0847', 'page_activate'),
]
LIMIT_SITE = 0x6E2FC; TOTAL_PAGES = 17
def o(a): return a - BASE
def enc_bl(pc, t):
    off = (t & ~1) - (pc + 4); assert -(1 << 24) <= off < (1 << 24)
    S = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ S)) & 1; j2 = (~(i2 ^ S)) & 1
    return struct.pack('<HH', 0xF000 | (S << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))
def compile_payload():
    ld = os.path.join(HERE, 'lt_pages_v15.ld')
    open(ld, 'w', newline='\n').write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }\n' % PAYLOAD)
    elf = os.path.join(HERE, 'lt_pages_v15.elf'); binp = os.path.join(HERE, 'lt_pages_v15.bin')
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
           '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-Wl,-T,' + ld.replace('\\', '/'), '-Wl,--build-id=none'] + ['-Wl,--defsym=%s=0x%08X' % kv for kv in SYMS.items()] + \
          ['-o', elf, os.path.join(HERE, 'lt_pages_v15.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', elf, binp])
    nm = subprocess.check_output(['arm-none-eabi-nm', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    data = open(binp, 'rb').read()
    assert PAYLOAD + len(data) <= PAYLOAD_MAX, 'payload grande demais'
    return data, sym
def build(name, out, data, sym, twin=None, valido=False):
    orig = open(SRC[name], 'rb').read(); fw = bytearray(orig)
    assert hashlib.sha1(orig).hexdigest().startswith(SHA[name])
    allowed = set()
    def put(off, new, old=None, what=''):
        if old is not None: assert bytes(fw[off:off + len(old)]) == old, '%s: bytes inesperados em 0x%X (%s)' % (what, off, bytes(fw[off:off+len(old)]).hex())
        fw[off:off + len(new)] = new; allowed.update(range(off, off + len(new)))
    assert fw[o(PAYLOAD):o(PAYLOAD) + len(data)] == b'\xff' * len(data), 'bloco do payload nao esta livre'
    put(o(PAYLOAD), data)
    put(o(SITE_MASK), enc_bl(SITE_MASK, sym['lt_hook_mask']), enc_bl(SITE_MASK, 0x08064E8C), 'gancho Mask')
    put(o(SITE_CREATE), enc_bl(SITE_CREATE, sym['lt_create_pages']), bytes.fromhex('f3f7d2f8'), 'page_create')
    put(o(SITE_DEFPAGE), enc_bl(SITE_DEFPAGE, sym['lt_default_page_hook']), bytes.fromhex('90f82010'), 'pagina padrao')
    put(o(SITE_PAGEVAR), enc_bl(SITE_PAGEVAR, sym['lt_page_var_hook']), enc_bl(SITE_PAGEVAR, FW_VARIABLE_GET), 'page_sync: leitura da pagina')
    put(o(SITE_ITEMVAR), enc_bl(SITE_ITEMVAR, sym['lt_item_var_hook']), enc_bl(SITE_ITEMVAR, FW_VARIABLE_GET), 'page_sync: leitura do item')
    put(0x85B9, bytes([0x0F]), bytes([0x0D]), 'ZRM.perm_mask 0xDFF->0xFFF (libera o estado 9 = aprendizado)')
    for off, a, b, nm_ in RECIPE: put(off, bytes.fromhex(b), bytes.fromhex(a), nm_)
    put(LIMIT_SITE, bytes([TOTAL_PAGES]), bytes([15]), 'page_limit'); assert fw[LIMIT_SITE + 1] == 0x2F
    if valido:
        put(0xD438E, bytes.fromhex('00bf'), bytes.fromhex('d0b1'), 'GEMEA DE BANCADA: validacao sempre valida')
    if twin:
        put(0xD47FC, struct.pack('<I', twin[0]), struct.pack('<I', 120000), 'gemea: duracao')
        v = twin[1]; put(0xD4766, struct.pack('<HH', 0xF240 | ((v >> 11) & 1) << 10 | (v >> 12) & 0xF, ((v >> 8) & 7) << 12 | 1 << 8 | v & 0xFF), bytes.fromhex('47f23051'), 'gemea: canal 5D')
    for a, b in [(0x00000, 0x04000), (0x04000, 0x3C000), (0x40000, 0xC0000)]:
        c = a + b - 2; cr = binascii.crc_hqx(bytes(fw[a:c]), 0xFFFF); fw[c] = (cr >> 8) & 0xFF; fw[c + 1] = cr & 0xFF
        assert binascii.crc_hqx(bytes(fw[a:a + b]), 0xFFFF) == 0
    diffs = [i for i in range(len(fw)) if fw[i] != orig[i]]
    assert all(d in allowed or d in (0xFFFFE, 0xFFFFF, 0x3FFFE, 0x3FFFF) for d in diffs), 'diferenca fora do previsto'
    open(out if os.path.isabs(out) else os.path.join(HERE, out), 'wb').write(fw)
    print('%s: payload %d B @%08X | diff vs v14: %d bytes | sha1 %s  %s' % (name, len(data), PAYLOAD, len(diffs), hashlib.sha1(bytes(fw)).hexdigest()[:8], out))
OUT = {'ASV': N + r'\MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v15_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets.bin',
       'ForHer': N + r'\MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v15_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets.bin'}
if __name__ == '__main__':
    data, sym = compile_payload()
    print('simbolos: lt_hook_mask=%08X lt_create_pages=%08X lt_default_page_hook=%08X' % (sym['lt_hook_mask'], sym['lt_create_pages'], sym['lt_default_page_hook']))
    for name in ('ASV', 'ForHer'):
        if os.path.exists(OUT[name]) and '--sobrescrever' not in sys.argv:
            print('JA EXISTE (use --sobrescrever):', OUT[name]); continue
        build(name, OUT[name], data, sym)
        for src in SRC.values(): assert hashlib.sha1(open(src, 'rb').read()).hexdigest()[:8] in SHA.values()   # v14 intactos
    if '--gemeas' in sys.argv:   # bancada do MESMO payload com o tempo encurtado; NAO sao entregaveis
        G = sys.argv[sys.argv.index('--gemeas') + 1]; os.makedirs(G, exist_ok=True)
        build('ASV', os.path.join(G, 'BENCH_GEMEA_60s_ASV_NAO_FLASHAR.bin'), data, sym, twin=(6000, 1000))
        build('ASV', os.path.join(G, 'BENCH_GEMEA_20s_ASV_NAO_FLASHAR.bin'), data, sym, twin=(2000, 500))
        build('ForHer', os.path.join(G, 'BENCH_GEMEA_60s_ForHer_NAO_FLASHAR.bin'), data, sym, twin=(6000, 1000))
        build('ASV', os.path.join(G, 'BENCH_GEMEA_20s_VALIDO_FORCADO_ASV_NAO_FLASHAR.bin'), data, sym, twin=(2000, 500), valido=True)
        build('ForHer', os.path.join(G, 'BENCH_GEMEA_20s_VALIDO_FORCADO_ForHer_NAO_FLASHAR.bin'), data, sym, twin=(2000, 500), valido=True)
