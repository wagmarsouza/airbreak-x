    .syntax unified
    .cpu cortex-m4
    .thumb
    .text
@ Live preview of MV / Vt / Vt/kg while Target Va is being edited.
@ Load address: 0x080FF7D4 (316 bytes).  Position independent (firmware routines are reached
@ through literals).  COPY_MV, COPY_VT and COPY_VK are supplied by the build script with
@ --defsym: they are the addresses (thumb bit set) of three relocated copies of the firmware's own
@ calculation routines (0x080770B4, 0x080771FA, 0x080774A4) in which the read of the Target Va
@ value was replaced by "mov r0, r11".
@
@ Nothing here writes a variable.  A numeric list item keeps, at item+0x18, the CACHED value that
@ its row draws; only that cache is changed for the three derived rows.
@
@ Item fields used: +0x00 vtable, +0x08 state (0 normal, 1 focused, 2 being edited),
@ +0x0A variable id, +0x18 cached / pending value.
@ List fields used: +0x08 item pointer array, +0x0C item count, +0x14 selected index.
    .ifndef DBG
    .equ DBG, 0                      @ debug builds only; the released payload uses DBG = 0
    .endif
    .equ VT_NUMERIC, 0x080F2BB8      @ vtable of the numeric list item
    .equ VT_LIST,    0x080F5940      @ vtable of the scrollable list
    .equ FN_PARENT,  0x0806D371      @ item -> parent object (the list)        (thumb bit set)
    .equ FN_VARGET,  0x08066FC7      @ variable_get_by_id(var_id)
    .equ FN_RELEASE, 0x08066AD1      @ accessor release (the call displaced at 0x080664F8)

@ ---------------------------------------------------------------- stub_get (+0x00)
@ bl from 0x08066490, inside the numeric item's "reload cached value" method 0x08066488
@ (vtable slot +0x70), in place of "bl variable_get_by_id".  In: r0 = var_id, r4 = item.
@ Out: r0 = value to cache.
@ If the item is one of the three derived rows AND the selected item of its list is Target Va in
@ the editing state, return the calculation done with the pending Target Va value; otherwise read
@ the variable exactly as the stock code does.
    .global stub_get
    .thumb_func
stub_get:
    push {r3, r4, r5, r6, r7, lr}
    mov  r5, r0                  @ var_id
    mov  r0, r4
    bl   ro_kind                 @ 0 = not a derived row; 1 MV, 2 Vt, 3 Vt/kg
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
    ldr  r1, [r0, #0x14]         @ selected index
    ldr  r2, [r0, #0xc]          @ count
    cmp  r1, r2
    bhs  9f
    ldr  r2, [r0, #8]
    ldr.w r7, [r2, r1, lsl #2]   @ selected item
    cbz  r7, 9f
    mov  r0, r7
    bl   is_tva
    cbz  r0, 9f
    ldrb r0, [r7, #8]
    cmp  r0, #2                  @ being edited?
    bne  9f
    .if DBG == 3
    movs r0, #123
    pop  {r3, r4, r5, r6, r7, pc}
    .endif
    mov  r5, r11                 @ save r11
    ldr.w r11, [r7, #0x18]       @ pending Target Va value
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

@ ---------------------------------------------------------------- stub_step
@ bl from 0x080664F8, at the end of the numeric item's "edit step" method 0x080664B6
@ (vtable slot +0x78), in place of "bl 0x08066AD0".  In: r0 = local accessor, r4 = item edited.
@ After every dial step on Target Va, ask the derived rows to reload.
    .global stub_step
    .thumb_func
stub_step:
    push {r3, lr}
    ldr  r3, =FN_RELEASE
    blx  r3                      @ displaced call
    mov  r0, r4
    bl   is_tva
    cbz  r0, 1f
    mov  r0, r4
    bl   refresh_ro
1:  pop  {r3, pc}

@ ---------------------------------------------------------------- stub_state
@ b.w from 0x0806D524, the last two instructions of the item state setter 0x0806D512
@ ("strb r5, [r4, #8] ; pop {r0, r4, r5, pc}").  In: r4 = item, r5 = new state.
@ When Target Va LEAVES the editing state (2 -> anything else), the derived rows reload, which
@ makes them read the variables again (confirmed value, or the old value after a cancel).
    .global stub_state
    .thumb_func
stub_state:
    ldrb r0, [r4, #8]            @ old state
    strb r5, [r4, #8]            @ displaced instruction
    cmp  r0, #2
    bne  1f
    cmp  r5, #2
    beq  1f
    mov  r0, r4
    bl   is_tva
    cbz  r0, 1f
    mov  r0, r4
    bl   refresh_ro
1:  pop  {r0, r4, r5, pc}        @ displaced epilogue

@ ---------------------------------------------------------------- helpers
    .thumb_func
is_tva:                          @ r0 = item -> 1 if it is the numeric item of Target Va (var 0x1ED)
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
ro_kind:                         @ r0 = item -> 0, or 1 / 2 / 3 for var 0x14C / 0x14D / 0x14E (numeric item)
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
get_list:                        @ r0 = item -> parent list, only if the parent has the scrollable-list vtable; else 0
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
refresh_ro:                      @ r0 = Target Va item: make the derived rows that follow it reload (vtable slot +0x40)
    push {r4, r5, r6, r7, lr}
    sub  sp, #4
    mov  r7, r0
    bl   get_list
    cbz  r0, 9f
    mov  r5, r0
    movs r6, #0                  @ find the index of the item in the list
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
    blx  r1                      @ reload the cache (goes through stub_get) and redraw if it changed
    b    2b
9:  add  sp, #4
    pop  {r4, r5, r6, r7, pc}
    .ltorg
