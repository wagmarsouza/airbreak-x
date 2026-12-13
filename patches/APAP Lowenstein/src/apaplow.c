/* "APAP Lowenstein" for the AirCurve 10 SX567-0401 ASV images built with airbreak-plus.
 * Source of the injected payload at 0x0803E000 (factory-erased flash in the upper part of the configuration block).
 * Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os, hard float).
 *
 * Only Mode APAP (Mode setting = 2) is changed; in every other mode each entry point calls the routine it replaced.
 *
 * Entry points
 *   menu (three call instructions of the clinical Settings list builder)
 *     lw_hook_mask      0x08062414  append of the Mask item        -> row "APAP" (std / dyn) first
 *     lw_hook_epr       0x08062576  append of the EPR item         -> row "softPAP" (On / Off) first
 *     lw_hook_eprlevel  0x080625A6  append of the EPR Level item   -> row "softPAP Level" (1..3) first, shown only
 *                                                                     while softPAP is On
 *   therapy (four pointers in the method tables of the factory AutoSet modules; each is the routine called every
 *   pass of 10 ms)
 *     lw_flat_step      0x080F8B18  was 0x080B7231  flow-limitation (flattening) response
 *     lw_snore_step     0x080F92B0  was 0x080B2F89  snore response
 *     lw_apnea_step     0x080F8D58  was 0x080B96F5  apnea response
 *     lw_epr_step       0x080F886C  was 0x080BC081  expiratory pressure relief
 *
 * Pressure response. The factory AutoSet keeps three pressure components above the minimum pressure (flattening
 * fvar 0xA2, snore fvar 0xD5, apnea fvar 0x2B) and adds them. In Mode APAP the three factory routines still run, so
 * that their detectors stay current, but what they add is discarded: the snore and apnea components are held at 0
 * and the flattening component carries the whole pressure above the minimum, driven by the step tables read from
 * the Lowenstein P28 firmware (prisma SMART / SOFT, Update35298.bin): see lw_titrate().
 *
 * Expiratory relief. In Mode APAP the factory EPR routine is kept in its "off" state and the relief term of the
 * final pressure command (fvar 0x29) is written by lw_softpap(): levels 1 and 2 with the depths and timing read from
 * the same firmware; level 3 adds a pressure increase during inspiration (three levels: inspiration, early
 * expiration, end of expiration), which that firmware does not contain - its size, ceiling and shape were measured
 * on recordings of a prisma 20A running APAP with softPAP 3. The pace of the pressure decrease comes from the same
 * recordings. Since 2026-11-29 the inspiratory increase of level 3 follows the inspiratory flow of the breath in
 * course instead of a fixed time (on the prisma it is held 0.8 s and then falls, whatever the breath does): it is a
 * support of the breath, so it comes with the inspiration and leaves with it.
 *
 * One comfort layer at a time, and the last setting wins (owner's rule, 2026-12-05 and 2026-12-08: "KPAP On forces
 * softPAP Off, and the menu must show it" ; "turning softPAP On puts KPAP at Off"). On an image that has the
 * KairosPAP package, once the KPAP row is offered in Mode APAP (a later package, APAP F&P, brings KPAP to this
 * Mode): setting KPAP On puts softPAP at Off (its row shows Off the next time the list is refreshed, right after
 * the KPAP row is stored); setting softPAP On puts KPAP at Off, at the moment the softPAP row is stored; if both
 * are found On without either row having been stored, KPAP stays, softPAP goes to Off and gives nothing meanwhile.
 * On an image where KPAP is not offered in Mode APAP nothing of this acts.
 *
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and common_code.h and from this project's decode.
 */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

extern void *fw_malloc(unsigned size);                                   /* 0x08063D5C */
extern void fw_add_item(void *list, void *item);                         /* 0x08064E8C scrollbar_add_item */
extern void *fw_inplace_ctor(void *obj, int var_id, int flag);           /* 0x0806645C option variable edited in place */
extern int fw_item_update_visible(void *item);                           /* 0x0806E4C8 method 12 of a variable row */
extern void fw_item_set_flag(void *item, int mask, int on);              /* 0x0806E4B2 */
extern int fw_variable_get(int var_id);                                  /* 0x08066FC6 variable_get_by_id */
extern void fw_variable_set(int var_id, int value);                      /* 0x08066E7E variable_set_by_id */
extern void fw_flat_step(void *module);                                  /* 0x080B7230 */
extern void fw_snore_step(void *module);                                 /* 0x080B2F88 */
extern void fw_apnea_step(void *module);                                 /* 0x080B96F4 */
extern void fw_epr_step(void *module);                                   /* 0x080BC080 */
extern void lw_chain_mask(void *list, void *item);                       /* previous target of the hooked Mask call */
extern void fw_fvar_ptr(float **out, int id);                            /* 0x080A082A: *out = address of a therapy float variable */
extern int fw_ivars[];                                                   /* 0x2000E750 therapy integer variables; the floats start 0x7E words above */

