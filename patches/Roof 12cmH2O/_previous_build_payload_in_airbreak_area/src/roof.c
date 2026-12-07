/* "Roof 12cmH2O" for the AirCurve 10 / AirSense 10 SX567-0401 images built with airbreak-plus.
 * Source of the injected payload at 0x080FDB80. Build: build_roof.py (arm-none-eabi-gcc 12.2, -Os).
 *
 * Entry points (each one replaces a single 4-byte instruction of the image):
 *   roof_menu_hook     0x08062414  was  bl <append of the Mask item>   (Settings list builder)
 *   roof_ceiling_hook  0x080B9A1A  was  ldr r0,[sp,#0xc] ; ldr r0,[r0] (apnea pressure response, 0x080B98D4)
 * Data referenced from the image:
 *   roof_sub2_node     linked from 0x08060D2C (next pointer of the last range of the menu font)
 *
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and from this project's own decode.
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

extern void fw_add_item(void *list, void *item);          /* 0x08064E8C scrollbar_add_item */
extern void *fw_text_or_float(int var_id, int arg);       /* 0x08065D54 item bound to a g[8] option variable */
extern int fw_variable_get(int var_id);                   /* 0x08066FC6 variable_get_by_id */
extern void roof_chain(void *list, void *item);           /* previous target of the bl at 0x08062414 */

#define ROOF_VAR 0x0238    /* reclaimed reminder variable RPF: 0 = Off, 1 = On (default) */

/* Settings list builder, at the call that appends the Mask item (r0 = list, r1 = Mask item).
 * Appends the Roof item first, then lets the previous target append Mask and whatever followed it.
 * The item is shown only in AutoSet For Her: the custom-menu registry record of ROOF_VAR carries mode bit 11. */
void roof_menu_hook(void *list, void *mask_item)
{
	void *item = fw_text_or_float(ROOF_VAR, 0);

	if (item)
		fw_add_item(list, item);
	roof_chain(list, mask_item);
}

/* Apnea pressure response (0x080B98D4), at the load of therapy integer variable 0x0C (the For Her flag) that
 * selects the response ceiling: flag == 1 -> 12.0 cmH2O, otherwise 20.0. Returns the flag in r0, as the replaced
 * instructions did, except that with the flag set and ROOF_VAR == Off it returns 0, so the caller takes 20.0.
 * Called with bl: lr of the caller is dead at this point (saved on entry, calls before and after).
 * s0 holds a live operand of the caller, so d0 is preserved around the firmware call. */
__attribute__((naked)) void roof_ceiling_hook(void)
{
	__asm__(
		".fpu fpv4-sp-d16\n"
		"	ldr	r0, [sp, #0xc]\n"
		"	ldr	r0, [r0]\n"
		"	cmp	r0, #1\n"
		"	bne	1f\n"
		"	push	{r4, lr}\n"
		"	vpush	{d0}\n"
		"	movw	r0, #0x238\n"
		"	bl	fw_variable_get\n"
		"	vpop	{d0}\n"
		"	cmp	r0, #0\n"
		"	it	ne\n"
		"	movne	r0, #1\n"
		"	pop	{r4, pc}\n"
		"1:	bx	lr\n");
}

/* Glyph U+2082 (subscript two) for the 22-line, 1-bit menu font (font structure at 0x08060DB4).
 * The font is a chain of ranges {first, last, character table, next}; each character is
 * {width, advance, bytes per line, 0, bitmap}. Capitals occupy lines 4..17; this glyph occupies lines 13..20. */
struct roof_charinfo {
	u8 xsize, xdist, bytes_per_line, pad;
	const u8 *data;
};
struct roof_fontprop {
	u16 first, last;
	const struct roof_charinfo *chars;
	const struct roof_fontprop *next;
};

static const u8 roof_sub2_bits[22] = {
	0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
	0x3C,	/* ..####.. */
	0x66,	/* .##..##. */
	0x06,	/* .....##. */
	0x0C,	/* ....##.. */
	0x18,	/* ...##... */
	0x30,	/* ..##.... */
	0x7E,	/* .######. */
	0x7E,	/* .######. */
	0x00,
};
static const struct roof_charinfo roof_sub2_char = { 8, 8, 1, 0, roof_sub2_bits };
const struct roof_fontprop roof_sub2_node = { 0x2082, 0x2082, &roof_sub2_char, 0 };
