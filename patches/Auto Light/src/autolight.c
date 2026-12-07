/* "Auto Light" for the AirCurve 10 SX567-0401 ASV images built with airbreak-plus.
 * Source of the injected payload at 0x0803FC00 (factory-erased flash at the top of the configuration block).
 * Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os).
 *
 * Entry points (each replaces one 4-byte call instruction of the image):
 *   al_menu_hook     0x08061708 and 0x08061914  was  bl <append of the Airplane Mode item in the two My Options lists>
 *   al_timeout_gate  0x0807A120                 was  bl variable_get_by_id   (the display time-out routine asking
 *                                                                             for the factory "stay lit" variable)
 *
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and from this project's own decode.
 */
extern void fw_add_item(void *list, void *item);     /* 0x08064E8C scrollbar_add_item */
extern void *fw_text_or_float(int var_id, int arg);  /* 0x08065D54 item bound to a g[8] option variable */
extern int fw_variable_get(int var_id);              /* 0x08066FC6 variable_get_by_id */
extern void al_chain(void *list, void *item);        /* previous target of the two hooked calls */

#define AL_VAR 0x023F   /* reclaimed reminder variable RXW: 0 = Auto Light On (factory time-out), 1 = Off (stay lit) */

/* My Options list builder, at the call that appends the Airplane Mode item (r0 = list, r1 = that item).
 * Creates the Auto Light item and hands it to the previous target of the call in place of the Airplane Mode item:
 * in an image without Col. Palette that target is the list append itself; with Col. Palette it is that patch's
 * hook, which appends its own item and then the item it was given. Airplane Mode is appended after that, so the
 * order is Run Mask Fit, [Col. Palette,] Auto Light, Airplane Mode. */
void al_menu_hook(void *list, void *next_item)
{
	void *item = fw_text_or_float(AL_VAR, 0);

	if (item) {
		al_chain(list, item);
		fw_add_item(list, next_item);
	} else {
		al_chain(list, next_item);
	}
}

/* Display time-out routine (0x0807A112), at its call that reads the factory variable ZBO (r0 = its id, 0x25C).
 * The routine returns without dimming or switching anything off when the value it gets is 1.
 * ZBO keeps its meaning; when it is not 1, the answer is the Auto Light setting (1 = Off = stay lit). */
int al_timeout_gate(int zbo_id)
{
	int value = fw_variable_get(zbo_id);

	if (value != 1)
		value = fw_variable_get(AL_VAR);
	return value;
}