#define IV (fw_ivars)
#define FV ((float *)(fw_ivars + 0x7E))
#define FW ((u32 *)(fw_ivars + 0x7E))

/* settings */
#define VAR_MODE        0x020D   /* Mode: 2 = APAP */
#define VAR_APAP_TYPE   0x0239   /* reclaimed RPO: 0 = dyn, 1 = std */
#define VAR_SOFTPAP     0x023A   /* reclaimed RPH: 0 = On, 1 = Off */
#define VAR_SOFTPAP_LVL 0x023B   /* reclaimed RPW: options "1", "2", "3" = values 0, 1, 2 */
#define VAR_OA_COUNT    0x0121   /* CAC: obstructive apneas counted by the firmware */
#define VAR_HYP_COUNT   0x0117   /* HYC: hypopneas counted by the firmware */
#define MODE_APAP       2
#define VAR_KPAP        0x023D   /* KPAP of the KairosPAP package: 1 = On */

/* KPAP is in charge of Mode APAP: its setting is On and its row is offered in this Mode. The second part is read
 * from the record of the KPAP row in the menu registry of the input image (not word aligned; byte 4 = Modes 0 to 7,
 * one bit each): the package that brings KPAP to Mode APAP sets that bit, and until then this is never true. */
#if HAS_KPAP
extern const volatile unsigned char lw_kpap_registry[8];
__attribute__((noinline)) static int lw_kpap_in_charge(void)
{
	return ((lw_kpap_registry[4] >> MODE_APAP) & 1) && fw_variable_get(VAR_KPAP) == 1;
}
#else
#define lw_kpap_in_charge() 0
#endif

/* softPAP as the therapy takes it: the setting, and never while KPAP is in charge. */
__attribute__((noinline)) static int lw_softpap_on(void)
{
	return fw_variable_get(VAR_SOFTPAP) == 0 && !lw_kpap_in_charge();
}

/* therapy variables */
#define IV_TIME     0x00   /* pass counter of the therapy loop, 10 ms per count */
#define IV_RUNMODE  0x6F   /* running mode: 2 = AutoSet / APAP / AutoSet for Her */
#define IV_HOLD     0x76   /* not 0 while the factory code holds the automatic pressure at the minimum */
#define FV_PMAX     0x09   /* Max Pressure setting */
#define FV_PMIN     0x0A   /* Min Pressure setting */
#define FV_FLOW     0x25   /* patient flow, leak removed, L/min, positive = inspiration */
#define FV_AUTO     0x28   /* automatic pressure target */
#define FV_RELIEF   0x29   /* relief term of the final pressure command */
#define FV_APNEA    0x2B   /* factory apnea component */
#define FV_BASE     0x2D   /* therapy pressure after the ramp */
#define FV_EXP      0x91   /* expiratory pressure as the factory EPR routine reports it: the SD card record reads it */
#define FV_FLAT     0xA2   /* factory flattening component; in Mode APAP: the whole pressure above the minimum */
#define FV_SNORE    0xD5   /* factory snore component */
/* scratch words: no firmware code reads them; KPAP uses them only in Mode CPAP and AutoSet, Ramp Auto only in the
 * running modes 4, 5, 6 and 9 */
#define IV_W0       0x08
#define IV_W1       0x41
#define FV_W2       0x21
#define FV_W3       0xB2   /* a working word of the iVAPS servo, which does not run in the AutoSet running mode (softPAP) */
#define FV_CARD     0xAD   /* another one: the pressure the SD card record is given while the increase of softPAP 3 acts.
                            * (KairosPAP keeps a word of its state here, but only in Mode CPAP and AutoSet.) */

#define HPA 1.0197f        /* cmH2O per hPa: the Lowenstein tables are in hPa */

/* ---------------------------------------------------------------------------------------------------------------
 * Menu rows
 * ------------------------------------------------------------------------------------------------------------- */
/* The three rows are objects of the firmware's own class for an option variable edited in place (the class of the
 * factory "EPR Level" row, constructor 0x0806645C, method table 0x080F2BB8): pressing the dial on the row starts
 * the edit, turning it walks through the options, pressing again stores the choice. Name and option texts come
 * from the descriptor of the variable. */

/* Method 12 of the softPAP Level row. The factory method copies the visibility of the bound variable into bit 4
 * of the item flags and tells whether the bit changed; this one also clears the bit while softPAP is Off. */
__attribute__((section(".lwtail3"))) static int level_update_visible(void *item)
{
	u8 *flags = (u8 *)item + 0x10;
	int before = (*flags >> 4) & 1;

	fw_item_update_visible(item);
	if (fw_variable_get(VAR_SOFTPAP) != 0)
		fw_item_set_flag(item, 0x10, 0);
	return ((*flags >> 4) & 1) != before;
}

/* Method table of the softPAP Level row: the factory table 0x080F2BB8 (two header words, 31 entries) with
 * entry 12 replaced. The build compares every other word with the image. */
