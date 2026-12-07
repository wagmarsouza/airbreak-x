    .syntax unified
    .cpu cortex-m4
    .thumb
    .text
@ v14 - previa AO VIVO das sub-linhas MV/Vt/Vt-kg durante a edicao do Target Va (como no 0202/0204).
@ Nao escreve em nenhuma variavel: so muda o valor CACHEADO de exibicao (item[+0x18]) das 3 linhas.
@ COPY_MV / COPY_VT / COPY_VK = copias realocadas das contas nativas do 0401 (fns 770B4 / 771FA / 774A4)
@ em que a leitura do valor do Target Va (acessor idx 0x1CF) foi trocada por "mov r0, r11".
    .ifndef DBG
    .equ DBG, 0
    .endif
    .equ VT_NUMERIC, 0x080F2BB8      @ vtable do item numerico
    .equ VT_LIST,    0x080F5940      @ vtable da lista rolavel
    .equ FN_PARENT,  0x0806D371      @ item -> objeto pai (lista)
    .equ FN_VARGET,  0x08066FC7      @ variable_get por var_id
    .equ FN_RELEASE, 0x08066AD1      @ release do acessor (chamada original do passo de edicao)

@ ---------------------------------------------------------------- STUB_GET (+0x00)
@ bl de 0x08066490 (item numerico vtable[+0x70] = recarrega o valor cacheado): r0=var_id, r4=item
@ Se o item e uma das 3 sub-linhas E o item selecionado da lista e o Target Va em edicao (estado 2),
@ devolve a conta com o valor pendente; senao le a variavel como o original.
    .global stub_get
    .thumb_func
stub_get:
    push {r3, r4, r5, r6, r7, lr}
    mov  r5, r0                  @ var_id
    mov  r0, r4
    bl   ro_kind                 @ 0 = nao e sub-linha; 1 MV, 2 Vt, 3 Vt/kg
    movs r6, r0
    beq  9f
    .if DBG == 1
    movs r0, #123
    pop  {r3, r4, r5, r6, r7, pc}
    .endif
    mov  r0, r4
    bl   get_list
    cbz  r0, 9f
    .if DBG == 2
    movs r0, #123
    pop  {r3, r4, r5, r6, r7, pc}
    .endif
    ldr  r1, [r0, #0x14]         @ indice selecionado
    ldr  r2, [r0, #0xc]          @ contagem
    cmp  r1, r2
    bhs  9f
    ldr  r2, [r0, #8]
    ldr.w r7, [r2, r1, lsl #2]   @ item selecionado
    cbz  r7, 9f
    mov  r0, r7
    bl   is_tva
    cbz  r0, 9f
    ldrb r0, [r7, #8]
    cmp  r0, #2                  @ em edicao?
    bne  9f
    .if DBG == 3
    movs r0, #123
    pop  {r3, r4, r5, r6, r7, pc}
    .endif
    mov  r5, r11                 @ salva r11
    ldr.w r11, [r7, #0x18]       @ valor pendente do Target Va
    cmp  r6, #2
    beq  2f
    bhi  3f
    ldr  r3, =COPY_MV
    b    4f
2:  ldr  r3, =COPY_VT
    b    4f
3:  ldr  r3, =COPY_VK
4:  blx  r3
    mov  r11, r5
    pop  {r3, r4, r5, r6, r7, pc}
9:  mov  r0, r5
    ldr  r3, =FN_VARGET
    blx  r3
    pop  {r3, r4, r5, r6, r7, pc}

@ ---------------------------------------------------------------- STUB_STEP
@ bl de 0x080664F8 (fim do passo de edicao 0x080664B6): r0 = acessor local, r4 = item em edicao
    .global stub_step
    .thumb_func
stub_step:
    push {r3, lr}
    ldr  r3, =FN_RELEASE
    blx  r3                      @ chamada original
    mov  r0, r4
    bl   is_tva
    cbz  r0, 1f
    mov  r0, r4
    bl   refresh_ro
1:  pop  {r3, pc}

@ ---------------------------------------------------------------- STUB_STATE
@ b.w de 0x0806D524 (fim do setter de estado 0x0806D512: strb r5,[r4,#8]; pop {r0,r4,r5,pc})
@ Quando o Target Va SAI da edicao (2 -> outro), as 3 sub-linhas recarregam (voltam a ler a variavel).
    .global stub_state
    .thumb_func
stub_state:
    ldrb r0, [r4, #8]            @ estado antigo
    strb r5, [r4, #8]            @ instrucao original
    cmp  r0, #2
    bne  1f
    cmp  r5, #2
    beq  1f
    mov  r0, r4
    bl   is_tva
    cbz  r0, 1f
    mov  r0, r4
    bl   refresh_ro
1:  pop  {r0, r4, r5, pc}        @ epilogo original

@ ---------------------------------------------------------------- helpers
    .thumb_func
is_tva:                          @ r0=item -> 1 se item numerico do Target Va (var 0x1ED)
    ldr  r1, [r0]
    ldr  r2, =VT_NUMERIC
    cmp  r1, r2
    bne  1f
    ldrh r1, [r0, #0xa]
    movw r2, #0x1ED
    cmp  r1, r2
    bne  1f
    movs r0, #1
    bx   lr
1:  movs r0, #0
    bx   lr

    .thumb_func
ro_kind:                         @ r0=item -> 0, ou 1/2/3 para var 0x14C/0x14D/0x14E (item numerico)
    ldr  r1, [r0]
    ldr  r2, =VT_NUMERIC
    cmp  r1, r2
    bne  1f
    ldrh r1, [r0, #0xa]
    subw r1, r1, #0x14C
    cmp  r1, #2
    bhi  1f
    adds r0, r1, #1
    bx   lr
1:  movs r0, #0
    bx   lr

    .thumb_func
get_list:                        @ r0=item -> lista pai (so se o pai tem a vtable da lista rolavel), senao 0
    push {r3, lr}
    ldr  r3, =FN_PARENT
    blx  r3
    cbz  r0, 1f
    ldr  r1, [r0]
    ldr  r2, =VT_LIST
    cmp  r1, r2
    beq  1f
    movs r0, #0
1:  pop  {r3, pc}

    .thumb_func
refresh_ro:                      @ r0 = item do Target Va: manda as sub-linhas seguintes recarregarem (vtable[+0x40])
    push {r4, r5, r6, r7, lr}
    sub  sp, #4
    mov  r7, r0
    bl   get_list
    cbz  r0, 9f
    mov  r5, r0
    movs r6, #0                  @ acha o indice do item na lista
1:  ldr  r1, [r5, #0xc]
    cmp  r6, r1
    bge  9f
    ldr  r1, [r5, #8]
    ldr.w r0, [r1, r6, lsl #2]
    cmp  r0, r7
    beq  2f
    adds r6, r6, #1
    b    1b
2:  adds r6, r6, #1
    ldr  r1, [r5, #0xc]
    cmp  r6, r1
    bge  9f
    ldr  r1, [r5, #8]
    ldr.w r4, [r1, r6, lsl #2]
    cbz  r4, 9f
    mov  r0, r4
    bl   ro_kind
    cbz  r0, 9f
    ldr  r1, [r4]
    ldr  r1, [r1, #0x40]
    mov  r0, r4
    blx  r1                      @ recarrega o cache (passa por STUB_GET) e invalida se mudou
    b    2b
9:  add  sp, #4
    pop  {r4, r5, r6, r7, pc}
    .ltorg
