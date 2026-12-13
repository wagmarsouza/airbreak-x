/* "KPAP" (KairosPAP-style comfort layer) for the AirCurve 10 SX567-0401 ASV images built with airbreak-plus.
 * Source of the injected payload at 0x0803F400 (factory-erased flash in the upper part of the configuration block).
 * Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os, hard float).
 *
 * Entry points:
 *   kp_pressure_final  pointer at 0x080F93D0  was  0x080BC993 (the routine that forms the final pressure command, every
 *                                                  pass, in every therapy mode)
 *   kp_menu_hook       call at 0x08062414     was  bl <append of the Mask item in the clinical Settings list>
 *   kp_epr_step        pointer at 0x080F886C  was  0x080BC081 (pass routine of the factory expiratory relief module):
 *                                                  tells the SD card record how low the pressure goes in a breath,
 *                                                  and keeps the factory EPR idle while KPAP is in charge
 *   kp_hook_epr        call at 0x0806256E     was  bl <creation of the EPR row of the clinical Settings list>
 *
 * One comfort layer at a time, and the last setting wins (owner's rule, 2026-12-05 and 2026-12-08: "KPAP On forces
 * EPR Off, and the menu must show it" ; "turning EPR On puts KPAP at Off"). In a Mode in which the KPAP row is
 * offered:
 *   - setting KPAP On puts the EPR setting at Off: the EPR row shows Off the next time the list is refreshed, which
 *     is right after the KPAP row is stored;
 *   - setting EPR On puts the KPAP setting at Off, at the moment the EPR row is stored;
 *   - if both are found On without either row having been stored (settings that were already so when this package
 *     arrived), KPAP stays and EPR goes to Off; until the list is next shown the factory EPR gives nothing.
 *
 * The comfort layer follows the study package "KPAP_reconstrucao_modular_v2": pressure target = base pressure -
 * relief, the relief being built from two drops during inspiration and given back before the end of expiration.
 * The sizes of the drops come from that study. Since 2026-11-29 the SHAPE no longer does: the study times every
 * piece (ramps in seconds, a predicted expiration time learned from the breaths before), and in closed loop the
 * return of the pressure was taken for a new inspiration, so the layer cycled by itself. Now every piece follows the
 * flow and the volume of the breath in course, with no clock and no prediction (see kp_step()).
 *
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and common_code.h and from this project's own decode.
 */
typedef unsigned int u32;

extern void fw_pressure_final(void *module);         /* 0x080BC992 pressure_limit_max_difference */
extern void fw_epr_step(void *module);               /* 0x080BC080 pass routine of the factory EPR module */
extern int fw_variable_get(int var_id);              /* 0x08066FC6 variable_get_by_id */
extern void fw_variable_set(int var_id, int value);  /* 0x08066E7E variable_set_by_id */
extern int fw_item_update_visible(void *item);       /* 0x0806E4C8 entry 12 of the row classes */
extern int fw_set_commit(void *set);                 /* 0x08065880 entry 3 of the option set of a row with a page: stores the option chosen */
extern void **kp_chain_epr_row(int var_id, int arg); /* previous target of the hooked call that creates the EPR row */
extern const volatile unsigned char kp_registry[8];  /* this package's record in the menu registry (not word aligned):
                                                         bytes 4 to 7 = the Modes in which the KPAP row is offered, one bit
                                                         each; a later package that brings KPAP to more Modes widens it */
extern void fw_add_item(void *list, void *item);     /* 0x08064E8C scrollbar_add_item */
extern void *fw_text_or_float(int var_id, int arg);  /* 0x08065D54 item bound to a g[8] option variable */
extern void kp_chain(void *list, void *item);        /* previous target of the hooked Mask call */
extern int fw_ivars[];                               /* 0x2000E750 therapy integer variables; the floats start 0x7E words above */

#define IV (fw_ivars)
#define FV ((float *)(fw_ivars + 0x7E))
#define FW ((u32 *)(fw_ivars + 0x7E))

#define KPAP_VAR 0x023D   /* reclaimed reminder variable RXM: 0 = Off, 1 = On */
#define MOP_VAR  0x020D   /* Mode setting: 0 = CPAP, 1 = AutoSet, 2 = APAP, ... 11 = AutoSet for Her */
#define EPR_VAR  0x0232   /* EPR setting: 0 = Off */

