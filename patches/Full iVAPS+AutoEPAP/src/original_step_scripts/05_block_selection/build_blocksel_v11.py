# -*- coding: utf-8 -*-
"""v11 = v8 + bloco iVAPS como UNIDADE (espelha print 202/204):
 SITE1 0x08064F5A  bl  STUB1 : scan do dial pula readout (vtable numerico 0x080F2BB8 E var-id 0x14C..0x14E)
 SITE2 0x08064F62  b.w STUB2 : selecao passo-a-passo ate o alvo (scroll stock correto) + mantem o
                               bloco inteiro na tela quando o alvo tem readouts presos
 SITE3 0x080651BC  bl  STUB3 : barra azul de selecao (fundo da lista 0x0806518C) cobre item+readouts
NAO toca 0x0806E4C2 (visibilidade) nem o desenho dos itens. Stubs: stub_v11.s (arm-none-eabi-as)."""
import binascii,hashlib,os,sys
BASE=0x08000000
CAVE=0x080FF6D0
SITES=[(0x08064F5A,bytes.fromhex('c96a8847'),0x00,True),
       (0x08064F62,bytes.fromhex('22683146'),0x60,False),
       (0x080651BC,bytes.fromhex('08f05ef9'),0xC8,True)]
HERE=os.path.dirname(os.path.abspath(__file__))
STUB=open(os.path.join(HERE,'stub_v11.bin'),'rb').read()
def o(a):return a-BASE
def enc_bl(pc,t,link=True):
    off=t-(pc+4);S=(off>>24)&1;i1=(off>>23)&1;i2=(off>>22)&1;im10=(off>>12)&0x3FF;im11=(off>>1)&0x7FF
    j1=(~(i1^S))&1;j2=(~(i2^S))&1;h1=0xF000|(S<<10)|im10;h2=(0xD000 if link else 0x9000)|(j1<<13)|(j2<<11)|im11
    return bytes([h1&0xFF,h1>>8,h2&0xFF,h2>>8])
def build(src,out):
    orig=open(src,'rb').read();fw=bytearray(orig)
    assert fw[o(0x080F2BB8)+0x2c:o(0x080F2BB8)+0x30]==bytes.fromhex('c3e40608'),'vtable numerico inesperado'
    assert fw[o(CAVE):o(CAVE)+len(STUB)]==b'\xff'*len(STUB),'cave ocupada'
    fw[o(CAVE):o(CAVE)+len(STUB)]=STUB
    allowed=set(range(o(CAVE),o(CAVE)+len(STUB)))
    for site,old,off,link in SITES:
        assert fw[o(site):o(site)+4]==old,'site %08X = %s'%(site,fw[o(site):o(site)+4].hex())
        fw[o(site):o(site)+4]=enc_bl(site,CAVE+off,link); allowed|=set(range(o(site),o(site)+4))
    for a,b in [(0x00000,0x04000),(0x04000,0x3C000),(0x40000,0xC0000)]:
        c=a+b-2;cr=binascii.crc_hqx(bytes(fw[a:c]),0xFFFF);fw[c]=(cr>>8)&0xFF;fw[c+1]=cr&0xFF;allowed|={c,c+1}
    diffs=[i for i in range(len(orig)) if orig[i]!=fw[i]];extra=[i for i in diffs if i not in allowed]
    assert not extra,'fora: %s'%[hex(BASE+x) for x in extra]
    open(out,'wb').write(fw)
    print('  diff vs v8: %d | fora: 0 | sha1 %s -> %s  %s'%(len(diffs),hashlib.sha1(orig).hexdigest()[:8],hashlib.sha1(bytes(fw)).hexdigest()[:8],os.path.basename(out)))
NOVOS=r'C:\Users\USER\Projetos\S10-401-iVAPS\Fase1\Finais\Novos'
V8={'ASV':'MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v8_Altura2_Agrupado.bin',
    'ForHer':'MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v8_Altura2_Agrupado.bin'}
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'test'
    if mode=='test':
        build(os.path.join(NOVOS,V8['ASV']),os.path.join(HERE,'ASV_v11.bin'))
        build(os.path.join(NOVOS,V8['ForHer']),os.path.join(HERE,'FH_v11.bin'))
    elif mode=='final':
        for name,fn in V8.items():
            build(os.path.join(NOVOS,fn),os.path.join(NOVOS,fn.replace('v8_Altura2_Agrupado','v11_Altura2_Agrupado_BlocoSel')))
