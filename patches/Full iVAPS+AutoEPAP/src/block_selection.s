    .syntax unified
    .cpu cortex-m4
    .thumb
    .text
@ Block selection: Target Va + MV + Vt + Vt/kg behave as ONE unit under the dial.
@ Load address: 0x0805F770 (260 bytes).  Position independent: every firmware routine is reached
@ through a literal ("ldr r3, =FN ; blx r3"), so the object needs no link step.
@
@ Three entry points, each reached from one patched instruction in the stock list code:
@   stub1  +0x00  <- bl  from 0x08064F5A  (dial scan in the cursor-move routine 0x08064F36)
@   stub2  +0x60  <- b.w from 0x08064F62  (selection of the scan result, same routine)
@   stub3  +0xC8  <- bl  from 0x080651BC  (height of the selection bar, list background 0x0806518C)
@
@ "Derived row" below means a numeric list item (vtable 0x080F2BB8) whose variable id, stored at
@ item+0x0A, is 0x14C (MV), 0x14D (Vt) or 0x14E (Vt/kg).
@
@ List object fields used: +0x08 item pointer array, +0x0C item count, +0x14 selected index.
@ Item vtable slot +0x2C = "is this item visible/selectable" (stock predicate, not modified).
@ List vtable slot +0x30 = "select item number r1" (stock, not modified).
    .equ VT_NUMERIC, 0x080F2BB8      @ vtable of the numeric list item
    .equ FN_Y,       0x0806D483      @ y position of an item's widget   (thumb bit set)
    .equ FN_H,       0x0806D47D      @ height of an item's widget
    .equ FN_SCROLL,  0x0806537B      @ scroll_by(list, delta)

@ ---------------------------------------------------------------- stub1
@ In:  r0 = item, r1 = item vtable (as returned by 0x080650DC just before the patched site).
@ Out: r0 = 1 if the dial may stop on this item, 0 if the scan must skip it.
@ Runs the stock predicate first; a visible derived row is then reported as "skip".
    .global stub1
    .thumb_func
stub1:
    push {r4, lr}
    mov  r4, r0
    ldr  r1, [r1, #0x2c]
    blx  r1                      @ stock visibility predicate (the two displaced instructions)
    cbz  r0, 1f
    mov  r0, r4
    bl   is_ro
    eor  r0, r0, #1              @ derived row => 0 (the dial skips it)
1:  pop  {r4, pc}

@ ---------------------------------------------------------------- is_ro
@ In:  r0 = item.  Out: r0 = 1 if it is a derived row, else 0.  Preserves r4-r7.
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
@ In:  r4 = list.
@ Out: r0 = last VISIBLE derived row in the run of derived rows that directly follows the
@      selected item, or 0 if the selected item is not followed by one.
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

@ ---------------------------------------------------------------- stub2
@ Entered by b.w from 0x08064F62, i.e. inside the cursor-move routine after the scan found its
@ target.  In: r4 = list, r5 = step (+1 or -1), r6 = target index; the stack still holds the
@ {r4, r5, r6, lr} pushed by the cursor-move routine, and this stub returns to ITS caller.
@
@ The stock code selects the target in one call, and the stock "select" routine scrolls on the
@ assumption that the new item is adjacent to the old one.  Because the scan may now jump over
@ three rows, the stub walks to the target one visible item at a time, calling the stock select
@ routine at each step, so the stock scrolling stays correct.  It then makes sure the whole block
@ is on screen when the new selection has derived rows attached to it.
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
6:  bl   sel_r7                  @ select the target (r7 == r6)
    @ whole block on screen: if derived rows hang below the target and the last one is below
    @ the window, scroll by the difference
    bl   last_ro
    cbz  r0, 7f
    mov  r7, r0                  @ last
    ldr  r3, =FN_Y
    blx  r3                      @ y(last)
    mov  r5, r0
    mov  r0, r4
    ldr  r3, =FN_Y
    blx  r3                      @ y(list)
    subs r5, r5, r0              @ rel = y(last) - y(list)
    mov  r0, r4
    ldr  r3, =FN_H
    blx  r3                      @ h(list)
    mov  r6, r0
    mov  r0, r7
    ldr  r3, =FN_H
    blx  r3                      @ h(last)
    subs r6, r6, r0              @ lim = h(list) - h(last)
    cmp  r6, r5
    bge  7f
    subs r1, r6, r5              @ delta = lim - rel (< 0)
    mov  r0, r4
    ldr  r3, =FN_SCROLL
    blx  r3
7:  pop  {r3, r7}
    pop  {r4, r5, r6, pc}

    .thumb_func
sel_r7:                          @ list->vtable[+0x30](list, r7)
    push {r3, lr}
    ldr  r2, [r4]
    mov  r1, r7
    mov  r0, r4
    ldr  r2, [r2, #0x30]
    blx  r2
    pop  {r3, pc}

@ ---------------------------------------------------------------- stub3
@ In:  r0 = selected item, r4 = list (bl from 0x080651BC, in place of "bl 0x0806D47C" = height).
@ Out: r0 = HEIGHT of the selection bar: the selected item plus the derived rows attached to it.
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
    blx  r3                      @ y(selected)
    subs r0, r7, r0
    pop  {r5, r6, r7, pc}
8:  mov  r0, r5
    ldr  r3, =FN_H
    blx  r3
    pop  {r5, r6, r7, pc}
    .ltorg
