    .syntax unified
    .cpu cortex-m4
    .thumb
    .text
    .equ VT_NUMERIC, 0x080F2BB8      @ vtable do item numerico (readouts)
    .equ FN_Y,       0x0806D483      @ y do widget do item   (thumb)
    .equ FN_H,       0x0806D47D      @ altura do widget do item
    .equ FN_SCROLL,  0x0806537B      @ scroll-by(lista, delta)

@ ---------------------------------------------------------------- STUB1
@ bl de 0x08064F5A (scan do cursor-move): r0=item r1=vtable -> r0 = selecionavel?
    .global stub1
    .thumb_func
stub1:
    push {r4, lr}
    mov  r4, r0
    ldr  r1, [r1, #0x2c]
    blx  r1                      @ visibilidade original
    cbz  r0, 1f
    mov  r0, r4
    bl   is_ro
    eor  r0, r0, #1              @ readout => 0 (dial pula)
1:  pop  {r4, pc}

@ ---------------------------------------------------------------- is_ro
@ r0=item -> r0=1 se readout (vtable numerico E var-id 0x14C..0x14E); preserva r4-r7
    .thumb_func
is_ro:
    ldr  r1, [r0]
    ldr  r2, =VT_NUMERIC
    cmp  r1, r2
    bne  2f
    ldrh r1, [r0, #0xa]
    subw r1, r1, #0x14C
    cmp  r1, #2
    bhi  2f
    movs r0, #1
    bx   lr
2:  movs r0, #0
    bx   lr

@ ---------------------------------------------------------------- last_ro
@ r4=lista -> r0 = ultimo readout VISIVEL consecutivo apos o selecionado (0 se nenhum)
    .thumb_func
last_ro:
    push {r5, r6, r7, lr}
    ldr  r5, [r4, #0x14]
    movs r6, #0
3:  adds r5, r5, #1
    ldr  r0, [r4, #0xc]
    cmp  r5, r0
    bge  4f
    ldr  r0, [r4, #8]
    ldr.w r7, [r0, r5, lsl #2]
    mov  r0, r7
    bl   is_ro
    cbz  r0, 4f
    ldr  r1, [r7]
    ldr  r1, [r1, #0x2c]
    mov  r0, r7
    blx  r1
    cmp  r0, #0
    beq  3b
    mov  r6, r7
    b    3b
4:  mov  r0, r6
    pop  {r5, r6, r7, pc}

@ ---------------------------------------------------------------- STUB2
@ b.w de 0x08064F62: r4=lista r5=delta r6=alvo ; pilha={r4,r5,r6,lr} do cursor-move
    .global stub2
    .thumb_func
stub2:
    push {r3, r7}
    ldr  r7, [r4, #0x14]
5:  adds r7, r7, r5
    cmp  r7, r6
    beq  6f
    ldr  r0, [r4, #8]
    ldr.w r0, [r0, r7, lsl #2]
    ldr  r1, [r0]
    ldr  r1, [r1, #0x2c]
    blx  r1
    cmp  r0, #0
    beq  5b
    bl   sel_r7
    b    5b
6:  bl   sel_r7                  @ seleciona o alvo (r7 == r6)
    @ bloco inteiro na tela: se ha readouts presos ao alvo e o ultimo esta abaixo da janela, rola
    bl   last_ro
    cbz  r0, 7f
    mov  r7, r0                  @ last
    ldr  r3, =FN_Y
    blx  r3                      @ y(last)
    mov  r5, r0
    mov  r0, r4
    ldr  r3, =FN_Y
    blx  r3                      @ y(lista)
    subs r5, r5, r0              @ rel = y(last)-y(lista)
    mov  r0, r4
    ldr  r3, =FN_H
    blx  r3                      @ h(lista)
    mov  r6, r0
    mov  r0, r7
    ldr  r3, =FN_H
    blx  r3                      @ h(last)
    subs r6, r6, r0              @ lim = h(lista)-h(last)
    cmp  r6, r5
    bge  7f
    subs r1, r6, r5              @ delta = lim - rel (<0)
    mov  r0, r4
    ldr  r3, =FN_SCROLL
    blx  r3
7:  pop  {r3, r7}
    pop  {r4, r5, r6, pc}

    .thumb_func
sel_r7:                          @ lista->vtable[+0x30](lista, r7)
    push {r3, lr}
    ldr  r2, [r4]
    mov  r1, r7
    mov  r0, r4
    ldr  r2, [r2, #0x30]
    blx  r2
    pop  {r3, pc}

@ ---------------------------------------------------------------- STUB3
@ bl de 0x080651BC (fundo da lista, barra de selecao): r0=item selecionado r4=lista
@ devolve a ALTURA da barra: item + readouts presos a ele
    .global stub3
    .thumb_func
stub3:
    push {r5, r6, r7, lr}
    mov  r5, r0
    bl   last_ro
    cbz  r0, 8f
    mov  r6, r0
    ldr  r3, =FN_Y
    blx  r3                      @ y(last)
    mov  r7, r0
    mov  r0, r6
    ldr  r3, =FN_H
    blx  r3                      @ h(last)
    adds r7, r7, r0
    mov  r0, r5
    ldr  r3, =FN_Y
    blx  r3                      @ y(sel)
    subs r0, r7, r0
    pop  {r5, r6, r7, pc}
8:  mov  r0, r5
    ldr  r3, =FN_H
    blx  r3
    pop  {r5, r6, r7, pc}
    .ltorg