const void *const lw_level_vtable[2 + 31] = {
	0, 0,
	0, 0, (void *)0x0806D389, (void *)0x0806D437, (void *)0x0806E605, (void *)0x0806D381, (void *)0x080662F5, 0, 0,
	(void *)0x08066301, (void *)0x0806D387, (void *)0x0806E4C3, (void *)level_update_visible, (void *)0x0806E501,
	(void *)0x0806E50B, (void *)0x0806D5C7, (void *)0x0806629D, (void *)0x0806D543, (void *)0x080662BB,
	(void *)0x080662D9, (void *)0x0806E5C3, (void *)0x08066499, (void *)0x0806E585, (void *)0x0806E621,
	(void *)0x0806E689, (void *)0x08066501, (void *)0x0806E75D, (void *)0x0806632D, (void *)0x08066489,
	(void *)0x080664AB, (void *)0x080664B7,
};

#if HAS_KPAP
/* The softPAP row and KPAP: the last setting wins.
 * Entry 12 (called for every row each time the list is refreshed): if KPAP is in charge of Mode APAP and the
 * softPAP setting is On, softPAP is put at Off, with the routine the menu itself stores a setting with, and then
 * the factory routine runs: the row shows Off, and the softPAP Level row, which comes after this one, hides as it
 * does whenever softPAP is Off. This acts when the KPAP row has just been stored On, and when both were On already.
 * Entry 29 (stores the value being edited; the factory routine is the first line): if softPAP was stored On while
 * KPAP is in charge, the KPAP setting goes to Off. The row is not locked in any way. */
static int softpap_update_visible(void *item)
{
	if (lw_kpap_in_charge() && fw_variable_get(VAR_MODE) == MODE_APAP && fw_variable_get(VAR_SOFTPAP) == 0)
		fw_variable_set(VAR_SOFTPAP, 1);
	return fw_item_update_visible(item);
}

static void softpap_store(void *item)
{
	fw_variable_set(VAR_SOFTPAP, *(int *)((u8 *)item + 0x18));
	if (fw_variable_get(VAR_SOFTPAP) == 0 && fw_variable_get(VAR_MODE) == MODE_APAP && lw_kpap_in_charge())
		fw_variable_set(VAR_KPAP, 0);
}

/* Method table of the softPAP row: the factory table 0x080F2BB8 with the entries 12 and 29 replaced. The build
 * compares every other word with the image. */
const void *const lw_softpap_vtable[2 + 31] = {
	0, 0,
	0, 0, (void *)0x0806D389, (void *)0x0806D437, (void *)0x0806E605, (void *)0x0806D381, (void *)0x080662F5, 0, 0,
	(void *)0x08066301, (void *)0x0806D387, (void *)0x0806E4C3, (void *)softpap_update_visible, (void *)0x0806E501,
	(void *)0x0806E50B, (void *)0x0806D5C7, (void *)0x0806629D, (void *)0x0806D543, (void *)0x080662BB,
	(void *)0x080662D9, (void *)0x0806E5C3, (void *)0x08066499, (void *)0x0806E585, (void *)0x0806E621,
	(void *)0x0806E689, (void *)0x08066501, (void *)0x0806E75D, (void *)0x0806632D, (void *)0x08066489,
	(void *)softpap_store, (void *)0x080664B7,
};
#define SOFTPAP_TABLE (lw_softpap_vtable + 2)
#else
#define SOFTPAP_TABLE 0
#endif

/* The menu routines below live in the second area, after the card record routine (moved 2026-11-22: the first area
 * ends where the PCV package begins). */
__attribute__((section(".lwtail2"))) static void add_row(void *list, int var_id, const void *const *table)
{
	void **item = (void **)fw_malloc(0x1C);

	if (item) {
		fw_inplace_ctor(item, var_id, 0);
		if (table)
			item[0] = (void *)table;
		fw_add_item(list, item);
	}
}

__attribute__((section(".lwtail2"))) void lw_hook_mask(void *list, void *mask_item)
{
	add_row(list, VAR_APAP_TYPE, 0);
	lw_chain_mask(list, mask_item);
}

__attribute__((section(".lwtail2"))) void lw_hook_epr(void *list, void *epr_item)
{
	add_row(list, VAR_SOFTPAP, SOFTPAP_TABLE);
	fw_add_item(list, epr_item);
}

__attribute__((section(".lwtail2"))) void lw_hook_eprlevel(void *list, void *eprlevel_item)
{
	add_row(list, VAR_SOFTPAP_LVL, lw_level_vtable + 2);
	fw_add_item(list, eprlevel_item);
}

/* ---------------------------------------------------------------------------------------------------------------
 * Pressure response (Lowenstein P28 tables)
 * ------------------------------------------------------------------------------------------------------------- */
