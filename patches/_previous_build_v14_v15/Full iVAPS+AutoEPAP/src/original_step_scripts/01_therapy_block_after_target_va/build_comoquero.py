# -*- coding: utf-8 -*-
"""Constroi os 2 binarios ComoQuero: move o bloco custom p/ apos Va Pret (edit minimo provado,
MENU_HOOK_MECHANISM_EN.md): 0x620BE install BL stub; 0x62414 restore BL stock. + CRC. Diff-control estrito."""
import binascii, hashlib, os
BASE = 0x08000000
STUB = 0x080FF228      # therapy stub (section 0) — confirmado nos dois bases
ADD_ITEM = 0x08064E8C
A_VAPRET = 0x080620BE  # append de Va Pret (instalar hook aqui)
A_MASCARA = 0x08062414 # hook atual (restaurar stock aqui)
BLOCKS = [("BLX",0x00000,0x04000), ("CCX",0x04000,0x3C000), ("CDX",0x40000,0xC0000)]

def encode_thumb_bl(pc, target):
    off = target - (pc + 4)
    S=(off>>24)&1; i1=(off>>23)&1; i2=(off>>22)&1
    imm10=(off>>12)&0x3FF; imm11=(off>>1)&0x7FF
    j1=(~(i1^S))&1; j2=(~(i2^S))&1
    h1=0xF000|(S<<10)|imm10; h2=0xD000|(j1<<13)|(j2<<11)|imm11
    return bytes([h1&0xFF,h1>>8,h2&0xFF,h2>>8])

def fix_crcs(fw):
    for _n,off,size in BLOCKS:
        c=off+size-2; crc=binascii.crc_hqx(bytes(fw[off:c]),0xFFFF)
        fw[c]=(crc>>8)&0xFF; fw[c+1]=crc&0xFF

def check_crcs(fw):
    return all(binascii.crc_hqx(bytes(fw[off:off+size]),0xFFFF)==0 for _n,off,size in BLOCKS)

def o(a): return a-BASE

BASES = {
 "ASV":    r"C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401.bin",
 "ForHer": r"C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401.bin",
}
OUTDIR = r"C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\Novos"

for name, path in BASES.items():
    orig = open(path,"rb").read()
    fw = bytearray(orig)
    # verificacao-por-construcao: o base TEM de ter o padrao esperado, senao ABORTA
    assert fw[o(A_VAPRET):o(A_VAPRET)+4] == bytes.fromhex("02f0e5fe"), "%s: 0x620BE nao e BL stock!" % name
    assert fw[o(A_MASCARA):o(A_MASCARA)+4] == bytes.fromhex("9cf008ff"), "%s: 0x62414 nao e BL stub!" % name
    # aplica
    fw[o(A_VAPRET):o(A_VAPRET)+4]   = encode_thumb_bl(A_VAPRET, STUB)       # install hook apos Va Pret
    fw[o(A_MASCARA):o(A_MASCARA)+4] = encode_thumb_bl(A_MASCARA, ADD_ITEM)  # restore stock em Mascara
    fix_crcs(fw)
    assert check_crcs(fw), "%s: CRC fold != 0" % name
    # DIFF-CONTROL: so podem mudar os 2 sites + os 2 bytes do CRC do CDX (0xFFFFE)
    allowed = set(range(o(A_VAPRET),o(A_VAPRET)+4)) | set(range(o(A_MASCARA),o(A_MASCARA)+4))
    cdx_crc = 0x40000+0xC0000-2; allowed |= {cdx_crc, cdx_crc+1}
    diffs = [i for i in range(len(orig)) if orig[i]!=fw[i]]
    extra = [i for i in diffs if i not in allowed]
    print("=== %s ===" % name)
    print("  bytes diferentes:", len(diffs), "| fora do permitido:", len(extra))
    assert not extra, "%s: diff FORA do escopo em %s -> ABORTA" % (name, [hex(BASE+x) for x in extra])
    print("  0x620BE:", orig[o(A_VAPRET):o(A_VAPRET)+4].hex(" "), "->", fw[o(A_VAPRET):o(A_VAPRET)+4].hex(" "))
    print("  0x62414:", orig[o(A_MASCARA):o(A_MASCARA)+4].hex(" "), "->", fw[o(A_MASCARA):o(A_MASCARA)+4].hex(" "))
    print("  CRC CDX @0xFFFFE:", orig[cdx_crc:cdx_crc+2].hex(" "), "->", fw[cdx_crc:cdx_crc+2].hex(" "), "| fold", check_crcs(fw))
    outname = os.path.basename(path).replace(".bin","-ordem_ComoQuero.bin")
    outp = os.path.join(OUTDIR, outname)
    open(outp,"wb").write(fw)
    print("  sha1 base", hashlib.sha1(orig).hexdigest()[:8], "-> ComoQuero", hashlib.sha1(bytes(fw)).hexdigest()[:8])
    print("  gravado:", outp)
print("\nOK: 2 binarios ComoQuero gerados (edit minimo provado, diff so ordem+CRC, funcionalidade preservada). NADA flasheado.")
