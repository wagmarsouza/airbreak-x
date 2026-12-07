/* "Roof 12cmH2O" for the AirCurve 10 / AirSense 10 SX567-0401 images built with airbreak-plus.
 * Source of the injected payload. Build (src/build_payload.py, arm-none-eabi-gcc 12.2, -Os): three pieces, all
 * outside the airbreak-plus payload area (0x080FCF98-0x080FFFFE):
 *   .text     0x0805FB54  roof_menu_hook, roof_ceiling_hook, roof_title_id_hook
 *   .roof_b   0x0809990E  roof_pick, roof_label_id_hook
 *   .rodata   0x0803FEEC  the U+2082 glyph
 * (The first build loaded everything at 0x080FDB80, inside that area, and had no label hooks.)
 *
 * Entry points (each one replaces a single 4-byte instruction of the image):
 *   roof_menu_hook      0x08062414  was  bl <append of the Mask item>   (Settings list builder)
 *   roof_ceiling_hook   0x080B9A1A  was  ldr r0,[sp,#0xc] ; ldr r0,[r0] (apnea pressure response, 0x080B98D4)
 *   roof_label_id_hook  the eight calls to 0x08066C6E (name string of a variable), see below
 *   roof_title_id_hook  0x0806E8BA  was  ldrsh.w r1,[r4,#8]             (heading draw routine, 0x0806E87A)
 * Data referenced from the image:
 *   roof_sub2_node      linked from 0x08060D2C (next pointer of the last range of the menu font)
 *
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and from this project's own decode.
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

extern void fw_add_item(void *list, void *item);          /* 0x08064E8C scrollbar_add_item */
extern void *fw_text_or_float(int var_id, int arg);       /* 0x08065D54 item bound to a g[8] option variable */
extern int fw_variable_get(int var_id);                   /* 0x08066FC6 variable_get_by_id */
extern int fw_name_string_id(void *handler);              /* 0x08066C6E name string id of the variable of a handler */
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

/* The Roof label by pressure unit. String 184 is "Roof 12cmH2O" (with the subscript), string 185 is "Roof 12hPa".
 *
 * roof_pick (r0 = a string id): returns the id unchanged, unless it is 184 or 185; then it returns 185 while
 * Press. Units (variable 0x028C: 0 = cmH2O, 1 = hPa) is hPa and 184 otherwise. No other id is affected.
 *
 * roof_label_id_hook: at the eight places that call 0x08066C6E to get the name string id of the variable a handler
 * is bound to (r0 = handler). Returns roof_pick of what 0x08066C6E returns. */
__attribute__((naked, section(".roof_b"))) void roof_pick(void)
{
	__asm__(
		"	push	{r4, lr}\n"
		"roof_pick_body:\n"
		"	cmp	r0, #184\n"
		"	beq	1f\n"
		"	cmp	r0, #185\n"
		"	bne	9f\n"
		"1:	movw	r0, #0x28c\n"
		"	bl	fw_variable_get\n"
		"	cmp	r0, #0\n"
		"	ite	ne\n"
		"	movne	r0, #185\n"
		"	moveq	r0, #184\n"
		"9:	pop	{r4, pc}\n"
		"	.global	roof_label_id_hook\n"
		"	.thumb_func\n"
		"roof_label_id_hook:\n"
		"	push	{r4, lr}\n"
		"	bl	fw_name_string_id\n"
		"	b	roof_pick_body\n");
}

/* Title of a page, in the heading draw routine at 0x0806E87A, at the load of the string id the heading keeps
 * at offset 8 (r4 = heading item). The option page of a variable gets its title id once, when the page is built,
 * so the title would not follow a change of Press. Units. Returns roof_pick of that id in r1, as the replaced
 * instruction (ldrsh.w r1, [r4, #8]) did for every other id. r0, r2, r3 and r12 are free at this point. */
__attribute__((naked)) void roof_title_id_hook(void)
{
	__asm__(
		"	push	{r4, lr}\n"
		"	ldrsh.w	r0, [r4, #8]\n"
		"	bl	roof_pick\n"
		"	mov	r1, r0\n"
		"	pop	{r4, pc}\n");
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