#define EPOCH        12400   /* 124 s: the model evaluates mild events and the decrease on this grid */
#define RESTART_GAP  50      /* passes without a call after which the state starts again */
#define SNORE_BREATHS 6      /* snoring breaths for one step */
#define MED_SNORE    2       /* snoring breaths in an epoch (fewer than six) for the medium step at its end */
#define PEN_MED      1       /* quiet epochs added before the first step down after a medium step */
#define SNORE_DELAY  3       /* x 1.28 s: the snore step comes 2.56 to 3.84 s after the sixth snoring breath */
#define STRONG_WAIT  18      /* x 2.56 s = 46 s after a strong step before the next apnea / hypopnea is answered */
#define OA_LIMIT     (13.0f * HPA)   /* apnea / hypopnea steps stop here ("P oA", factory default of the P28) */

/* tables indexed by the quarter of the pressure range the pressure is in: < 25 %, < 50 %, < 75 %, the rest */
static const float T_STRONG[4] = { 1.5f * HPA, 1.0f * HPA, 1.0f * HPA, 0.5f * HPA };   /* T4: apnea, hypopnea, snore */
static const float T_MILD[2][4] = { { 0.5f * HPA, 0.5f * HPA, 0.2f * HPA, 0.0f },      /* T2 dYn: flattening */
				    { 0.5f * HPA, 0.0f, 0.0f, 0.0f } };                /* T2 Std */
static const float T_DOWN[4] = { 0.25f * HPA, 0.25f * HPA, 0.5f * HPA, 1.0f * HPA };   /* T1 */
static const float T_MED[4] = { 1.0f * HPA, 1.0f * HPA, 0.5f * HPA, 0.5f * HPA };      /* T3: moderate snoring */
static const u8 N_FLAT[4] = { 5, 4, 4, 3 };            /* flattened breaths in an epoch before a step */
static const u8 N_DOWN[4] = { 2, 2, 1, 1 };            /* quiet epochs for a step down, by the quarter it starts from (measured on a prisma 20A) */

__attribute__((section(".lwtail3"))) __attribute__((noinline)) static int lw_active(void)
{
	return fw_variable_get(VAR_MODE) == MODE_APAP;
}

__attribute__((section(".lwtail3"))) __attribute__((noinline)) static int quarter(float above, float range)
{
	float pct;

	if (range < 0.5f * HPA)
		range = 0.5f * HPA;
	pct = above / range + 0.0005f;          /* a pressure exactly on a quarter belongs to the upper one */
	if (pct < 0.25f)
		return 0;
	if (pct < 0.50f)
		return 1;
	if (pct < 0.75f)
		return 2;
	return 3;
}

/* State, packed in two scratch words:
 *   w0  bits 0-11 last pass seen | 12-15 epoch number (low bits) | 16-20 wait after a strong step, in units of
 *       2.56 s | 21-23 epochs without events | 24-27 last obstructive apnea count (low bits)
 *       | 28-31 last hypopnea count (low bits)
 *   w2  bits 0-5 flattened breaths in the epoch | 6-11 snoring breaths since the epoch began or since the last
 *       snore step | 12-13 snore steps in the epoch | 14 the epoch is not quiet | 15 the first epoch is over
 *       | 16-23 0xA5 when the words hold a state of this routine | 24 a step down has been taken since the last
 *       epoch that was not quiet | 25-27 quiet epochs wanted before the first step down | 28 the further steps
 *       down come every quiet epoch (0: every second one) | 29-30 snore step on its way: 1.28 s periods left
 *       | 31 a strong step has been taken in this epoch
 * Measured on a prisma 20A (22 nights, 94 h, target pressure second by second against the epochs and events the
 * device itself recorded): every obstructive apnea or hypopnea is answered at once with the strong step, the next
 * one not before about 45 s; an epoch with two to five snoring breaths ends with the medium step; an epoch with
 * enough flattened breaths, and nothing stronger, ends with the mild step. The decrease (823 steps down read):
 * the first step down after a mild or a medium step waits N_DOWN of the quarter the rise STARTED from, plus one
 * epoch after a medium step (2 2 1 1 / 3 3 2 2); after a strong event or step it waits four quiet epochs, or three
 * when the pressure after the first strong step of the epoch is in the top quarter; the further steps come every
 * second quiet epoch when the previous step down started in the lower half of the pressure range and every quiet
 * epoch when it started in the upper half.
 * The snore step (dYn) comes about 3.5 s after the sixth snoring breath of the epoch; when the epoch ends first it is
 * not taken and the epoch is answered as moderate snoring. It starts the same wait as an apnea step, and an apnea or
 * hypopnea step takes the place of a snore step that was on its way. (Whole nights against the device, rule picked
 * on the other nights: dYn 98.6 %, Std 99.6 % of the seconds within 0.49 hPa.)
 * An epoch is quiet when it had no apnea or hypopnea, no step, fewer than two snoring breaths and fewer flattened
 * breaths than a step needs; single snoring or flattened breaths do not hold the decrease. */
