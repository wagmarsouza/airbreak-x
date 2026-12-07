/* "Res Run Hours" (package Res Hour Counter) for the AirCurve 10 SX567-0401 ASV images built with airbreak-plus.
 * Source of the injected payload at 0x0803FB00 (factory-erased flash in the upper part of the configuration block).
 * Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os).
 *
 * Entry point (replaces one 4-byte call instruction of the image):
 *   rh_menu_hook   0x08062858   was  bl scrollbar_add_item   (append of the Restore Defaults button in the clinical
 *                                                             Settings list)
 *
 * The new row is an ordinary option item of a two-option variable (No / Yes). Two of its methods are replaced in a
 * private copy of the method table: the one that draws the value, so that the row shows the ">" of a button instead
 * of "No", and the one called when the option page closes, which zeroes the three run-hour meters when the choice
 * was Yes and then asks the firmware for its own "Complete" window with the text "Run hours reset" and an OK
 * button.
 *
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and from this project's own decode.
 */
extern void *fw_malloc(unsigned size);                          /* 0x08063D5C */
extern void *fw_memcpy(void *dst, const void *src, unsigned n); /* 0x0806852C */
extern void fw_add_item(void *list, void *item);                /* 0x08064E8C scrollbar_add_item */
extern void *fw_text_or_float(int var_id, int arg);             /* 0x08065D54 item bound to a g[8] option variable */
extern int fw_variable_get(int var_id);                         /* 0x08066FC6 variable_get_by_id */
extern void fw_variable_set(int var_id, int value);             /* 0x08066E7E variable_set_by_id */
extern void fw_numeric_set(int index, int value);               /* 0x08066EB2 set a numeric variable by its table index */
extern void fw_option_leave_edit(void *item);                   /* 0x08065BF0 option item, method 19: leave editing */
extern int fw_draw_icon_right(void *item, const void *icon, int x);   /* 0x0806E3E8 draws an icon at the right edge of the row */
extern void *fw_bitvar_open(void *acc, int index, int arg);     /* 0x0806F4A8 accessor of a bit-field variable (table 6) */
extern void fw_bitvar_lock(void *acc);                          /* 0x0806F4EE */
extern void fw_bitvar_set(void *acc, int bit, int arg);         /* 0x0806F59A set one bit */
extern void fw_var_notify(void *acc, int a, int b, int c);      /* 0x0806AE3A */
extern void fw_bitvar_close(void *acc);                         /* 0x0806F4E0 */
extern void rh_chain(void *list, void *item);                   /* previous target of the hooked call */

#define RH_VAR   0x023E   /* reclaimed reminder variable RXH: 0 = No, 1 = Yes (only while its option page is open) */

/* The three run-hour meters, numeric variables counted in seconds. Their values are at RAM
 * 0x20009688 + 8 * index + 4: 0x20009C74, 0x20009C7C and 0x20009C84. */
#define IDX_MHR  0xBD     /* variable 0x00DB, "Run Hrs" (motor hours) */
#define IDX_MHS  0xBE     /* variable 0x00DC, motor hours since service */
#define IDX_MHU  0xBF     /* variable 0x00DD, total hours */

/* The "Complete" window. The firmware keeps a notification window for the factory Reminders, which these images
 * do not use: the bit-field variable 0x0206 (table index 9) has one bit per reminder that is due; a manager object
 * (0x0807226E) shows the notification of the lowest bit that is set by writing its number to variable 0x026E, and
 * the window takes title, text and icon from the record of that number in the table at 0x080D37B0. OK closes the
 * window and makes the manager clear the bit. The patch rewrites record 4 of that table (title "Complete", text
 * "Run hours reset", the tick icon of the factory "Data erased" window) and sets bit 3 here. */
#define DUE_INDEX  9      /* variable 0x0206 - 0x01FD */
#define DUE_BIT    3      /* notification number 4 */

/* Method table of the factory option item (constructor 0x08065C0E): 31 entries at 0x080F3714. */
#define OPTION_VTABLE      ((void *const *)0x080F3714)
#define OPTION_VTABLE_LEN  31
#define SLOT_ENABLED       13   /* returns non-zero when the item is enabled */
#define SLOT_LEAVE_EDIT    19   /* called when the option page closes, after the choice was stored or cancelled */
#define SLOT_SET_COLOUR    20   /* selects the drawing colour for the state of the row */
#define SLOT_DRAW_VALUE    24   /* draws the current option at the right of the row */

/* The two ">" icons the factory button uses (0x0806564E): enabled and disabled. */
#define ICON_ENABLED   ((const void *)0x080F5280)
#define ICON_DISABLED  ((const void *)0x080F3E54)

typedef int (*method_t)(void *);

/* Replacement of method 24: draw the ">" of a button where the option item would draw "No". */
static void rh_draw_value(void **item)
{
	method_t *methods = (method_t *)item[0];

	methods[SLOT_SET_COLOUR](item);
	fw_draw_icon_right(item, methods[SLOT_ENABLED](item) ? ICON_ENABLED : ICON_DISABLED, 0);
}

/* Ask for the "Complete" window: set the bit, the way the firmware itself writes a bit of such a variable
 * (open, lock, write, notify, close; the same calls its manager uses at 0x080722AE to clear the bit). */
static void rh_show_complete(void)
{
	unsigned acc[7];

	fw_bitvar_lock(fw_bitvar_open(acc, DUE_INDEX, 0));
	fw_bitvar_set(acc, DUE_BIT, 0);
	fw_var_notify(acc, 0, 1, 1);
	fw_bitvar_close(acc);
}

/* Replacement of method 19: the option page of the item has closed. If Yes was chosen, write 0 to the three
 * run-hour meters with the firmware's own setter, put the choice back to No and ask for the "Complete" window; then
 * do what the factory method does (give the screen back to the Settings list). Cancel and No leave the variable at
 * No: nothing is written and no window is shown. */
static void rh_leave_edit(void *item)
{
	if (fw_variable_get(RH_VAR) == 1) {
		fw_numeric_set(IDX_MHR, 0);
		fw_numeric_set(IDX_MHS, 0);
		fw_numeric_set(IDX_MHU, 0);
		fw_variable_set(RH_VAR, 0);
		rh_show_complete();
	}
	fw_option_leave_edit(item);
}

/* Clinical Settings list builder, at the call that appends the Restore Defaults button (r0 = list, r1 = that
 * button). Creates the Res Run Hours item, gives it the private method table, appends it, then lets the previous
 * target of the call append Restore Defaults. */
void rh_menu_hook(void *list, void *next_item)
{
	void **item = (void **)fw_text_or_float(RH_VAR, 0);

	if (item) {
		if (item[0] == (void *)OPTION_VTABLE) {
			void **vt = (void **)fw_malloc(OPTION_VTABLE_LEN * sizeof(void *));

			if (vt) {
				fw_memcpy(vt, OPTION_VTABLE, OPTION_VTABLE_LEN * sizeof(void *));
				vt[SLOT_DRAW_VALUE] = (void *)rh_draw_value;
				vt[SLOT_LEAVE_EDIT] = (void *)rh_leave_edit;
				item[0] = vt;
			}
		}
		fw_add_item(list, item);
	}
	rh_chain(list, next_item);
}
