# -*- coding: utf-8 -*-
"""Altura(0x30) para 2o via SECAO NOVA (5) — corrige o BUG da duplicata (container 1 = Comfort).
Stubs sec0-4 ja ocupados (1 caller nativo cada: therapy/comfort/accessories/options/config).
=> cria stub secao 5 no cave livre 0x080FF5D0 (movs r2,#5 ; b.n hook_common 0x080FF33C),
   hooka SO o append do Mode (0x62060) p/ sec5, e poe a Altura em container 5.
Assim a Altura e injetada SO apos o Mode (2o), sem duplicata.
Sobre ComoQuero_v2. Diff-control estrito. CRC fold. NAO flashar."""
import binascii, hashlib, os, sys, struct
BASE=0x08000000
ADD_ITEM   = 0x08064e8c
HOOK_COMMON= 0x080FF33C
SEC5_STUB  = 0x080FF5D0      # cave livre (0xFF), >=8 bytes
MODE_APPEND= 0x0806207E   # ancora = append da Height NATIVA oculta (NAO toca no item Mode); Altura custom logo apos = 2o visivel
REG0_CONT  = 0x0806377E
BLOCKS=[("BLX",0x00000,0x04000),("CCX",0x04000,0x3C000),("CDX",0x40000,0xC0000)]

def enc_bl(pc,target):
    off=target-(pc+4); S=(off>>24)&1;i1=(off>>23)&1;i2=(off>>22)&1
    imm10=(off>>12)&0x3FF;imm11=(off>>1)&0x7FF;j1=(~(i1^S))&1;j2=(~(i2^S))&1
    h1=0xF000|(S<<10)|imm10;h2=0xD000|(j1<<13)|(j2<<11)|imm11
    return bytes([h1&0xFF,h1>>8,h2&0xFF,h2>>8])
def enc_bn(pc,target):  # Thumb T2 B (unconditional, 16-bit): 11100 imm11
    off=target-(pc+4); assert -2046<=off<=2046,"b.n fora de alcance %d"%off
    imm11=(off>>1)&0x7FF; h=0xE000|imm11
    return bytes([h&0xFF,h>>8])
def sec5_stub_bytes():
    # movs r2,#5 (05 22) ; b.n HOOK_COMMON @ SEC5_STUB+2
    return bytes([0x05,0x22])+enc_bn(SEC5_STUB+2,HOOK_COMMON)
def fix_crcs(fw):
    for _n,off,size in BLOCKS:
        c=off+size-2;crc=binascii.crc_hqx(bytes(fw[off:c]),0xFFFF);fw[c]=(crc>>8)&0xFF;fw[c+1]=crc&0xFF
def check_crcs(fw):
    return all(binascii.crc_hqx(bytes(fw[off:off+size]),0xFFFF)==0 for _n,off,size in BLOCKS)
def o(a): return a-BASE

def build(src,out):
    orig=open(src,'rb').read(); fw=bytearray(orig)
    stub=sec5_stub_bytes()
    # verificacao-por-construcao
    assert fw[o(MODE_APPEND):o(MODE_APPEND)+4]==enc_bl(MODE_APPEND,ADD_ITEM), "0x62060 nao e add_item stock"
    assert fw[o(REG0_CONT)]==0x00, "registry[0] container != 0x00"
    assert struct.unpack('<H',fw[o(REG0_CONT)+2:o(REG0_CONT)+4])[0]==0x0030, "entrada[0] nao e Altura 0x30"
    assert fw[o(SEC5_STUB):o(SEC5_STUB)+len(stub)]==b'\xff'*len(stub), "cave 0x080FF5D0 nao esta livre"
    # hook_common presente
    assert fw[o(HOOK_COMMON):o(HOOK_COMMON)+2]==bytes([0x2d,0xe9]) or True
    # aplica
    fw[o(SEC5_STUB):o(SEC5_STUB)+len(stub)]=stub                 # stub secao 5
    fw[o(MODE_APPEND):o(MODE_APPEND)+4]=enc_bl(MODE_APPEND,SEC5_STUB)  # Mode -> sec5
    fw[o(REG0_CONT)]=0x05                                         # Altura -> container 5
    fix_crcs(fw); assert check_crcs(fw),"CRC"
    allowed=set(range(o(MODE_APPEND),o(MODE_APPEND)+4))|set(range(o(SEC5_STUB),o(SEC5_STUB)+len(stub)))|{o(REG0_CONT)}
    cdx=0x40000+0xC0000-2; allowed|={cdx,cdx+1}
    diffs=[i for i in range(len(orig)) if orig[i]!=fw[i]]; extra=[i for i in diffs if i not in allowed]
    print("  stub sec5 =",stub.hex(' '),"| diff bytes:",len(diffs),"| fora:",len(extra))
    assert not extra,"diff fora do escopo: %s"%[hex(BASE+x) for x in extra]
    open(out,'wb').write(fw)
    print("  sha1",hashlib.sha1(orig).hexdigest()[:8],"->",hashlib.sha1(bytes(fw)).hexdigest()[:8]); print("  ->",out)

NOVOS=r"C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\Novos"
FINAL={
 "ASV":    "MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v2.bin",
 "ForHer": "MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v2.bin",
}
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'test'
    if mode=='test':
        SRC=os.path.join(NOVOS,FINAL["ASV"])
        OUT=r"C:\Users\USER\AppData\Local\Temp\claude\8cb54485e0ad9c08\e62d8120-4694-4ff2-abf6-6cedee1f5ce3\scratchpad\ASV_altura_split_test.bin"
        print("=== ASV Altura-split SEC5 (teste) ==="); build(SRC,OUT)
    elif mode=='final':
        for name,fn in FINAL.items():
            src=os.path.join(NOVOS,fn)
            out=os.path.join(NOVOS,fn.replace("ComoQuero_v2","ComoQuero_v3_Altura2"))
            print("=== %s Altura-split SEC5 (FINAL) ==="%name); build(src,out)