#define W2_MAGIC 0x00A50000u

__attribute__((section(".lwtail3"))) __attribute__((noinline)) static float step_up(float above, float size, float limit)
{
	if (above + size > limit)
		size = limit - above;
	if (size < 0.0f)
		size = 0.0f;
	return above + size;
}

/* One pass. above = pressure above the minimum as it was left by the previous pass; flat_breath = the factory
 * detector has just classified a breath as flow limited. Returns the new pressure above the minimum. */
static float lw_titrate(float above, int flat_breath)
{
	u32 now = (u32)IV[IV_TIME];
	u32 w0 = (u32)IV[IV_W0], w2 = FW[FV_W2];
	u32 epoch = (now / EPOCH) & 0xF;
	u32 wait = (w0 >> 16) & 0x1F, clean = (w0 >> 21) & 7;
	u32 oa = (u32)fw_variable_get(VAR_OA_COUNT) & 0xF, hyp = (u32)fw_variable_get(VAR_HYP_COUNT) & 0xF;
	u32 flat, snore, snore_steps, busy, started, series, need, fast, arm, sfirst, events;
	float pmin = FV[FV_PMIN], range = FV[FV_PMAX] - pmin, room, oa_room;
	int dyn = fw_variable_get(VAR_APAP_TYPE) == 0;
	int q;

	if ((w2 & 0x00FF0000u) != W2_MAGIC || ((now - w0) & 0xFFF) > RESTART_GAP) {     /* first pass of a therapy */
		wait = 0; clean = 0;
		w0 = (w0 & ~0xFF00F000u) | (epoch << 12) | (oa << 24) | (hyp << 28);
		w2 = W2_MAGIC;
	}
	flat = w2 & 0x3F; snore = (w2 >> 6) & 0x3F; snore_steps = (w2 >> 12) & 3; busy = (w2 >> 14) & 1; started = (w2 >> 15) & 1;
	series = (w2 >> 24) & 1; need = (w2 >> 25) & 7; fast = (w2 >> 28) & 1; arm = (w2 >> 29) & 3; sfirst = w2 >> 31;
	if (((now ^ w0) & 0x100) && wait)                         /* every 2.56 s */
		wait--;
	room = range > 0.0f ? range : 0.0f;                       /* the pressure never passes the Max Pressure setting */
	oa_room = OA_LIMIT - pmin;
	if (oa_room > room)
		oa_room = room;
	if (above > room)
		above = room;
	q = quarter(above, range);
	if (!need)                                                /* first pass of a therapy */
		need = N_DOWN[q];

	/* strong events: obstructive apneas and hypopneas counted by the firmware since the last pass */
	events = ((oa - (w0 >> 24)) & 0xF) + ((hyp - (w0 >> 28)) & 0xF);
	while (events--) {
		if (started && !wait) {                           /* answered at once; the next one after the wait */
			above = step_up(above, T_STRONG[q], oa_room > above ? oa_room : above);
			wait = STRONG_WAIT;
			arm = 0;                                  /* it takes the place of a snore step on its way */
			q = quarter(above, range);
			if (!sfirst) {
				need = q == 3 ? 3 : 4;
				sfirst = 1;
			}
		} else if (!busy) {
			need = q == 3 ? 3 : 4;
		}
		busy = 1;
	}
	/* mild events */
	if (flat_breath && flat < 63)
		flat++;
	if (dyn && started && snore >= SNORE_BREATHS && snore_steps < 2 && !arm) {     /* dYn: six snoring breaths */
		arm = SNORE_DELAY;                                /* the step comes a breath later */
		snore = 0;
		snore_steps++;
	} else if (arm && ((now ^ w0) & 0x80) && --arm == 0) {    /* every 1.28 s */
		above = step_up(above, T_STRONG[q], room);
		wait = STRONG_WAIT;
		busy = 1;
		q = quarter(above, range);
		if (!sfirst) {
			need = q == 3 ? 3 : 4;
			sfirst = 1;
		}
	}
	/* end of an epoch */
	if (epoch != ((w0 >> 12) & 0xF)) {
		if (started) {
			/* the epoch is answered by the strongest thing it had, once */
			if (arm) {                                    /* the snore step did not come in time: moderate snoring */
				arm = 0;
				if (!busy) {
					busy = 1;
					need = N_DOWN[q] + PEN_MED;
					above = step_up(above, T_MED[q], room);
				}
			} else if (snore >= SNORE_BREATHS) {
				if (!busy) {
					if (!dyn)                                     /* Std: snoring answered here, once */
						above = step_up(above, T_STRONG[q], room);
					need = quarter(above, range) == 3 ? 3 : 4;
				}
				busy = 1;
			} else if (!busy && snore >= MED_SNORE) {                 /* moderate snoring: the medium step */
				busy = 1;
				need = N_DOWN[q] + PEN_MED;
				above = step_up(above, T_MED[q], room);
			} else if (!busy && flat >= N_FLAT[q]) {
				busy = 1;
				need = N_DOWN[q];
				above = step_up(above, T_MILD[dyn ? 0 : 1][q], room);
			}
			/* the decrease: the first step after the quiet epochs the last rise asked for; then one step every
			 * two quiet epochs when the previous step down started in the lower half of the pressure range and
			 * every quiet epoch when it started in the upper half */
			if (busy) {
				clean = 0;
				series = 0;
			} else if (++clean >= (series ? (fast ? 1u : 2u) : need)) {
				int qd = quarter(above, range);

				clean = 0;
				series = 1;
				fast = N_DOWN[qd] == 1;
				above -= T_DOWN[qd];
				if (above < 0.0f)
					above = 0.0f;
			}
		}
		flat = 0; snore = 0; snore_steps = 0; busy = 0; started = 1; sfirst = 0;
	}
	IV[IV_W0] = (int)((now & 0xFFF) | (epoch << 12) | (wait << 16) | (clean << 21) | (oa << 24) | (hyp << 28));
	FW[FV_W2] = W2_MAGIC | flat | (snore << 6) | (snore_steps << 12) | (busy << 14) | (started << 15) | (series << 24) |
		    (need << 25) | (fast << 28) | (arm << 29) | (sfirst << 31);
	return above;
}

