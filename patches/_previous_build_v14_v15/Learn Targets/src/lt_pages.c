/* Learn Targets for the AirCurve 10 SX567-0401 (ASV and AutoSet For Her images), on top of the v14 menu.
 * Source of the injected payload at 0x080FD530. Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os).
 * This file is the code of ../payload/lt_pages_v15.bin; only the comments differ from the project original
 * kept in src/original/lt_pages_v15.c (the build script checks that both compile to the same bytes).
 *
 * Entry points (each one replaces a single 4-byte instruction of the factory code, see ../README.md):
 *   lt_hook_mask          0x08062414  was  bl scrollbar_add_item  (the call that adds the Mask item)
 *   lt_create_pages       0x0806E28C  was  bl gui_create_menus    (inside menu_controller_init)
 *   lt_default_page_hook  0x08063C58  was  ldrb.w r1, [r0, #0x20] (inside the "go to default page" action)
 *   lt_page_var_hook      0x0806E2F6  was  bl variable_get        (page variable, inside menu_controller_page_sync)
 *   lt_item_var_hook      0x0806E314  was  bl variable_get        (item variable, same function)
 *
 * The end-of-learning dialogs (Calculating targets / Targets learned / Learn Targets failed / Cancel Learn
 * Targets?) are factory dialogs of the 0401; nothing here draws them.
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and from this project's own decode.
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

extern void *fw_malloc(unsigned size);
extern void fw_add_item(void *list, void *item);
extern void fw_gui_create_menus(void *menu, void *context);
extern void *fw_scrollbar_init(void *storage, void *context, int capacity, int title_str_id, int arg);
extern void *fw_page_action(void *storage, int page, int item);
extern void *fw_back_button(void *storage, int str_id, int is_back, void *action, int type);
extern void *fw_text_or_float(int var_id, int arg);
extern void *fw_numeric_var(void *storage, int var_id, int arg);
extern void *fw_static_string(void *storage, int str_id);
extern void *fw_setvar_action(void *storage, int var_id, int value);
extern void *fw_var_button(void *storage, int str_id, int flag, int var_id, void *action);
extern void fw_memcpy(void *dst, const void *src, unsigned size);
extern void fw_variable_set(int var_id, int value);
extern int fw_variable_get(int var_id);
extern int fw_snprintf(char *buf, int size, const char *fmt, ...);
extern void fw_item_draw_bg(void *self);                 /* 0x0806D55E */
extern void *fw_style_for_state(int state);              /* 0x0806B286 */
extern void fw_gui_set_color(int color);                 /* 0x0806A214 */
extern int fw_item_draw_icon(void *self, const void *icon, int x);   /* 0x0806E3C8 */
extern void fw_gui_set_text_mode(int mode);              /* 0x0806A21C */
extern void fw_gui_font_default(void);                   /* 0x0806B242 */
extern void fw_gui_set_text_align(int align);            /* 0x0806A220 */
extern int fw_item_height(void *self);                   /* 0x0806D47C */
extern void fw_gui_disp_string_at(const char *s, int x, int y);     /* 0x0806A23A */
extern int fw_language(void);                            /* 0x0806D160: index of the current language */
extern void fw_static_draw(void *self, int str_id);      /* 0x08066014: draw routine of the static-text item */
extern void fw_setvar_bit_clear(int index, int bit);     /* 0x0806710A: clear one member of a set variable (table 6) */
extern void fw_goto_default_page(void *unused);          /* 0x08063C52: factory action "go to the default page" */

#define STOCK_PAGES   15     /* the factory menu controller holds pages 0..14 */
#define PAGE_SETTINGS 6
#define PAGE_LT       15     /* new: "Learn Targets"  */
#define PAGE_LEARNT   16     /* new: "Targets Learnt" */

