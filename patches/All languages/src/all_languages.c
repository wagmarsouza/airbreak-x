/* All languages for the AirCurve 10 SX567-0401, ASV line.
 * Source of the injected code. Build: build_al.py (arm-none-eabi-gcc 12.2, -Os).
 *
 * The image carries the complete text tables of seven languages (numbers 0 English, 1 Francais, 2 Deutsch,
 * 3 Italiano, 5 Espanol, 7 Portugues, 8 Nederlands), but the Language page of the Settings list offers only the
 * ones the configuration of the machine allows: word variable 7, a mask with one bit for each language number.
 * The factory code reads that mask in two places, and this package takes both:
 *
 *   al_lang_allowed   0x0806A8C4  in the routine that tells whether an option may be offered (0x0806A894):
 *                                 movs r0, #7 ; bl 0x08066F9E  ->  bl al_lang_allowed
 *   al_lang_mask      0x080765F2  in the routine that checks the language in use and, when the mask does not
 *                                 allow it, puts the setting on the first language the mask allows (0x080765B2):
 *                                 ldr r1, [r1, #0x40] ; blx r1 (the read method of the accessor of word
 *                                 variable 7)  ->  bl al_lang_mask
 *
 * Both return the mask the factory code would have got, changed in the same way:
 *
 *     mask = (mask & ~LANG_CLEAR) | LANG_SET
 *
 * LANG_SET and LANG_CLEAR come from the build, one pair for each variant of the package:
 *   - base image:  LANG_SET = every language the image has texts for, LANG_CLEAR = 0   (all seven are offered)
 *   - v29a -> v29:  LANG_SET = the same, LANG_CLEAR = 0, and the Language row is created "in place" (below)
 *   - v29a -> v29i: LANG_SET = Italiano, LANG_CLEAR = Francais                        (Italiano takes the place
 *                  of Francais: the Language page keeps its four lines, because that image has no room in the
 *                  pool of menu windows for a longer page)
 * A language without texts in the image is never set. Nothing is stored: the configuration of the machine is not
 * changed, and the language chosen is stored by the factory code as before.
 */
typedef unsigned int u32;

extern u32 al_chain_lang(int index);                               /* what the first call held: 0x08066F9E */

static u32 al_change(u32 mask)
{
	return (mask & ~(u32)LANG_CLEAR) | LANG_SET;
}

u32 al_lang_allowed(int index)
{
	return al_change(al_chain_lang(index));
}

typedef u32 (*al_read_fn)(void *accessor);

/* r0 = the accessor, r1 = its method table: what the two instructions this call replaces had in the registers. */
u32 al_lang_mask(void *accessor, void **method_table)
{
	return al_change(((al_read_fn)method_table[0x40 / 4])(accessor));
}

#if LANG_ROW_IN_PLACE
/* Only in the variant whose build sets LANG_ROW_IN_PLACE (v29a -> v29: all seven languages on the image with every
 * package of this project).
 *
 * The factory builds the whole menu when the machine starts, and the Language page takes one window of the
 * menu-window pool for each language offered. That image has 28 bytes of the pool left and a window takes 52:
 * with one more language the window cannot be created and the factory code stops with fatal error 0x27 (seen in
 * the emulator: the machine stays on the logo). So in that variant the Language row is created in the factory's
 * other style, "in place", like the EPR Level row: one window, no page; pressing the dial on the row starts the
 * edit, turning it goes through the languages offered, pressing again stores the choice.
 *
 * 0x080627B2: the call that creates the Language row of the Settings list (movw r0, #0x212 ; bl 0x08065D54, the
 * factory of option rows). This routine is the "in place" branch of that factory (0x08065D60..0x08065D70),
 * which the factory takes when option variable 0x4D is 1: allocate 0x1C bytes and run constructor 0x0806645C. */
extern void *fw_malloc(u32 size);                                  /* 0x08063D5C */
extern void *fw_inplace_ctor(void *item, int var_id, int flag);    /* 0x0806645C */

void *al_lang_row(int var_id, int flag)
{
	void *item = fw_malloc(0x1C);

	if (!item)
		return 0;
	return fw_inplace_ctor(item, var_id, flag);
}
#endif