void lw_flat_step(void *module)
{
	float before, after;

	if (!lw_active()) {
		fw_flat_step(module);
		return;
	}
	before = FV[FV_FLAT];
	fw_flat_step(module);
	after = FV[FV_FLAT];
	if (IV[IV_HOLD] != 0) {                  /* the factory code holds the pressure at the minimum: start again */
		FW[FV_W2] = 0;
		return;
	}
	FV[FV_FLAT] = lw_titrate(before, after > before);
}

__attribute__((section(".lwtail"))) void lw_snore_step(void *module)   /* in the second area since 2026-11-22: the first one ends where the PCV package begins */
{
	float before;
	u32 w2;

	if (!lw_active()) {
		fw_snore_step(module);
		return;
	}
	before = FV[FV_SNORE];
	fw_snore_step(module);
	w2 = FW[FV_W2];
	if (FV[FV_SNORE] > before && (w2 & 0x00FF0000u) == W2_MAGIC && ((w2 >> 6) & 0x3F) < 63)
		FW[FV_W2] = w2 + (1u << 6);      /* a snoring breath */
	FV[FV_SNORE] = 0.0f;
}

__attribute__((section(".lwtail"))) void lw_apnea_step(void *module)
{
	fw_apnea_step(module);
	if (lw_active())
		FV[FV_APNEA] = 0.0f;
}

/* ---------------------------------------------------------------------------------------------------------------
 * softPAP
 * ------------------------------------------------------------------------------------------------------------- */
/* breathing phase, fitted to the phase a prisma 20A records (22 recordings; agreement 97.9 % of the samples) */
#define FLOW_THRESHOLD  1.3f    /* L/min: no flow below this in both directions */
#define INSP_FLOW       7.0f    /* L/min: inspiration starts when the flow has stayed above this ... */
#define INSP_DWELL      15      /* ... for this many passes (0.15 s) */
#define EXP_FLOW        2.0f    /* L/min: expiration starts when the flow falls below this, before it crosses zero */
#define MIN_PHASE       30      /* 0.30 s */
#define NO_FLOW_TIMEOUT 68      /* x 4 passes = 2.72 s without flow: no breathing phase */
#define TE_INITIAL      250     /* 2.5 s */
#define TE_MIN          35
#define TE_MAX          400     /* the P28 model caps its expiration estimate at 400 steps */
#define DROP_RATE       (0.35f * HPA)   /* per pass, at the start of expiration */
#define HOLD            50              /* passes at the lowest pressure */
#define MIN_RETURN      16
#define SLEW            (0.66f * HPA)   /* largest change of the relief term in one pass */
#define RELIEF_FLOOR    4.0f            /* the pressure is never taken below this by the relief */
/* level 3, measured on a prisma 20A (97.9 h of APAP with softPAP 3; pressure sampled at 5 Hz) */
#define BOOST           (1.0f * HPA)    /* inspiratory increase, the same at every pressure */
#define BOOST_RATE      (0.05f * HPA)   /* its largest change per pass (reaches the level within 0.2 to 0.4 s) */
#define INSP_SHARE      0.3f            /* an inspiration is accepted with a flow above this share of the peak of the last wave
                                         * of inspiratory flow: the return of the relief pushes air in, and that is not a breath */
#define CEILING         21.0f           /* cmH2O: the raised pressure never passes the highest pressure of the mode + 1 */

enum { PH_UNKNOWN, PH_INSP, PH_EXP, PH_PAUSE };   /* PH_PAUSE: no flow after an expiration (its length is still learned) */

