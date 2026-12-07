# -*- coding: utf-8 -*-
"""Cluster readouts: gatear AMBAS as linhas (topo+base) do render 0x0806D55E p/ READOUTS.
Readout = vtable 0x080f2bb8 (numeric) E bit5 de item[+0x10] setado (dimmed). (Mode/Height=0x080f3714 NAO).
- topo @0x0806D58A (bl 0x806a2bc): r4=item valido -> stub1.
- base: patch @0x0806D5A8 (antes do pop) -> stub2 (replica subs/pop/args + gate)."""
import binascii,hashlib,struct,os
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
BASE=0x08000000
A2BC=0x0806A2BC
PATCH_TOP=0x0806D58A
PATCH_BOT=0x0806D5A8
STUB1=0x080FF664
STUB2=0x080FF6A0
NUMVT=0x080f2bb8
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
def o(a):return a-BASE
def enc_bl(pc,t,link=True):
    off=t-(pc+4);S=(off>>24)&1;i1=(off>>23)&1;i2=(off>>22)&1;im10=(off>>12)&0x3FF;im11=(off>>1)&0x7FF
    j1=(~(i1^S))&1;j2=(~(i2^S))&1;h1=0xF000|(S<<10)|im10;h2=(0xD000 if link else 0x9000)|(j1<<13)|(j2<<11)|im11
    return bytes([h1&0xFF,h1>>8,h2&0xFF,h2>>8])