/* therapy variables read */
#define IV_TIME      0x00   /* pass counter of the therapy loop, 10 ms per count */
#define IV_MODE      0x6F   /* running mode: 1 = CPAP, 2 = AutoSet / APAP / AutoSet for Her */
#define FV_FLOW      0x25   /* patient flow, leak removed, L/min, positive = inspiration */
#define FV_BASE      0x2D   /* therapy pressure after the ramp, cmH2O */
#define FV_COMMAND   0x2A   /* final pressure command, cmH2O (written by fw_pressure_final) */
#define FV_EXP       0x91   /* expiratory pressure as the factory EPR routine reports it: the SD card record reads it */
/* scratch words: no firmware code reads them; the Ramp Auto patch uses the same three, only in modes 4, 5, 6 and 9 */
#define IV_W0        0x08
#define IV_W1        0x41
#define FV_W2        0x21
#define FV_W3        0xAD   /* a working word of the iVAPS servo, which does not run in the running modes 1 and 2 */

/* constants of the reference model (comfort_flow_model.py, class Kpap). Since 2026-11-29 NOTHING here is a time:
 * the layer reads the flow of the moment and the volume of the breath in course (the volume is the flow added up
 * pass by pass). The only limit "per pass" is how far the pressure command may move from one pass to the next. */
#define FLOOR_CM        5.0f    /* no relief below this pressure (published) */
#define MAX_RELIEF_CM   5.0f
#define FLOW_DEAD       1.3f    /* L/min: below this, either way, the flow does not count for the volumes that confirm a phase */
#define V_ON            17.5f   /* ml breathed in without interruption: inspiration */
#define V_OFF           15.0f   /* ml breathed out without interruption: expiration */
#define V_MIN           50.0f   /* ml breathed in before an expiration is accepted */
#define VT_MIN          100.0f  /* ml: smallest inspired volume used as the reference of the expiration */
#define V_FIRST         60.0f   /* ml: the first drop is complete when this much has been breathed in */
#define V_SECOND        100.0f  /* ml breathed in after the peak of the flow: the second drop is complete */
#define PEAK_FRACTION   0.85f   /* the peak is recognised when the flow has fallen to this fraction of the largest flow */
#define X_HOLD          0.60f   /* the relief is kept until this share of the inspired volume has been breathed out ... */
#define X_BACK          0.95f   /* ... and is given back, in a straight line with the volume, until this share */
#define SLEW            0.66f   /* cmH2O: largest change of the relief in one pass */
#define RESTART_GAP     50      /* passes without a call after which the state starts again (a therapy that stopped) */

enum { PH_UNKNOWN, PH_INSP, PH_EXP };

/* The two drops for a base pressure: 6 -> 1 + 0, 7 -> 1 + 1, 8 -> 2 + 1, 9 -> 2 + 2, 10 and above -> 2 + 3 cmH2O,
 * linear in between, none at 5 and below, and never more than min(5, base - 5) in total. */
static void two_drops(float base, float *first, float *second)
{
	static const unsigned char table[2][6] = { { 0, 1, 1, 2, 2, 2 }, { 0, 0, 1, 1, 2, 3 } };
	float a = 0.0f, b = 0.0f, budget;

	if (base > FLOOR_CM) {
		float x = base - FLOOR_CM;

		if (x >= 5.0f) {
			a = 2.0f;
			b = 3.0f;
		} else {
			int k = (int)x;
			float frac = x - (float)k;

			a = (float)table[0][k] + (float)(table[0][k + 1] - table[0][k]) * frac;
			b = (float)table[1][k] + (float)(table[1][k + 1] - table[1][k]) * frac;
		}
		budget = base - FLOOR_CM;
		if (budget > MAX_RELIEF_CM)
			budget = MAX_RELIEF_CM;
		if (a > budget)
			a = budget;
		if (b > budget - a)
			b = budget - a;
	}
	*first = a;
	*second = b;
}

static u32 pack(float x, float scale, u32 max)
{
	float v = x * scale + 0.5f;

	return v <= 0.0f ? 0 : v >= (float)max ? max : (u32)v;
}

/* One pass of the breath tracker and of the comfort layer. Returns the relief in cmH2O for this pass.
 *   inspiration   first drop  = a x min(1, volume breathed in / V_FIRST)
 *                 second drop = b x min(1, volume breathed in after the peak of the flow / V_SECOND)
 *   expiration    the relief the inspiration ended with is kept until X_HOLD of the inspired volume is out and
 *                 given back with the volume until X_BACK: the full pressure is back when the air that came in
 *                 has gone out, however long that takes
 * State, packed in four scratch words:
 *   w0  bits 0-10 last pass seen | 11-12 phase | 13 peak of the flow seen | 14-21 volume breathed in without
 *       interruption, 1/8 ml | 22-29 the same breathed out
 *   w1  bits 0-15 volume of the phase in course, 1/16 ml | 16-31 inspired volume of the breath, 1/16 ml
 *   w2  bits 0-12 largest flow of the inspiration, 1/64 L/min | 13-28 volume breathed in when the peak was seen, 1/16 ml
 *   w3  bits 0-15 relief at the start of the expiration, 1/4096 cmH2O | 16-31 relief of the last pass, 1/4096 cmH2O */