/* Variable ids of the 0401 (airbreak's as10_descriptors.py lists them by their three-letter UART name). */
#define VAR_PAGE 0x1BC   /* current menu page */
#define VAR_ITEM 0x1BD   /* current menu item */
#define VAR_ILE  0x21A   /* iVAPS Learn Targets command: 1 = learn */
#define VAR_ZLC  0x27C   /* confirmation of the learnt targets: 1 = accept */
#define VAR_ZLS  0x27B   /* learning state: 0 idle, 1 learning, 2 calculating, 3 valid targets waiting for confirmation */
#define VAR_ZUM  0x2AB   /* non-zero while the clinical menu is open */
#define VAR_SPM  0x2A8   /* status prompt on screen: 2 = "Calculating targets" */
#define SET_ZPK  0x0F    /* table-6 index of the set variable ZPK (status-prompt requests); member 1 = Calculating */
#define VAR_ZIT  0x1F8   /* "Learning..."    countdown, (minutes << 8) | seconds */
#define VAR_ZIC  0x1F7   /* "Calculating..." countdown, same packing */
#define VAR_PHT  0x02F   /* Height, cm */
#define VAR_PHI  0x030   /* Height, inches */
#define VAR_EPI  0x1E9   /* EPAP */
#define VAR_ZLP  0x1F0   /* pressure support used while learning */
#define VAR_WPM  0x1EA   /* Min PS */
#define VAR_WPA  0x1EB   /* Max PS */
#define VAR_ITX  0x1DD   /* Ti Max */
#define VAR_ITN  0x1DC   /* Ti Min */
#define VAR_TRIG 0x246
#define VAR_CYC  0x245
#define VAR_MASK 0x213
#define VAR_ZLR  0x148   /* learnt Target Pt Rate */
#define VAR_ZLV  0x149   /* learnt Target Va */

/* String ids of the 0401 string table. */
#define STR_HOME          0x00
#define STR_LEARN_TARGETS 37     /* menu item label */
#define STR_LT_TITLE      6      /* page title "Learn Targets" */
#define STR_BACK          0x5E
#define STR_CANCEL        95
#define STR_ACCEPT        102
#define STR_EMPTY         0xDE

/* Composite action for the "Learn Targets >" item. Same layout as the factory action objects:
 * object = { vtable pointer, ... }, "execute" is vtable slot 2. Starts learning and opens page 15. */
static void lt_start_exec(void *self)
{
	(void)self;
	fw_variable_set(VAR_ILE, 1);
	fw_variable_set(VAR_PAGE, PAGE_LT);
	fw_variable_set(VAR_ITEM, 1);
}
static void (*const lt_start_vtable[4])(void *) = { 0, 0, lt_start_exec, 0 };

static void add_numeric(void *list, int var_id, int arg)
{
	void *s = fw_malloc(0x1c);
	if (s)
		fw_add_item(list, fw_numeric_var(s, var_id, arg));
}

/* Countdown line shown as time (the 0204 formats the same item with "%02d:%02d").
 * The factory numeric item of the 0401 (constructor 0x0806645C, vtable 0x080F2BB8 with 31 methods; the base
 * class at 0x080F2CF0 has pure methods and cannot be used) returns the value text through method 25
 * (self, buf, size), from the value cached at self+0x18; for ZIT / ZIC it prints "001958". Here the item is the
 * factory one, with a RAM copy of its vtable in which only method 25 is replaced: the value is
 * (minutes << 8) | seconds, printed as "mm:ss". */
#define NUMERIC_VTABLE      ((void *const *)0x080F2BB8)
#define NUMERIC_VTABLE_LEN  31
#define VT_SLOT_VALUE_TEXT  25
static void lt_time_text(void *self, char *buf, int size)
{
	int v = *(int *)((u8 *)self + 0x18);
	fw_snprintf(buf, size, "%02d:%02d", (v >> 8) & 0xff, v & 0xff);
	buf[size - 1] = 0;
}

static void add_time(void *list, void **time_vtable, int var_id)
{
	void *s = fw_malloc(0x1c);
	if (!s)
		return;
	void **item = (void **)fw_numeric_var(s, var_id, 0);
	if (time_vtable)
		item[0] = time_vtable;
	fw_add_item(list, item);
}

