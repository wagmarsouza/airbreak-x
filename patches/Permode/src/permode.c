/* "Permode on the fly" for the AirCurve 10 / AirSense 10 SX567-0401 images built with airbreak-plus.
 * Source of the injected payload at 0x080FCD88 (factory-erased flash below the airbreak-plus payload area).
 * Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os).
 *
 * Entry points (each replaces the target of an existing 4-byte bl):
 *   permode_tss        0x08062C64, 0x08062ED4, 0x0806317E, 0x08063318   were  bl <per-boot hook>   (factory: bl 0x08066F9E)
 *   permode_page_hook  0x0806E2F6                                       was   bl variable_get_by_id   (base images)
 *                                                                             bl lt_page_var_hook     (Learn Targets images)
 * permode_page_hook calls the previous target of that bl first (pm_chain), so both hooks stay in effect.
 *
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and from this project's own decode.
 */
typedef unsigned char u8;

extern int fw_variable_get(int var_id);              /* 0x08066FC6 variable_get_by_id */
extern void fw_variable_set(int var_id, int value);  /* 0x08066E7E variable_set_by_id */

#define VAR_PAGE  0x01BC   /* id of the page on display (0..14) */
#define VAR_ITEM  0x01BD   /* index of the selected item of that page */
#define VAR_MODE  0x020D   /* MOP: therapy mode */

/* A therapy page (class with the method table 0x080F5980, constructor 0x08067480). */
struct page {
	void *methods;
	u8 pad0[0x1C];
	u8 id;                 /* +0x20: 8 = round dial, 9 = bar, 10 = data rows */
	u8 pad1[0x0B];
	struct page *prev;     /* +0x2C: page shown when the dial is turned back (itself on the first page) */
	struct page *next;     /* +0x30: page shown when the dial is turned on (itself on the last page) */
};

/* Head and tail of the list of therapy pages, in the order in which the constructor linked them. */
struct ring {
	struct page *head;     /* the page that "go to the therapy screen" opens (0x0806761E) */
	struct page *tail;
};
#define RING ((struct ring *)0x6800BB60)

_Static_assert(__builtin_offsetof(struct page, id) == 0x20 && __builtin_offsetof(struct page, prev) == 0x2C &&
               __builtin_offsetof(struct page, next) == 0x30, "therapy page layout");

/* The menu controller keeps one pointer per page id. */
#define PAGE_SLOT(ctl, id) (*(struct page **)((ctl) + 0x3C + 4 * (id)))
#define ID_ROUND 8
#define ID_BAR   9
#define ID_DATA  10

/* Therapy-screen style read by the page builder: bit 0 round page, bit 1 bar page, bit 2 data page, bit 3 Ti / I:E page.
 * Always build the three pages (the per-boot hook returned 1 or 6 from the mode at start-up). */
__attribute__((naked)) int permode_tss(void)
{
	__asm__("movs r0, #7\n"
	        "bx lr\n");
}

/* Called from the menu controller update right after the page variable was read: page is the id read (by the
 * previous target of the hooked bl), ctl is the controller. Returns the id of the page to display.
 *  - Links the therapy pages that belong to the current mode into the list (the others are left out, so the
 *    dial does not reach them and the page counter does not count them).
 *  - If the page on display is a therapy page of the other layout, switches to the first page of the right
 *    layout; the caller then changes page by its normal path (hide the old page, show the new one). */
int permode_page(int page, u8 *ctl)
{
	struct page *round = PAGE_SLOT(ctl, ID_ROUND);
	struct page *bar = PAGE_SLOT(ctl, ID_BAR);
	struct page *data = PAGE_SLOT(ctl, ID_DATA);
	struct page *first, *last;
	int mode;

	if (!round || !bar)
		return page;                 /* only one layout exists: nothing to choose */

	mode = fw_variable_get(VAR_MODE);
	if (mode < 3 || mode == 11) {        /* CPAP, AutoSet, APAP, AutoSet For Her */
		first = last = round;
	} else {                             /* S, ST, T, VAuto, ASV, ASVAuto, iVAPS, PAC */
		first = bar;
		last = data ? data : bar;
	}

	if (RING->head != first || RING->tail != last || first->next != last || last->prev != first) {
		RING->head = first;
		RING->tail = last;
		first->prev = first;
		first->next = last;
		last->prev = first;
		last->next = last;
	}

	if (page >= ID_ROUND && page <= ID_DATA && page != first->id && page != last->id) {
		page = first->id;
		fw_variable_set(VAR_PAGE, page);
		fw_variable_set(VAR_ITEM, 0);
	}
	return page;
}

/* 0x0806E2F6: r0 = VAR_PAGE, r4 = menu controller (the caller keeps it there).
 * pm_chain is the previous target of this bl: variable_get_by_id in the base images, lt_page_var_hook in the images
 * that have Learn Targets. It has the signature of variable_get_by_id and returns the page id. */
__attribute__((naked)) int permode_page_hook(void)
{
	__asm__("push {r3, lr}\n"
	        "bl pm_chain\n"
	        "mov r1, r4\n"
	        "bl permode_page\n"
	        "pop {r3, pc}\n");
}