static float kp_step(u32 now, float flow, float base)
{
	u32 w0 = (u32)IV[IV_W0], w1 = (u32)IV[IV_W1], w2 = FW[FV_W2], w3 = FW[FV_W3];
	u32 dt = (now - w0) & 0x7FF;
	u32 phase = (w0 >> 11) & 3, peak = (w0 >> 13) & 1;
	float cpos = (float)((w0 >> 14) & 0xFF) * 0.125f, cneg = (float)((w0 >> 22) & 0xFF) * 0.125f;
	float acc = (float)(w1 & 0xFFFF) * 0.0625f, vt = (float)(w1 >> 16) * 0.0625f;
	float qpk = (float)(w2 & 0x1FFF) * (1.0f / 64.0f), vpk = (float)((w2 >> 13) & 0xFFFF) * 0.0625f;
	float top = (float)(w3 & 0xFFFF) * (1.0f / 4096.0f), prev = (float)(w3 >> 16) * (1.0f / 4096.0f);
	float a, b, dv, x, target = 0.0f, d;

	if (dt > RESTART_GAP || phase > PH_EXP) {              /* long gap, or the words do not hold a state of this layer */
		phase = PH_UNKNOWN; peak = 0;
		cpos = 0.0f; cneg = 0.0f; acc = 0.0f; vt = 0.0f; qpk = 0.0f; vpk = 0.0f; top = 0.0f; prev = 0.0f;
	}
	two_drops(base, &a, &b);
	if (!(flow == flow)) {                                 /* not a number: no usable signal */
		phase = PH_UNKNOWN;
		flow = 0.0f;
	}
	dv = flow * (1.0f / 6.0f);                             /* ml in this pass */
	if (flow > FLOW_DEAD) {
		cpos += dv; cneg = 0.0f;
	} else if (flow < -FLOW_DEAD) {
		cneg -= dv; cpos = 0.0f;
	}
	if (phase == PH_INSP && flow > 0.0f)
		acc += dv;
	else if (phase == PH_EXP && flow < 0.0f)
		acc -= dv;
	if (phase != PH_INSP && cpos >= V_ON) {
		phase = PH_INSP; acc = cpos; qpk = flow; peak = 0;
	} else if (phase == PH_INSP && cneg >= V_OFF && acc >= V_MIN) {
		phase = PH_EXP; vt = acc; acc = cneg; top = prev;
	} else if (phase == PH_UNKNOWN && cneg >= V_OFF) {
		phase = PH_EXP; vt = 0.0f; acc = 0.0f; top = 0.0f;
	}
	if (phase == PH_INSP) {
		if (flow > qpk)
			qpk = flow;
		if (!peak && acc >= V_FIRST && flow > 0.0f && flow <= PEAK_FRACTION * qpk) {
			peak = 1; vpk = acc;
		}
		x = acc * (1.0f / V_FIRST);
		target = a * (x < 1.0f ? x : 1.0f);
		if (peak) {
			x = (acc - vpk) * (1.0f / V_SECOND);
			target += b * (x < 1.0f ? x : 1.0f);
		}
	} else if (phase == PH_EXP && vt > 0.0f) {
		x = acc / (vt > VT_MIN ? vt : VT_MIN);
		target = x <= X_HOLD ? top : x < X_BACK ? top * (X_BACK - x) * (1.0f / (X_BACK - X_HOLD)) : 0.0f;
	}
	if (target > a + b)
		target = a + b;
	d = target - prev;
	if (d > SLEW)
		d = SLEW;
	if (d < -SLEW)
		d = -SLEW;
	prev += d;
	if (prev < 0.0f)
		prev = 0.0f;
	if (prev > a + b)
		prev = a + b;

	IV[IV_W0] = (int)((now & 0x7FF) | (phase << 11) | (peak << 13) | (pack(cpos, 8.0f, 0xFF) << 14) | (pack(cneg, 8.0f, 0xFF) << 22));
	IV[IV_W1] = (int)(pack(acc, 16.0f, 0xFFFF) | (pack(vt, 16.0f, 0xFFFF) << 16));
	FW[FV_W2] = pack(qpk, 64.0f, 0x1FFF) | (pack(vpk, 16.0f, 0xFFFF) << 13);
	FW[FV_W3] = pack(top, 4096.0f, 0xFFFF) | (pack(prev, 4096.0f, 0xFFFF) << 16);
	return prev;
}

