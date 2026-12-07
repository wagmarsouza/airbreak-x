# -*- coding: utf-8 -*-
"""v12 = v11 + formato dos valores igual aos prints 202/204 (pedido do usuario 2026-11-11):
 (a) Target Va com unidade ("5.2L/min"): 0x080620AC  movs r2,#0 -> movs r2,#1
     (r2 do ctor numerico 0x0806645C = flags do item; bit0 = mostrar unidade, como Height que usa r2=1)
 (b) Target Pt Rate sem decimal ("15"): descritor g4 de IBR (var 0x1EC) @0x0800817C, campo decimals
     (+0x14 = 0x08008190) 1 -> 0  (o registro do 0202 e identico exceto esse byte = 0)
 (c) rotulo "Auto EPAP": string @0x08018934 "AutoEPAP\0\0\0\0" -> "Auto EPAP\0\0\0" (cabe no slot de 12 B)
CRC dos blocos CCX e CDX recalculados."""
import binascii,hashlib,os,sys
BASE=0x08000000
EDITS=[(0x080620AC,bytes.fromhex('0022'),bytes.fromhex('0122')),
       (0x08008190,b'\x01',b'\x00'),
       (0x08018934,b'AutoEPAP\x00\x00\x00\x00',b'Auto EPAP\x00\x00\x00')]
def o(a):return a-BASE
def build(src,out):
    orig=open(src,'rb').read();fw=bytearray(orig);allowed=set()
    assert fw[o(0x0800817C):o(0x0800817C)+4]==bytes.fromhex('07000d00') and fw[o(0x0800817C)+6:o(0x0800817C)+8]==bytes.fromhex('0e00'),'descritor IBR inesperado'
    for a,old,new in EDITS:
        assert len(old)==len(new) and fw[o(a):o(a)+len(old)]==old,'site %08X = %s'%(a,fw[o(a):o(a)+len(old)].hex())
        fw[o(a):o(a)+len(new)]=new; allowed|=set(range(o(a),o(a)+len(new)))
    for a,b in [(0x00000,0x04000),(0x04000,0x3C000),(0x40000,0xC0000)]:
        c=a+b-2;cr=binascii.crc_hqx(bytes(fw[a:c]),0xFFFF);fw[c]=(cr>>8)&0xFF;fw[c+1]=cr&0xFF;allowed|={c,c+1}
    diffs=[i for i in range(len(orig)) if orig[i]!=fw[i]];extra=[i for i in diffs if i not in allowed]
    assert not extra,'fora: %s'%[hex(BASE+x) for x in extra]
    open(out,'wb').write(fw)
    print('  diff vs v11: %d %s | sha1 %s -> %s  %s'%(len(diffs),[hex(BASE+x) for x in diffs],hashlib.sha1(orig).hexdigest()[:8],hashlib.sha1(bytes(fw)).hexdigest()[:8],os.path.basename(out)))
NOVOS=r'C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\Novos'
HERE=os.path.dirname(os.path.abspath(__file__))
V11={'ASV':'MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v11_Altura2_Agrupado_BlocoSel.bin',
     'ForHer':'MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v11_Altura2_Agrupado_BlocoSel.bin'}
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'test'
    if mode=='test':
        build(os.path.join(NOVOS,V11['ASV']),os.path.join(HERE,'ASV_v12.bin'))
        build(os.path.join(NOVOS,V11['ForHer']),os.path.join(HERE,'FH_v12.bin'))
    elif mode=='final':
        for name,fn in V11.items():
            build(os.path.join(NOVOS,fn),os.path.join(NOVOS,fn.replace('v11_Altura2_Agrupado_BlocoSel','v12_Altura2_Agrupado_BlocoSel_Formato')))
