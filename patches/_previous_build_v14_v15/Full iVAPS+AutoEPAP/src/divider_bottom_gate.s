    .syntax unified
    .cpu cortex-m4
    .thumb
    .text
@ Gate for the BOTTOM border line of a menu row.  Link address: 0x080FF6A0.
@
@ Entered by "bl" from 0x0806D5A8 inside the row-frame routine 0x0806D55E.  The four bytes
@ replaced there were "subs r2, r5, #1" and the first half of "pop.w {r3, r4, r5, lr}"; the stock
@ code after them ("mov r1, r0 ; movs r0, #0 ; b.w 0x0806A2BC") is never reached again, because
@ this stub restores lr from the stack and does not return to its caller.
@
@ At entry r0 = y coordinate, r5 = row height, r4 = the list item being drawn, and the stack
@ holds {r3, r4, r5, lr} pushed by 0x0806D55E.
@
@ The bottom border is skipped for Target Va (variable id 0x1ED), MV (0x14C) and Vt (0x14D), so
@ the block Target Va / MV / Vt / Vt/kg has no line inside it.  Vt/kg (0x14E) keeps its bottom
@ line: that is the lower edge of the block.
    .equ DRAW_LINE, 0x0806A2BC       @ stock line primitive

    .global divider_bottom_gate
    .thumb_func
divider_bottom_gate:
    subs r2, r5, #1                  @ displaced instruction
    ldrh r3, [r4, #0xa]              @ variable id of the item
    subw r3, r3, #0x14C
    cmp  r3, #1
    bls  1f                          @ MV or Vt: no bottom line
    ldrh r3, [r4, #0xa]
    movw ip, #0x1ED
    cmp  r3, ip
    beq  1f                          @ Target Va: no bottom line
    pop.w {r3, r4, r5, lr}           @ displaced epilogue of 0x0806D55E
    mov  r1, r0
    mov.w r0, #0
    b.w  DRAW_LINE                   @ stock tail call
1:  pop.w {r3, r4, r5, lr}
    bx   lr