/* Method of the module that forms the final pressure command. The factory routine runs first and unchanged; the
 * relief is taken from its result only in the running modes 1 and 2, with the setting On and the Mode setting CPAP or
 * AutoSet. The result never goes below 5 cmH2O (or below the factory command when that is lower) and never above the
 * factory command. In every other case the command is the factory one and nothing else is written. */
void kp_pressure_final(void *module)
{
	u32 mode;

	fw_pressure_final(module);
	mode = (u32)IV[IV_MODE];
	if (mode - 1 > 1)
		return;
	if (fw_variable_get(KPAP_VAR) != 1)
		return;
	if ((u32)fw_variable_get(MOP_VAR) > 1)
		return;
	{
		float relief = kp_step((u32)IV[IV_TIME], FV[FV_FLOW], FV[FV_BASE]);
		float command = FV[FV_COMMAND];

		if (relief > 0.0f && command > FLOOR_CM) {
			command -= relief;
			if (command < FLOOR_CM)
				command = FLOOR_CM;
			FV[FV_COMMAND] = command;
		}
	}
}

/* Clinical Settings list builder, at the call that appends the Mask item (r0 = list, r1 = that item).
 * Appends the KPAP item, then lets the previous target of the call do what it did (append Mask and what follows). */
void kp_menu_hook(void *list, void *mask_item)
{
	void *item = fw_text_or_float(KPAP_VAR, 0);

	if (item)
		fw_add_item(list, item);
	kp_chain(list, mask_item);
}

/* ---------------------------------------------------------------------------------------------------------------
 * KPAP On holds EPR at Off
 * ------------------------------------------------------------------------------------------------------------- */
#define MENU  __attribute__((section(".kpmenu")))
#define MENUD __attribute__((section(".kpmenud")))

/* KPAP is in charge: its setting is On and the Mode in use is one in which its row is offered. */
MENU __attribute__((noinline)) int kp_in_charge(void)
{
	u32 mop = (u32)fw_variable_get(MOP_VAR);
	u32 modes = (u32)kp_registry[4] | ((u32)kp_registry[5] << 8);

	return mop < 16 && ((modes >> mop) & 1) && fw_variable_get(KPAP_VAR) == 1;
}

/* Entry 12 of the EPR row (called for every row each time the list is refreshed; the factory routine sets the
 * "visible" bit of the row from its variable and tells whether it changed). If KPAP is in charge and the EPR setting
 * is not Off, EPR is put at Off here, with the routine the menu itself stores a setting with: the row shows Off, and
 * the EPR Type and EPR Level rows, which come after this one, hide as they do whenever EPR is Off. This is what acts
 * when the KPAP row has just been stored On (the list is refreshed right after), and when both were On already. It
 * never acts after the EPR row is stored On: by then kp_epr_stored() has put KPAP at Off. */
MENU static int kp_epr_update_visible(void *item)
{
	if (kp_in_charge() && fw_variable_get(EPR_VAR) != 0)
		fw_variable_set(EPR_VAR, 0);
	return fw_item_update_visible(item);
}

/* The EPR row has just been stored. If it was stored On while KPAP is in charge, the KPAP setting goes to Off: the
 * last setting wins. The EPR row is not locked in any way. */
MENU static void kp_epr_stored(void)
{
	if (fw_variable_get(EPR_VAR) != 0 && kp_in_charge())
		fw_variable_set(KPAP_VAR, 0);
}

/* EPR row edited in place: entry 29 stores the value being edited (the factory routine is these two lines). */
MENU static void kp_epr_store(void *item)
{
	fw_variable_set(*(short *)((unsigned char *)item + 0x0A), *(int *)((unsigned char *)item + 0x18));
	kp_epr_stored();
}

/* EPR row edited on a page of its own: the option chosen on the page is stored by entry 3 of the option set of the
 * row (the same place the Mode row is taken at by the packages that add a Mode). */
MENU static int kp_epr_commit(void *set)
{
	int r = fw_set_commit(set);

	kp_epr_stored();
	return r;
}

/* The EPR row is an object of one of two factory classes, chosen by the firmware when the list is built (edited in
 * place, table 0x080F2BB8, or edited on a page of its own, table 0x080F3714 with an option set of table 0x080F567C).
 * These are copies of the factory tables with the entries named replaced. Every word that is 0 here is filled by
 * the build from the table of the input image. */
