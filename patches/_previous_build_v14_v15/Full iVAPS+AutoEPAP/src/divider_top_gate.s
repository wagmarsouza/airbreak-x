    .syntax unified
    .cpu cortex-m4
    .thumb
    .text
@ Gate for the TOP border line of a menu row.  Link address: 0x080FF664.
@
@ Called by "bl" from 0x0806D58A inside the row-frame routine 0x0806D55E, in place of the stock
@ "bl 0x0806A2BC" (draw line).  At that point r0, r1, r2 already hold the arguments of the line
@ primitive and r4 = the list item being drawn.
@
@ The top border is skipped for the three derived rows (variable ids 0x14C MV, 0x14D Vt,
@ 0x14E Vt/kg); every other row keeps its line.
    .equ DRAW_LINE, 0x0806A2BC       @ stock line primitive

    .global divider_top_gate
    .thumb_func
divider_top_gate:
    ldrh r3, [r4, #0xa]              @ variable id of the item
    subw r3, r3, #0x14C
    cmp  r3, #2
    bls  1f                          @ 0x14C..0x14E: no top line
    b.w  DRAW_LINE                   @ anything else: draw it (tail call, returns to 0x0806D58E)
1:  bx   lr