/* ---- "< Stop Learning" (as in the 0204) -------------------------------------------------------------------------
 * The button writes ZUI := 4, the cancel-Learn-Targets command the 0204 uses on this same button; the firmware
 * then opens its own dialog "Cancel Learn Targets?  No / Yes" and, on Yes, ends the learning (system state 9 -> 1,
 * pressure to zero). This only works because the patch also permits value 9 of the system-state variable ZRM
 * (allowed-values mask 0xDFF -> 0xFFF, as in the 0204): in the factory 0401 that value is forbidden, the device
 * enters learning while considering itself stopped, and nothing takes it out of that state (measured).
 * Label: the 0401 has no "Stop Learning" string. The button is the factory back_button (vtable 0x080F4094) with a
 * RAM copy of the vtable in which only method 4 (draw) is replaced by lt_stop_draw, which repeats the factory
 * draw sequence (0x08065622 / 0x0806564E / 0x0806E41E) with its own text. The translations are string 0x6E of the
 * 0204, in the firmware's language order. */
#define VAR_ZUI           0x2A1
#define BACK_VTABLE       ((void *const *)0x080F4094)
#define BACK_VTABLE_LEN   20
#define VT_SLOT_DRAW      4
#define BACK_ICON         ((const void *)0x080F5230)
static const char *const lt_stop_text[7] = {
	"Stop Learning", "Arrêt mesure iVAPS", "Diag.mod. stoppen", "Stop rilevamento",
	"Detener aprendizaje", "Parar Reconhec.", "Stop leren"
};

static void lt_stop_exec(void *self)
{
	(void)self;
	fw_variable_set(VAR_ZUI, 4);
}
static void (*const lt_stop_vtable[4])(void *) = { 0, 0, lt_stop_exec, 0 };

static void lt_stop_draw(void *self)
{
	unsigned lang = (unsigned)fw_language();
	fw_item_draw_bg(self);
	fw_gui_set_color(*(int *)fw_style_for_state(*((u8 *)self + 8)));
	int x = fw_item_draw_icon(self, BACK_ICON, 0);
	fw_gui_set_text_mode(2);
	fw_gui_font_default();
	fw_gui_set_text_align(0x0c);
	fw_gui_disp_string_at(lt_stop_text[lang < 7 ? lang : 0], x + 5, fw_item_height(self) / 2);
}

static void add_stop(void *list)
{
	void **action = (void **)fw_malloc(8);
	void *s = fw_malloc(0x14);
	void **vt = (void **)fw_malloc(BACK_VTABLE_LEN * sizeof(void *));
	if (!action || !s || !vt)
		return;
	action[0] = (void *)lt_stop_vtable;
	action[1] = 0;
	fw_memcpy(vt, BACK_VTABLE, BACK_VTABLE_LEN * sizeof(void *));
	vt[VT_SLOT_DRAW] = (void *)lt_stop_draw;
	void **item = (void **)fw_back_button(s, STR_BACK, 1, action, 0x29);
	item[0] = vt;
	fw_add_item(list, item);
}

/* ---- page 16 "Targets Learnt" (page 17 of the 0204, built at 0x0803AB32..0x0803AC64 there) ----------------------
 * Lines of the 0204 page: text "Targets Learnt"; button Accept (ZLC := 1); Height (cm / in); learnt Target Pt Rate
 * and Target Va (ZLR, ZLV); button Cancel (ZUI := 4, the same command as Stop Learning).
 * The 0401 has no "Targets Learnt" string: the line is the factory static-text item (vtable 0x080F41F4) with a RAM
 * copy of the vtable in which only method 4 (draw) is replaced; the factory draw is called with the empty string
 * (background and rules) and the text is drawn on top. The translations are string 111 of the 0204. */
#define STATIC_VTABLE      ((void *const *)0x080F41F4)
#define STATIC_VTABLE_LEN  20
static const char *const lt_learnt_text[7] = {
	"Targets Learnt", "iVAPS mesure cible", "Zieldaten erfasst", "Target rilevati",
	"Objetivos aprendidos", "Alvos Reconhecidos", "Doelen geleerd"
};

static void lt_learnt_draw(void *self)
{
	unsigned lang = (unsigned)fw_language();
	fw_static_draw(self, STR_EMPTY);
	fw_gui_disp_string_at(lt_learnt_text[lang < 7 ? lang : 0], 5, fw_item_height(self) / 2);
}