#define ROW_TABLE_WORDS  33                       /* two header words and 31 entries */
#define SET_TABLE_WORDS  16                       /* two header words, 13 entries and a closing word */
#define FW_ROW_INPLACE   ((void *)0x080F2BB8)
#define FW_ROW_PAGE      ((void *)0x080F3714)
#define FW_SET           ((void *)0x080F567C)

MENUD const void *const kp_epr_inplace[ROW_TABLE_WORDS] = {
	[2 + 12] = (void *)kp_epr_update_visible, [2 + 29] = (void *)kp_epr_store,
};
MENUD const void *const kp_epr_page[ROW_TABLE_WORDS] = {
	[2 + 12] = (void *)kp_epr_update_visible,
};
MENUD const void *const kp_epr_set[SET_TABLE_WORDS] = {
	[2 + 3] = (void *)kp_epr_commit,
};

/* 0x0806256E: the call that creates the EPR row. The row is created as before and gets the table above that
 * matches its class (and, with a page, its option set gets the table above); a row of any other class, or a page
 * whose option set is not of the factory class, is left as it is. */
MENU void **kp_hook_epr(int var_id, int arg)
{
	void **item = kp_chain_epr_row(var_id, arg);

	if (item) {
		if (item[0] == FW_ROW_INPLACE) {
			item[0] = (void *)(kp_epr_inplace + 2);
		} else if (item[0] == FW_ROW_PAGE) {
			void **page = (void **)item[5];
			void **set = page ? (void **)page[3] : 0;

			if (set && set[0] == FW_SET) {
				set[0] = (void *)(kp_epr_set + 2);
				item[0] = (void *)(kp_epr_page + 2);
			}
		}
	}
	return item;
}

/* Pass routine of the factory expiratory relief (EPR) module, every pass of 10 ms. The factory routine runs first and
 * unchanged; it writes the "expiratory pressure" (float variable 0x91) that the SD card record puts on its EprPress
 * line: the lowered target while EPR acts, the therapy pressure otherwise. While KPAP is following the breathing
 * (setting On, Mode CPAP or AutoSet, a phase of the breath known, the state not older than RESTART_GAP passes) that
 * value is lowered ON EVERY PASS by the largest relief KPAP gives at this pressure, min(5, pressure - 5), never below
 * 5 cmH2O: the card draws one continuous line at the lowest pressure of the breath. (From 2026-11-29 to 2026-12-05
 * it was lowered only on the passes with relief above zero; the card samples the value every 2 s, so the line jumped
 * between the two values from one sample to the next.) Nothing reads that
 * variable to control pressure (readers: 0x080D06F8 card record, 0x080BD9EC lowest pressure of the breath, the
 * summary object built at 0x080E2396). Kept in a section of its own, after everything else of the payload. */
__attribute__((section(".kptail"))) void kp_epr_step(void *module)
{
	u32 w0;

	/* One comfort layer at a time: while KPAP is in charge the factory EPR is kept idle. Byte 0x15 of its module is
	 * its state: 0 off, 1 acting, 2 leaving. The factory routine that prepares the module (0x080BC370) sets it to 1
	 * when the EPR settings ask for relief. Put back to 0 before every pass, the factory pass routine takes its "off"
	 * branch: relief term 0, expiratory pressure = therapy pressure (the APAP Lowenstein package holds the factory
	 * EPR off in Mode APAP the same way). This is what keeps the two from adding up on a device whose EPR setting
	 * was already On when KPAP took charge, until the Settings list is next shown and stores EPR = Off. (After the
	 * EPR row is stored On, KPAP is Off and is not in charge: EPR acts as the factory made it.) */
	if ((u32)IV[IV_MODE] - 1 <= 1 && kp_in_charge())
		((unsigned char *)module)[0x15] = 0;
	fw_epr_step(module);
	w0 = (u32)IV[IV_W0];

	if ((u32)IV[IV_MODE] - 1 <= 1 && ((w0 >> 11) & 3) - 1 <= 1 && (((u32)IV[IV_TIME] - w0) & 0x7FF) <= RESTART_GAP &&
	    fw_variable_get(KPAP_VAR) == 1 && (u32)fw_variable_get(MOP_VAR) <= 1) {
		float d = FV[FV_BASE] - FLOOR_CM, e = FV[FV_EXP];

		if (d > 0.0f) {
			if (d > MAX_RELIEF_CM)
				d = MAX_RELIEF_CM;
			e -= d;
			if (e < FLOOR_CM)
				e = FLOOR_CM;
			if (e < FV[FV_EXP])
				FV[FV_EXP] = e;
		}
	}
}
