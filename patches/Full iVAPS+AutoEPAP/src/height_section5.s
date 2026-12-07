    .syntax unified
    .cpu cortex-m4
    .thumb
    .text
@ Section stub number 5 for the custom-menu hook that is already in the base image.
@ Link address: 0x080998CC (font storage left erased by the base's font repack; the branch to the
@ hook is therefore the long form, b.w).
@
@ The base image has five section stubs at 0x080FF228..0x080FF23B, one per clinical menu section
@ (0 therapy, 1 comfort, 2 accessories, 3 options, 4 configuration).  Each one is
@ "movs r2, #section ; b custom_menu_hook_common".  This sixth stub adds a private section 5 that
@ holds exactly one registry entry, the Height item, so that Height can be appended at its own
@ place in the therapy list instead of travelling with the rest of the therapy block.
@
@ In:  r0 = list, r1 = item being appended by the stock code (the call this stub replaces).
@ Out: tail-calls custom_menu_hook_common(list, item, 5).
    .equ HOOK_COMMON, 0x080FF33C     @ custom_menu_hook_common (already in the base image)

    .global height_section5_stub
    .thumb_func
height_section5_stub:
    movs r2, #5
    b.w  HOOK_COMMON
