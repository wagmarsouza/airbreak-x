# -*- coding: utf-8 -*-
"""ComoQuero v2 = Move1 (therapy: bloco custom apos Va Pret) + Move2 (config: Unids Altura apos Unid Temper).
Mesma tecnica (hook de secao). Diff-control estrito (4 sites + CRC CDX). NAO flashar."""
import binascii, hashlib, os
BASE = 0x08000000
THER_STUB = 0x080FF228   # therapy stub (section 0)
CFG_STUB  = 0x080FF238   # config stub (section 4) = Unids Altura
ADD_ITEM  = 0x08064E8C
# Move1 therapy:
M1_INSTALL = 0x080620BE  # append Va Pret -> install therapy hook
M1_RESTORE = 0x08062414  # Mascara -> restore stock
# Move2 config:
M2_INSTALL = 0x0806281A  # append Unid Temper -> install config hook
M2_RESTORE = 0x080628D2  # atual config hook -> restore stock
BLOCKS = [("BLX",0x00000,0x04000), ("CCX",0x04000,0x3C000), ("CDX",0x40000,0xC0000)]

def enc_bl(pc, target):
    off = target - (pc + 4)
    S=(off>>24)&1; i1=(off>>23)&1; i2=(off>>22)&1
    imm10=(off>>12)&0x3FF; imm11=(off>>1)&0x7FF
    j1=(~(i1^S))&1; j2=(~(i2^S))&1
    h1=0xF000|(S<<10)|imm10; h2=0xD000|(j1<<13)|(j2<<11)|imm11
    return bytes([h1&0xFF,h1>>8,h2&0xFF,h2>>8])
def fix_crcs(fw):
    for _n,off,size in BLOCKS:
        c=off+size-2; crc=binascii.crc_hqx(bytes(fw[off:c]),0xFFFF); fw[c]=(crc>>8)&0xFF; fw[c+1]=crc&0xFF
def check_crcs(fw):
    return all(binascii.crc_hqx(bytes(fw[off:off+size]),0xFFFF)==0 for _n,off,size in BLOCKS)
def o(a): return a-BASE

BASES = {
 "ASV":    r"C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401.bin",
 "ForHer": r"C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401.bin",
}
OUT = r"C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\Novos"
for name, path in BASES.items():
    orig = open(path,"rb").read(); fw = bytearray(orig)
    # verificacao-por-construcao dos 4 sites (stock esperado) senao ABORTA
    assert fw[o(M1_INSTALL):o(M1_INSTALL)+4]==enc_bl(M1_INSTALL,ADD_ITEM), "%s M1_INSTALL nao e stock append"%name
    assert fw[o(M1_RESTORE):o(M1_RESTORE)+4]==enc_bl(M1_RESTORE,THER_STUB), "%s M1_RESTORE nao e therapy hook"%name
    assert fw[o(M2_INSTALL):o(M2_INSTALL)+4]==enc_bl(M2_INSTALL,ADD_ITEM), "%s M2_INSTALL nao e stock append"%name
    assert fw[o(M2_RESTORE):o(M2_RESTORE)+4]==enc_bl(M2_RESTORE,CFG_STUB), "%s M2_RESTORE nao e config hook"%name
    # aplica Move1 + Move2
    fw[o(M1_INSTALL):o(M1_INSTALL)+4]=enc_bl(M1_INSTALL,THER_STUB)
    fw[o(M1_RESTORE):o(M1_RESTORE)+4]=enc_bl(M1_RESTORE,ADD_ITEM)
    fw[o(M2_INSTALL):o(M2_INSTALL)+4]=enc_bl(M2_INSTALL,CFG_STUB)
    fw[o(M2_RESTORE):o(M2_RESTORE)+4]=enc_bl(M2_RESTORE,ADD_ITEM)
    fix_crcs(fw); assert check_crcs(fw), "%s CRC"%name
    allowed=set()
    for a in (M1_INSTALL,M1_RESTORE,M2_INSTALL,M2_RESTORE): allowed|=set(range(o(a),o(a)+4))
    cdx=0x40000+0xC0000-2; allowed|={cdx,cdx+1}
    diffs=[i for i in range(len(orig)) if orig[i]!=fw[i]]; extra=[i for i in diffs if i not in allowed]
    print("=== %s ==="%name, "| diff bytes:",len(diffs),"| fora permitido:",len(extra))
    assert not extra, "%s diff fora do escopo: %s"%(name,[hex(BASE+x) for x in extra])
    outp=os.path.join(OUT, os.path.basename(path).replace(".bin","-ordem_ComoQuero_v2.bin"))
    open(outp,"wb").write(fw)
    print("  Move1: 0x620BE/0x62414 | Move2: 0x6281A/0x628D2 | CRC CDX fold:",check_crcs(fw))
    print("  sha1 base",hashlib.sha1(orig).hexdigest()[:8],"-> v2",hashlib.sha1(bytes(fw)).hexdigest()[:8])
    print("  ->",outp)
print("\nOK: 2 binarios ComoQuero_v2 (Move1+Move2) gerados. diff so ordem+CRC, fold 0/0/0. NADA flasheado.")