# is_readout check (14 bytes): r12=item[0]; r3=0x080f2bb8; cmp; bne +; ldrb bit5; lsls; bmi +
def build(src,out,verbose=True,bottom=True):
    orig=open(src,'rb').read();fw=bytearray(orig)
    assert fw[o(PATCH_TOP):o(PATCH_TOP)+4]==enc_bl(PATCH_TOP,A2BC),'PATCH_TOP'
    assert fw[o(PATCH_BOT):o(PATCH_BOT)+2]==bytes([0x6A,0x1E]),'PATCH_BOT'
    s2=bytearray()
    assert fw[o(STUB1):o(STUB1)+0x70]==b'\xff'*0x70,'cave'
    # readout = item[+0xa] (var-id) em {0x14C,0x14D,0x14E}. check: ldrh; subw #0x14C; cmp #2; bls=readout
    # STUB1 (topo): draw se NAO-readout; skip se readout
    s1=bytearray()
    s1+=bytes([0x63,0x89])             # ldrh r3,[r4,#0xa]  (var-id)
    s1+=bytes([0xA3,0xF2,0x4C,0x13])   # subw r3,r3,#0x14C
    s1+=bytes([0x02,0x2B])             # cmp r3,#2
    s1+=bytes([0x01,0xD9])             # bls skip1 (+2: readout -> pula b.w)
    s1+=enc_bl(STUB1+len(s1),A2BC,link=False)  # draw1: b.w 0x806a2bc
    s1+=bytes([0x70,0x47])             # skip1: bx lr
    fw[o(STUB1):o(STUB1)+len(s1)]=s1
    fw[o(PATCH_TOP):o(PATCH_TOP)+4]=enc_bl(PATCH_TOP,STUB1)
    # STUB2 (base): subs + is_readout + pop + (draw|skip) -- SO se bottom=True
    if bottom:
        # base gateia {Va Pret=0x1ED, MV=0x14C, Vc=0x14D} (NAO Vt-kg=0x14E, mantem fim do bloco)
        s2+=bytes([0x6A,0x1E])             # subs r2,r5,#1
        s2+=bytes([0x63,0x89])             # ldrh r3,[r4,#0xa]
        s2+=bytes([0xA3,0xF2,0x4C,0x13])   # subw r3,r3,#0x14C
        s2+=bytes([0x01,0x2B])             # cmp r3,#1  (0x14C/0x14D)
        s2+=bytes([0x0B,0xD9])             # bls isro
        s2+=bytes([0x63,0x89])             # ldrh r3,[r4,#0xa]
        s2+=bytes([0x40,0xF2,0xED,0x1C])   # movw r12,#0x1ED
        s2+=bytes([0x63,0x45])             # cmp r3,r12
        s2+=bytes([0x06,0xD0])             # beq isro (Va Pret)
        s2+=bytes([0xBD,0xE8,0x38,0x40])   # notro: pop.w {r3,r4,r5,lr}
        s2+=bytes([0x01,0x46])             # mov r1,r0
        s2+=bytes([0x4F,0xF0,0x00,0x00])   # mov.w r0,#0
        s2+=enc_bl(STUB2+len(s2),A2BC,link=False)  # b.w 0x806a2bc
        s2+=bytes([0xBD,0xE8,0x38,0x40])   # isro: pop.w {r3,r4,r5,lr}
        s2+=bytes([0x70,0x47])             # bx lr
        fw[o(STUB2):o(STUB2)+len(s2)]=s2
        fw[o(PATCH_BOT):o(PATCH_BOT)+4]=enc_bl(PATCH_BOT,STUB2)
    for a,b in [(0x00000,0x04000),(0x04000,0x3C000),(0x40000,0xC0000)]:
        c=a+b-2;cr=binascii.crc_hqx(bytes(fw[a:c]),0xFFFF);fw[c]=(cr>>8)&0xFF;fw[c+1]=cr&0xFF
    allowed=set(range(o(STUB1),o(STUB1)+len(s1)))|set(range(o(STUB2),o(STUB2)+len(s2)))
    allowed|=set(range(o(PATCH_TOP),o(PATCH_TOP)+4))|set(range(o(PATCH_BOT),o(PATCH_BOT)+4))
    cdx=0x40000+0xC0000-2;allowed|={cdx,cdx+1}
    diffs=[i for i in range(len(orig)) if orig[i]!=fw[i]];extra=[i for i in diffs if i not in allowed]
    if verbose:
        print('  diff vs v3:',len(diffs),'| fora:',len(extra))
        print('  -- STUB1 --');[print('   %08X %-9s %s'%(i.address,i.mnemonic,i.op_str)) for i in md.disasm(bytes(s1),STUB1)]
        print('  -- STUB2 --');[print('   %08X %-9s %s'%(i.address,i.mnemonic,i.op_str)) for i in md.disasm(bytes(s2),STUB2)]
    assert not extra,'fora: %s'%[hex(BASE+x) for x in extra]
    open(out,'wb').write(fw)
    print('  sha1',hashlib.sha1(orig).hexdigest()[:8],'->',hashlib.sha1(bytes(fw)).hexdigest()[:8])
NOVOS=r'C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\Novos'
SP=r'C:\Users\USER\AppData\Local\Temp\claude\8cb54485e0ad9c08\e62d8120-4694-4ff2-abf6-6cedee1f5ce3\scratchpad'
import sys
mode = sys.argv[1] if len(sys.argv)>1 else 'top'
V3={'ASV':'MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v3_Altura2.bin',
    'ForHer':'MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v3_Altura2.bin'}
if mode=='final':
    for name,fn in V3.items():
        out=os.path.join(NOVOS,fn.replace('ComoQuero_v3_Altura2','ComoQuero_v8_Altura2_Agrupado'))
        print('=== %s v8 FINAL (topo 0x14C-E + base 0x14B-D) ==='%name); build(os.path.join(NOVOS,fn),out,bottom=True)
elif mode=='test7':
    build(os.path.join(NOVOS,V3['ASV']),os.path.join(SP,'ASV_cluster7.bin'),bottom=True)
else:
    _out = 'ASV_cluster3.bin' if mode!='top' else 'ASV_cluster_top.bin'
    print('=== build bottom=%s -> %s ==='%(mode!='top',_out))
    build(os.path.join(NOVOS,V3['ASV']),os.path.join(SP,_out),bottom=(mode!='top'))