/* depth of the expiratory drop, P28 firmware: level 1 -1.0 / -1.3 / -1.6 hPa, level 2 -2.0 / -2.5 / -3.0 hPa for a
 * therapy pressure below 8, below 12 and from 12 hPa. Level 3 uses the level 2 depths. */
static inline __attribute__((always_inline)) float relief_depth(int level, float p)
{
	static const float depth[2][3] = { { 1.0f * HPA, 1.3f * HPA, 1.6f * HPA }, { 2.0f * HPA, 2.5f * HPA, 3.0f * HPA } };
	int band = p < 8.0f * HPA ? 0 : p < 12.0f * HPA ? 1 : 2;
	float d = depth[level >= 2][band];

	if (d > p - RELIEF_FLOOR)
		d = p - RELIEF_FLOOR;
	return d > 0.0f ? d : 0.0f;
}

/* level 3: size of the pressure increase during inspiration. As on the prisma 20A it is not limited by the Max
 * Pressure setting (there the inspiratory target runs 1 hPa above the therapy pressure up to the maximum); only
 * 21 cmH2O, 1 cmH2O above the highest pressure of the mode, limits it. */
static float boost_size(float p)
{
	float u = BOOST;
	float room = CEILING - p;

	if (u > room)
		u = room;
	return u > 0.0f ? u : 0.0f;
}

/* One pass. State in two scratch words:
 *   w1  bits 0-1 phase | 2-10 passes in the phase (in PH_PAUSE: since the expiration began) | 11-19 predicted
 *       expiration time | 20-26 time without flow, in units of 4 passes | 27-30 passes in a row with inspiratory
 *       flow | 31 set when the two words hold a state of this routine
 *   w3  bits 0-12 largest flow of the wave of inspiratory flow in course, 1/64 L/min | 13-25 the same of the last
 *       wave | 26 the wave in course has lasted INSP_DWELL passes above INSP_FLOW */
__attribute__((section(".lwpre"))) __attribute__((noinline)) static float lw_softpap(int level)
{
	u32 w1 = (u32)IV[IV_W1], w3 = FW[FV_W3];
	u32 phase = w1 & 3, t = (w1 >> 2) & 0x1FF, te = (w1 >> 11) & 0x1FF, noflow = (w1 >> 20) & 0x7F, dwell = (w1 >> 27) & 0xF;
	u32 xpk = w3 & 0x1FFF, qlast = (w3 >> 13) & 0x1FFF, xq = (w3 >> 26) & 1;
	float flow = FV[FV_FLOW], p = FV[FV_BASE], target = 0.0f, prev = FV[FV_RELIEF], d, up = SLEW, dn = SLEW;
	float q64 = flow * 64.0f;

	if (!(w1 >> 31) || te < TE_MIN || te > TE_MAX) {
		phase = PH_UNKNOWN; t = 0; te = TE_INITIAL; noflow = 0; dwell = 0;
		xpk = 0; qlast = 0; xq = 0;
	}
	if (t < 0x1FF)
		t++;
	if (flow <= INSP_FLOW)
		dwell = 0;
	else if (dwell < INSP_DWELL)
		dwell++;
	if (flow > FLOW_THRESHOLD) {                                  /* the wave of inspiratory flow in course */
		u32 q = q64 > 8191.0f ? 0x1FFF : (u32)q64;

		if (q > xpk)
			xpk = q;
	} else if (flow < -FLOW_THRESHOLD) {                          /* it is over */
		if (xq)
			qlast = xpk;
		xpk = 0; xq = 0;
	}
	if (dwell >= INSP_DWELL)
		xq = 1;
	if (flow > FLOW_THRESHOLD || flow < -FLOW_THRESHOLD)
		noflow = 0;
	else if (((u32)IV[IV_TIME] & 3) == 0 && noflow < 0x7F)
		noflow++;
	if (noflow >= NO_FLOW_TIMEOUT && phase != PH_PAUSE) {
		phase = phase == PH_EXP ? PH_PAUSE : PH_UNKNOWN;
	} else if (dwell >= INSP_DWELL && q64 > INSP_SHARE * (float)qlast && phase != PH_INSP && (phase != PH_EXP || t >= MIN_PHASE)) {
		if (phase >= PH_EXP) {                                    /* an expiration has ended: learn its length */
			int e = (int)te + ((int)t - (int)te) * 3 / 10;

			te = e < TE_MIN ? TE_MIN : e > TE_MAX ? TE_MAX : (u32)e;
		}
		phase = PH_INSP; t = 1;
	} else if (phase != PH_EXP && (phase != PH_INSP ? flow < -FLOW_THRESHOLD : (flow < EXP_FLOW && t >= MIN_PHASE))) {
		if (phase != PH_PAUSE)                    /* after a pause the expiration goes on: its clock is kept */
			t = 1;
		phase = PH_EXP;                           /* from no phase only with real expiratory flow */
	}
	if (phase == PH_EXP) {
		float depth = relief_depth(level, p);
		u32 tdrop = (u32)(depth / DROP_RATE) + 1;
		float r;

		if (t <= tdrop) {
			r = DROP_RATE * (float)t;
			if (r < -prev)                            /* level 3: the pressure was already on its way down */
				r = -prev;
			if (r > depth)
				r = depth;
		} else if (t <= tdrop + HOLD) {
			r = depth;
		} else {
			int span = (int)(te * 95 / 100) - (int)(tdrop + HOLD);
			float left;

			if (span < MIN_RETURN)
				span = MIN_RETURN;
			left = 1.0f - (float)(t - tdrop - HOLD) / (float)span;
			r = left > 0.0f ? depth * left : 0.0f;
		}
		target = -r;
	} else if (phase == PH_INSP && level >= 3) {
		/* the increase follows the breath: its size times the flow of the moment over the largest flow of this
		 * inspiration. No hold time: it rises with the inspiratory flow and goes as the flow goes. */
		float u = boost_size(p);

		if (flow > 0.0f && xpk) {
			target = u * q64 / (float)xpk;
			if (target > u)
				target = u;
		}
		up = dn = BOOST_RATE;
	}
	d = target - prev;
	if (d > up)
		d = up;
	if (d < -dn)
		d = -dn;
	IV[IV_W1] = (int)(0x80000000u | phase | (t << 2) | (te << 11) | (noflow << 20) | (dwell << 27));
	FW[FV_W3] = xpk | (qlast << 13) | (xq << 26);
	return prev + d;
}