static void add_learnt_header(void *list)
{
	void *s = fw_malloc(0xc);
	void **vt = (void **)fw_malloc(STATIC_VTABLE_LEN * sizeof(void *));
	if (!s || !vt)
		return;
	fw_memcpy(vt, STATIC_VTABLE, STATIC_VTABLE_LEN * sizeof(void *));
	vt[VT_SLOT_DRAW] = (void *)lt_learnt_draw;
	void **item = (void **)fw_static_string(s, STR_EMPTY);
	item[0] = vt;
	fw_add_item(list, item);
}

/* Accept: confirms the targets (ZLC := 1; the engine then stores Target Pt Rate / Target Va and continues in
 * therapy) and runs the factory action "go to the default page" (0x08063C52, the one therapy uses when it starts).
 * Without it the page variable stays at 15 and the screen would show "Learning... 00:00" with therapy running.
 * The page must NOT be a fixed number: the therapy screen is page 9 on the ASV image and page 8 on the For Her
 * image, and switching the For Her image to page 9 faulted (measured). At this point the ZIT countdown is already
 * 0, so lt_default_page_hook returns the factory page. */
static void lt_accept_exec(void *self)
{
	fw_variable_set(VAR_ZLC, 1);
	fw_goto_default_page(self);
}
static void (*const lt_accept_vtable[4])(void *) = { 0, 0, lt_accept_exec, 0 };

static void add_accept(void *list)
{
	void **action = (void **)fw_malloc(8);
	void *s = fw_malloc(0x14);
	if (!action || !s)
		return;
	action[0] = (void *)lt_accept_vtable;
	action[1] = 0;
	fw_add_item(list, fw_back_button(s, STR_ACCEPT, 0, action, 0x29));
}

static void add_setvar_button(void *list, int str_id, int is_back, int var_id, int value)
{
	void *a = fw_malloc(0xc);
	void *s = fw_malloc(0x14);
	if (!a || !s)
		return;
	fw_add_item(list, fw_back_button(s, str_id, is_back, fw_setvar_action(a, var_id, value), 0x29));
}

static void add_text(void *list, int var_id)
{
	void *item = fw_text_or_float(var_id, 0);
	if (item)
		fw_add_item(list, item);
}

static void add_back(void *list, int str_id, void *action)
{
	void *s = fw_malloc(0x14);
	if (s && action)
		fw_add_item(list, fw_back_button(s, str_id, 1, action, 0x29));
}

static void *goto_page(int page, int item)
{
	void *s = fw_malloc(8);
	return s ? fw_page_action(s, page, item) : 0;
}

/* Page 15 "Learn Targets". */
static void *lt_page(void *context)
{
	void *s = fw_malloc(0x2c);
	if (!s)
		return 0;
	void *list = fw_scrollbar_init(s, context, 20, STR_LT_TITLE, 0);
	add_back(list, STR_BACK, goto_page(PAGE_SETTINGS, 0));
	void **tvt = (void **)fw_malloc(NUMERIC_VTABLE_LEN * sizeof(void *));
	if (tvt) {
		fw_memcpy(tvt, NUMERIC_VTABLE, NUMERIC_VTABLE_LEN * sizeof(void *));
		tvt[VT_SLOT_VALUE_TEXT] = (void *)lt_time_text;
	}
	add_time(list, tvt, VAR_ZIT);
	add_time(list, tvt, VAR_ZIC);
	add_numeric(list, VAR_PHT, 1);
	add_numeric(list, VAR_PHI, 1);
	add_numeric(list, VAR_EPI, 0);
	add_numeric(list, VAR_ZLP, 0);
	add_stop(list);
	add_numeric(list, VAR_WPM, 0);
	add_numeric(list, VAR_WPA, 0);
	add_numeric(list, VAR_ITX, 1);
	add_numeric(list, VAR_ITN, 1);
	add_text(list, VAR_TRIG);
	add_text(list, VAR_CYC);
	add_text(list, VAR_MASK);
	return list;
}

/* Page 16 "Targets Learnt". */
static void *lt_learnt_page(void *context)
{
	void *s = fw_malloc(0x2c);
	if (!s)
		return 0;
	void *list = fw_scrollbar_init(s, context, 7, STR_LT_TITLE, 0);
	add_learnt_header(list);
	add_accept(list);
	add_numeric(list, VAR_PHT, 1);
	add_numeric(list, VAR_PHI, 1);
	add_numeric(list, VAR_ZLR, 0);
	add_numeric(list, VAR_ZLV, 1);
	add_setvar_button(list, STR_CANCEL, 1, VAR_ZUI, 4);
	return list;
}

