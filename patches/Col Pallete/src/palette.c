/* "Col. Palette" for the AirCurve 10 / AirSense 10 SX567-0401 images built with airbreak-plus.
 * Source of the injected payload at 0x080FCD18 (factory-erased flash below the airbreak-plus payload area).
 * Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os).
 *
 * Entry point (replaces a 4-byte instruction at two places of the image):
 *   pal_menu_hook   0x08061708 and 0x08061914  was  bl scrollbar_add_item   (append of the Airplane Mode item
 *                                                                            in the two My Options lists)
 *
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and from this project's own decode.
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

extern void *fw_malloc(unsigned size);                          /* 0x08063D5C */
extern void *fw_memcpy(void *dst, const void *src, unsigned n); /* 0x0806852C */
extern void fw_add_item(void *list, void *item);                /* 0x08064E8C scrollbar_add_item */
extern void *fw_text_or_float(int var_id, int arg);             /* 0x08065D54 item bound to a g[8] option variable */
extern int fw_variable_get(int var_id);                         /* 0x08066FC6 variable_get_by_id */
extern void fw_set_palette(int index);                          /* 0x0806B29E stores the colour-palette index */
extern void fw_option_leave_edit(void *item);                   /* 0x08065BF0 option item, method 19: leave editing */
extern void pal_chain(void *list, void *item);                  /* previous target of the hooked calls */

#define PAL_VAR 0x023C    /* reclaimed reminder variable RXF: 0 = Blue (standard palette), 1 = Pink (For Her palette) */

/* Method table of the factory option item (constructor 0x08065C0E): 31 entries at 0x080F3714.
 * Entry 19 (offset 0x4C) is called when the option page closes, after the choice was stored or cancelled;
 * it tells the parent list to take the screen back, and the list is then redrawn. */
#define OPTION_VTABLE      ((void *const *)0x080F3714)
#define OPTION_VTABLE_LEN  31
#define SLOT_LEAVE_EDIT    19

/* Replacement of method 19 for the Col. Palette item only: make the stored choice the active palette, then do
 * what the factory method does. The colour lookups read the palette index on every call, so everything drawn
 * from here on uses the chosen palette. */
static void pal_leave_edit(void *item)
{
	fw_set_palette(fw_variable_get(PAL_VAR));
	fw_option_leave_edit(item);
}

/* My Options list builder, at the call that appends the Airplane Mode item (r0 = list, r1 = that item).
 * Creates the Col. Palette item, gives it a private copy of the method table with entry 19 replaced, appends it,
 * then lets the previous target append Airplane Mode. */
void pal_menu_hook(void *list, void *next_item)
{
	void **item = (void **)fw_text_or_float(PAL_VAR, 0);

	if (item) {
		if (item[0] == (void *)OPTION_VTABLE) {
			void **vt = (void **)fw_malloc(OPTION_VTABLE_LEN * sizeof(void *));

			if (vt) {
				fw_memcpy(vt, OPTION_VTABLE, OPTION_VTABLE_LEN * sizeof(void *));
				vt[SLOT_LEAVE_EDIT] = (void *)pal_leave_edit;
				item[0] = vt;
			}
		}
		fw_add_item(list, item);
	}
	pal_chain(list, next_item);
}