void lw_epr_step(void *module)
{
	int level;
	float prev;

	if (!lw_active()) {
		fw_epr_step(module);
		return;
	}
	prev = FV[FV_RELIEF];
	((u8 *)module)[0x15] = 0;                /* factory EPR state: off */
	fw_epr_step(module);                     /* its "off" branch: relief term 0 */
	level = fw_variable_get(VAR_SOFTPAP_LVL) + 1;        /* option 0 is level 1 */
	if (!lw_softpap_on() || level < 1 || level > 3) {    /* Off, or held off while KPAP is in charge */
		IV[IV_W1] = 0;
		return;
	}
	FV[FV_RELIEF] = prev;
	FV[FV_RELIEF] = lw_softpap(level);
}

/* SD card record, pressure line. The record routine (0x080D06F8) asks for the therapy pressure (float 0x2D) with the
 * call at 0x080D0726; only that call comes here. In every case but one it is given that same variable. While the
 * inspiratory increase of softPAP 3 is acting (Mode APAP, softPAP On, level 3, inspiration recognised, relief term
 * above zero) it is given the pressure of the moment instead: therapy pressure + the increase of this pass. So the
 * line goes up only while the support is there, by as much as it is there, and is the therapy pressure the rest of
 * the time (the owner chose this over a line held 1 hPa up). The variable 0x2D itself is not touched: this is what
 * the card shows, nothing of the therapy reads it. */
void lw_card_pressure(float **out, int id)
{
	u32 w;

	fw_fvar_ptr(out, id);
	if (IV[IV_RUNMODE] != 2 || !lw_active())
		return;
	w = (u32)IV[IV_W1];
	if ((w >> 31) && (w & 3) == PH_INSP && FV[FV_RELIEF] > 0.0f && lw_softpap_on() &&
	    fw_variable_get(VAR_SOFTPAP_LVL) == 2) {
		FV[FV_CARD] = FV[FV_BASE] + FV[FV_RELIEF];
		*out = &FV[FV_CARD];
	}
}

/* Pass routine of the factory expiratory relief (EPR) module as the pointer at 0x080F886C calls it. lw_epr_step runs
 * first (the factory routine, in its "off" state in Mode APAP, then softPAP). The factory routine writes the
 * "expiratory pressure" (float variable 0x91) that the SD card record puts on its EprPress line; with its EPR off that
 * is the therapy pressure, so the card showed no difference with softPAP. While softPAP is following the breathing
 * the value is lowered to the lowest pressure softPAP reaches in a breath: therapy pressure - depth of the level.
 * Nothing reads that variable to control pressure (readers: 0x080D06F8 card record, 0x080BD9EC lowest pressure of
 * the breath, the summary object built at 0x080E2396). Kept in a section of its own, away from the rest of the
 * payload. */
__attribute__((section(".lwtail"))) void lw_epr_record(void *module)
{
	u32 w;
	int level;

	lw_epr_step(module);
	if (IV[IV_RUNMODE] != 2 || !lw_active())
		return;
	w = (u32)IV[IV_W1];
	level = fw_variable_get(VAR_SOFTPAP_LVL) + 1;
	if ((w >> 31) && ((w & 3) == PH_INSP || (w & 3) == PH_EXP) && level >= 1 && level <= 3 && lw_softpap_on()) {   /* not in a pause: there the pressure is the therapy pressure */
		float p = FV[FV_BASE], e = p - relief_depth(level, p);

		if (e < FV[FV_EXP])
			FV[FV_EXP] = e;
	}
}