/* Hooks inside menu_controller_page_sync (0x0806E2E8), replacing its two  bl variable_get  reads (page 0x1BC at
 * 0x0806E2F6, item 0x1BD at 0x0806E314). Same rule as the 0204 (0x08047424 there): while the clinical menu is open
 * (ZUM != 0) and valid targets wait for confirmation (ZLS == 3) the page is "Targets Learnt" with the cursor on
 * line 1 (Accept). */
static int lt_learnt_pending(void)
{
	return fw_variable_get(VAR_ZUM) != 0 && fw_variable_get(VAR_ZLS) == 3;
}

/* The 0401 learning manager requests the "Calculating targets" prompt when it starts calculating (0x080D4378:
 * member 1 of ZPK) and never withdraws the request; the 0204 manager withdraws it when it leaves the calculation
 * and when it leaves learning (0x080BA118 and 0x080BA57C there). Without this the "Calculating targets" dialog
 * comes back after the result is acknowledged and stays on screen with the device stopped (measured).
 * Here: if the prompt is on screen (SPM == 2) and learning is not calculating (ZLS != 2), withdraw the request. */
int lt_page_var_hook(int var_id)
{
	int page = fw_variable_get(var_id);
	if (fw_variable_get(VAR_SPM) == 2 && fw_variable_get(VAR_ZLS) != 2)
		fw_setvar_bit_clear(SET_ZPK, 1);
	return lt_learnt_pending() ? PAGE_LEARNT : page;
}

int lt_item_var_hook(int var_id)
{
	int item = fw_variable_get(var_id);
	return lt_learnt_pending() ? 1 : item;
}

/* Replaces the call to gui_create_menus: builds the factory menus, then moves the 15 inline page pointers
 * (menu + 0x3C) into a 17-entry heap table, adds pages 15 and 16, and stores the table pointer in the first inline
 * slot. The four page-lookup sites patched in the image read the table through that pointer. */
void lt_create_pages(void *menu, void *context)
{
	fw_gui_create_menus(menu, context);

	void **inline_pages = (void **)((u8 *)menu + 0x3c);
	void **pages = (void **)fw_malloc((STOCK_PAGES + 2) * sizeof(*pages));
	if (!pages)
		return;
	fw_memcpy(pages, inline_pages, STOCK_PAGES * sizeof(*pages));
	pages[PAGE_LT] = lt_page(context);
	pages[PAGE_LEARNT] = lt_learnt_page(context);
	*(void ***)inline_pages = pages;
}

/* Replaces the call that adds the Mask item to the Settings list: adds Mask, then the "Learn Targets >" item.
 * The item is the factory variable-bound button on ILE, so it is listed only when ILE is available (iVAPS mode). */
void lt_hook_mask(void *list, void *item)
{
	fw_add_item(list, item);          /* the original call: Mask */

	void **action = (void **)fw_malloc(8);
	if (!action)
		return;
	action[0] = (void *)lt_start_vtable;
	action[1] = 0;
	void *s = fw_malloc(0x1c);
	if (!s)
		return;
	fw_add_item(list, fw_var_button(s, STR_LEARN_TARGETS, 0, VAR_ILE, action));
}

/* Hook inside the factory action "go to the default page" (0x08063C52), replacing  ldrb.w r1, [r0, #0x20].
 * In: r0 = menu controller. Out: r1 = page. Only while learning is running (command ILE == 1 AND countdown
 * ZIT != 0) the default page is 15; otherwise the factory value. */
__attribute__((naked)) void lt_default_page_hook(void)
{
	__asm__(
		"push {r3, r4, r5, lr}\n"
		"ldrb.w r4, [r0, #0x20]\n"
		"movw r0, #0x21A\n"
		"bl fw_variable_get\n"
		"cmp r0, #1\n"
		"bne 1f\n"
		"movw r0, #0x1F8\n"
		"bl fw_variable_get\n"
		"cbz r0, 1f\n"
		"movs r4, #15\n"
		"1:\n"
		"mov r1, r4\n"
		"pop {r3, r4, r5, pc}\n");
}
