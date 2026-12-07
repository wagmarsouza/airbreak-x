/* "Mode PCV" for the AirCurve 10 SX567-0401 ASV images built with airbreak-plus.
 * Source of the injected payload at 0x0803EA10. Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os).
 *
 * Pressure-Controlled Ventilation after the AirBreak project (osresearch/airbreak, breath.c, 2020): the machine
 * alternates between a high and a low pressure at a set rate, with the pressure change smoothed. This patch adds
 * what that project listed as planned: closed-loop control of the volume, with a backup respiratory rate.
 *
 * Entry points:
 *   pcv_hook_mode   0x08062058  creation of the Mode row  -> the same row, with a 13th option "PCV" on its page
 *   pcv_hook_rise   0x080623DE  append of the Rise Time row -> the same row, hidden in PCV
 *   pcv_hook_mask   0x08062414  append of the Mask row    -> row "Target Vt" first, then the previous target
 *   pcv_wave_step   0x080F9778  was 0x080B03A5: step of the module that makes the two-level pressure wave (the
 *                               modes S, ST, T and PAC)
 *
 * PCV is its own entry of the Mode page. Inside the machine it is Mode PAC plus a stored flag: choosing "PCV"
 * stores Mode = PAC and the flag = 1; choosing any other mode stores the flag = 0. The firmware therefore
 * never sees a Mode value it does not know. In every other case each routine here only calls the factory
 * routine it replaced.
 *
 * Therapy. The factory step runs first, so that its own state stays current; then the pressure it commanded is
 * replaced: the low pressure is the EPAP setting, the high pressure the IPAP setting, the time at the high
 * pressure the Ti setting and the breath period the one of the Resp. Rate setting. As in breath.c the target
 * jumps between the two pressures and the command follows it through a first-order filter (same 70 ms time
 * constant as the 3 : 1 filter of the original at its 50 Hz).
 *
 * Volume. With "Target Vt" above 0 the high pressure is no longer fixed: it is EPAP + 2 cmH2O + the output of
 * the factory iVAPS servo, with IPAP as its ceiling. The servo (0x080ABB4C) and the factory ventilation
 * estimator (0x080A41C0) are called from here on their own objects; the estimator is given a dead space of 0,
 * so that it measures total instead of alveolar ventilation, and the target is Target Vt x the actual
 * respiratory rate. The patient can start a breath (flow above the Trigger setting) and the set rate is then
 * the backup rate.
 *
 * Firmware addresses come from airbreak's stubs (s10_0401_stubs.S, common_code.h) and from this project's decode.
 */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

extern void *fw_malloc(u32 size);                                  /* 0x08063D5C */
extern void fw_add_item(void *list, void *item);                   /* 0x08064E8C scrollbar_add_item */
extern void fw_inplace_ctor(void *item, int var_id, int units);    /* 0x0806645C option / numeric item edited in place */
extern void **fw_option_row(int var_id, int flag);                 /* 0x08065D54 creates the row of an option variable */
extern int fw_page_row_text(void *item, char *buf, int size);      /* 0x0806E736 entry 25 of a row with a page */
extern void fw_option_load(void *accessor);                        /* 0x0806A4E6 option shown <- stored value */
extern int fw_option_commit(void *accessor, int a, int b, int c);  /* 0x0806AE3A stored value <- option shown */
extern int fw_item_update_visible(void *item);                     /* 0x0806E4C8 entry 12 of a variable row */
extern int fw_rise_update_visible(void *item);                     /* 0x08066376 entry 12 of the Rise Time row */
extern void fw_item_set_flag(void *item, int mask, int on);        /* 0x0806E4B2 */
extern int fw_item_text(void *item, char *buf, int size);          /* 0x08066500 entry 25: text of the value */
extern int fw_variable_get(int var_id);                            /* 0x08066FC6 */
extern void fw_variable_set(int var_id, int value);                /* 0x08066E7E */
extern const char *fw_string(const short *id);                     /* 0x0806D09E text of a string id in the language in use
                                                                       (0x0806D0CA, right after it, always gives the English text) */
extern void fw_wave_step(void *module);                            /* 0x080B03A4 */
extern void fw_vent_step(void *estimator);                         /* 0x080A41C0 */
extern void fw_servo_step(void *servo);                            /* 0x080ABB4C */
extern void fw_filter_init(void *filter, float value);             /* 0x080BF1A0 */
extern void fw_filter170_init(void *filter, float value);          /* 0x080BDC42 */
extern void pcv_chain_mask(void *list, void *item);                /* previous target of the call at 0x08062414 */
extern int fw_ivars[];                                             /* 0x2000E750 */
extern u8 fw_vent_obj[];                                           /* 0x200130C0 ventilation estimator (table 0x080F91E4) */
extern u8 fw_servo_obj[];                                          /* 0x20017804 iVAPS servo (table 0x080F9688) */

#define IV fw_ivars
#define FV ((float *)(fw_ivars + 0x7E))                             /* 0x2000E948 */

/* settings */
#define VAR_MODE      0x020D
#define MODE_PAC      10
#define MODE_PCV      12       /* the 13th option of the Mode page; never stored */
#define VAR_PCV       0x01F5   /* RDW, reclaimed: the flag, 0 or 1; it has no row */
#define VAR_TARGET_VT 0x01F4   /* RDH, reclaimed: 0 Off, else ml */
#define STR_OFF       318
#define STR_ML        152
#define STR_MODE_PCV  (STR_MODE_BASE + MODE_PCV)   /* text of option 12, "PCV"; STR_MODE_BASE comes from the build */

/* therapy variables */
#define IV_TIME     0x00   /* therapy clock, 10 ms */
#define IV_PERIOD   0x02   /* breath period of the Resp. Rate setting, 10 ms */
#define IV_TI       0x05   /* Ti setting, 10 ms */
#define FV_TRIGGER  0x07   /* Trigger setting: flow in L/min */
#define FV_IPAP     0x0E   /* IPAP setting */
#define FV_EPAP     0x0F   /* EPAP setting */
#define FV_TARGET   0x18   /* iVAPS: target ventilation, L/min */
#define FV_PS_MAX   0x1B   /* iVAPS: highest pressure support */
#define FV_PS_MIN   0x1C   /* iVAPS: lowest pressure support */
#define FV_FLOW     0x25   /* patient flow, leak compensated, L/min */
#define FV_CMD_EPAP 0x28   /* commanded low pressure */
#define FV_CMD_PS   0x29   /* commanded pressure above it */
#define FV_SERVO    0xAC   /* iVAPS servo output: support above the lowest */
#define FV_VENT_TOT 0xAF
#define FV_VENT_FAST 0xB1
#define FV_VENT_SLOW 0xB2
#define FV_VENT_REF 0xB3
#define FV_ERR_SLOW 0xB4
#define FV_ERR_FAST 0xB5
#define FV_ERR_MEAN 0xB6
/* working words of the iVAPS rate module, which runs in Mode iVAPS only: free while the wave module of the
 * two-level modes runs */
#define IV_STATE    0x64   /* 0x9CB50000 | bit 1 volume loop started | bit 0 at the high pressure */
#define IV_CHANGE   0x65   /* clock at the last change of pressure */
#define IV_PS       0x66   /* filtered pressure above EPAP (a float) */
#define IV_AVG      0x67   /* running mean of the breath period, 10 ms */

#define MAGIC       0x9CB50000u
#define STALE       3000    /* 30 s without a pass: start again */
#define MIN_EXP     60      /* 0.6 s at the low pressure before the patient can start a breath */
#define PS_FLOOR    2.0f    /* cmH2O: lowest pressure above EPAP of the volume loop */
#define SMOOTH      0.866f  /* per pass: 70 ms time constant (breath.c: 3 : 1 every 20 ms) */

/* the two factory objects: only the fields this code writes */
#define VENT_F(off)  (*(float *)(fw_vent_obj + (off)))
#define VENT_I(off)  (*(int *)(fw_vent_obj + (off)))
#define SERVO_F(off) (*(float *)(fw_servo_obj + (off)))

static int pcv_on(void)
{
	return fw_variable_get(VAR_PCV) == 1 && fw_variable_get(VAR_MODE) == MODE_PAC;
}

/* ---------------------------------------------------------------------------------------------------------------
 * Menu
 * ------------------------------------------------------------------------------------------------------------- */
#define ITEM_VAR(item)   (*(short *)((u8 *)(item) + 0x0A))
#define ITEM_VALUE(item) (*(int *)((u8 *)(item) + 0x18))

/* entry 25 of the Target Vt row: Off for 0 and the volume followed by the unit otherwise (the row is built
 * without the factory unit, which would also follow "Off"). */
static int pcv_text(void *item, char *buf, int size)
{
	int r = fw_item_text(item, buf, size);
	int v = ITEM_VALUE(item);
	short id;
	const char *s;
	int n = 0;

	if (v == 0) {
		id = STR_OFF;
	} else {
		id = STR_ML;
		while (n < size - 1 && buf[n])
			n++;
	}
	s = fw_string(&id);
	for (; n < size - 1 && *s; n++)
		buf[n] = *s++;
	buf[n] = 0;
	return r;
}

/* entry 12 of the Target Vt row: runs for every row when the list is refreshed. The row is shown only while
 * PCV is on. A flag left set while Mode is no longer PAC (Mode changed by something other than the Mode page)
 * is cleared here. */
static int pcv_update_visible(void *item)
{
	u8 *flags = (u8 *)item + 0x10;
	int before = (*flags >> 4) & 1;

	if (fw_variable_get(VAR_PCV) != 0 && fw_variable_get(VAR_MODE) != MODE_PAC)
		fw_variable_set(VAR_PCV, 0);
	fw_item_update_visible(item);
	if (!pcv_on())
		fw_item_set_flag(item, 0x10, 0);
	return ((*flags >> 4) & 1) != before;
}

/* Method table of the Target Vt row: the factory table 0x080F2BB8 (two header words, 31 entries) with the
 * entries 12 and 25 replaced. The build compares the other words with the image. */
const void *const pcv_vtable[2 + 31] = {
	0, 0,
	0, 0, (void *)0x0806D389, (void *)0x0806D437, (void *)0x0806E605, (void *)0x0806D381, (void *)0x080662F5, 0, 0,
	(void *)0x08066301, (void *)0x0806D387, (void *)0x0806E4C3, (void *)pcv_update_visible, (void *)0x0806E501,
	(void *)0x0806E50B, (void *)0x0806D5C7, (void *)0x0806629D, (void *)0x0806D543, (void *)0x080662BB,
	(void *)0x080662D9, (void *)0x0806E5C3, (void *)0x08066499, (void *)0x0806E585, (void *)0x0806E621,
	(void *)0x0806E689, (void *)pcv_text, (void *)0x0806E75D, (void *)0x0806632D, (void *)0x08066489,
	(void *)0x080664AB, (void *)0x080664B7,
};

/* 0x08062414: the Mask row is about to be appended. */
void pcv_hook_mask(void *list, void *mask_item)
{
	void **item = (void **)fw_malloc(0x1C);

	if (item) {
		fw_inplace_ctor(item, VAR_TARGET_VT, 0);
		item[0] = (void *)(pcv_vtable + 2);
		fw_add_item(list, item);
	}
	pcv_chain_mask(list, mask_item);
}

/* The Mode row. A row with a page has an "option set" object (0x2C bytes; its accessor of the variable is at
 * offset 4, and the accessor keeps the option being shown in the byte at offset 0x15). The page reads and writes
 * the variable only through the method table of that object: entry 2 loads the stored value, entry 3 stores
 * the chosen one. The Mode row gets a copy of that table with those two entries replaced. */
#define ACC(set)     ((u8 *)(set) + 4)
#define ACC_CUR(set) (ACC(set)[0x15])

/* entry 2: load. The stored pair (Mode = PAC, flag = 1) is shown as option 12. */
static void pcv_set_load(void *set)
{
	fw_option_load(ACC(set));
	if (ACC_CUR(set) == MODE_PCV) {                        /* 12 must never be stored: put it right */
		fw_variable_set(VAR_MODE, MODE_PAC);
		fw_variable_set(VAR_PCV, 1);
	} else if (ACC_CUR(set) == MODE_PAC && fw_variable_get(VAR_PCV) == 1) {
		ACC_CUR(set) = MODE_PCV;
	}
}

/* entry 3: store. Option 12 is stored as Mode = PAC with the flag; any other option clears the flag. */
static int pcv_set_commit(void *set)
{
	int r;

	if (ACC_CUR(set) == MODE_PCV) {
		ACC_CUR(set) = MODE_PAC;
		r = fw_option_commit(ACC(set), 0, 1, 1);
		fw_variable_set(VAR_PCV, 1);
		ACC_CUR(set) = MODE_PCV;
		return r;
	}
	r = fw_option_commit(ACC(set), 0, 1, 1);
	if (fw_variable_get(VAR_PCV) != 0)
		fw_variable_set(VAR_PCV, 0);
	return r;
}

/* The factory table of the option set, 0x080F567C (two header words, 13 entries and a closing word), with the
 * entries 2 and 3 replaced. */
const void *const pcv_set_vtable[2 + 14] = {
	0, 0,
	(void *)0x0806586F, (void *)0x08065875, (void *)pcv_set_load, (void *)pcv_set_commit, (void *)0x0806588D,
	(void *)0x08065893, (void *)0x08065899, (void *)0x0806589F, (void *)0x080658A5, (void *)0x080658AD,
	(void *)0x080658B3, (void *)0x080658B7, (void *)0x080658BB, 0,
};

/* entry 25 of the Mode row: the text of the value in the list. The factory reads the variable (PAC); with PCV
 * on, the text of option 12 is shown instead. */
static int pcv_mode_text(void *item, char *buf, int size)
{
	int r = fw_page_row_text(item, buf, size);

	if (pcv_on()) {
		short id = STR_MODE_PCV;
		const char *s = fw_string(&id);
		int n;

		for (n = 0; n < size - 1 && *s; n++)
			buf[n] = *s++;
		buf[n] = 0;
	}
	return r;
}

/* The factory table of a row with a page, 0x080F3714 (two header words, 31 entries), with entry 25 replaced. */
const void *const pcv_mode_vtable[2 + 31] = {
	0, 0,
	0, 0, (void *)0x0806D389, (void *)0x0806D437, (void *)0x0806E605, (void *)0x0806D381, (void *)0x0806D385, 0, 0,
	(void *)0x0806D3AB, (void *)0x0806D387, (void *)0x0806E4C3, (void *)0x0806E4C9, (void *)0x0806E501,
	(void *)0x0806E50B, (void *)0x0806D5C7, (void *)0x08065BC7, (void *)0x0806D543, (void *)0x08065BD9,
	(void *)0x08065BF1, (void *)0x0806E5C3, (void *)0x0806E569, (void *)0x0806E585, (void *)0x0806E621,
	(void *)0x0806E689, (void *)pcv_mode_text, (void *)0x0806E75D, 0, 0, 0, 0,
};

/* 0x08062058: the call that creates the Mode row. The factory creates it; when it is a row with a page (its
 * table is 0x080F3714), the row and its option set get the two tables above. The page of the row is at offset
 * 0x14 of the row and the option set at offset 0x0C of the page. */
void **pcv_hook_mode(int var_id, int flag)
{
	void **item = fw_option_row(var_id, flag);

	if (item && item[0] == (void *)0x080F3714) {
		void **page = (void **)item[5];
		void **set = (void **)page[3];

		if (set[0] == (void *)0x080F567C) {
			set[0] = (void *)(pcv_set_vtable + 2);
			item[0] = (void *)(pcv_mode_vtable + 2);
		}
	}
	return item;
}

/* The Rise Time row of the factory. It has no effect in PCV (the pressure change is the fixed 70 ms filter), so
 * it is hidden there. Entry 12 of its class (table 0x080F2B1C) is 0x08066376; the row gets a copy of the table
 * with that entry replaced: the factory routine runs, and in PCV the row is then hidden. In every other mode,
 * Mode PAC included, the row behaves as before. */
static int pcv_rise_update_visible(void *item)
{
	u8 *flags = (u8 *)item + 0x10;
	int before = (*flags >> 4) & 1;

	fw_rise_update_visible(item);
	if (pcv_on())
		fw_item_set_flag(item, 0x10, 0);
	return ((*flags >> 4) & 1) != before;
}

const void *const pcv_rise_vtable[2 + 31] = {
	0, 0,
	0, 0, (void *)0x0806D389, (void *)0x0806D437, (void *)0x0806E605, (void *)0x0806D381, (void *)0x080662F5, 0, 0,
	(void *)0x08066301, (void *)0x0806D387, (void *)0x0806E4C3, (void *)pcv_rise_update_visible, (void *)0x0806E501,
	(void *)0x080663A9, (void *)0x0806D5C7, (void *)0x0806629D, (void *)0x0806D543, (void *)0x080662BB,
	(void *)0x080662D9, (void *)0x0806E5C3, (void *)0x080663DB, (void *)0x0806E585, (void *)0x0806E621,
	(void *)0x0806E689, (void *)0x08066421, (void *)0x08066429, (void *)0x0806632D, (void *)0x080663E3,
	(void *)0x08066419, (void *)0x080663ED,
};

/* 0x080623DE: the Rise Time row is about to be appended. */
void pcv_hook_rise(void *list, void **item)
{
	if (item && item[0] == (void *)0x080F2B1C)
		item[0] = (void *)(pcv_rise_vtable + 2);
	fw_add_item(list, item);
}

/* ---------------------------------------------------------------------------------------------------------------
 * Therapy
 * ------------------------------------------------------------------------------------------------------------- */
static void volume_start(float target)
{
	float *F = FV;

	F[FV_SERVO] = 0.0f;
	F[FV_ERR_SLOW] = 0.0f; F[FV_ERR_FAST] = 0.0f; F[FV_ERR_MEAN] = 0.0f;
	F[FV_VENT_SLOW] = target; F[FV_VENT_FAST] = target; F[FV_VENT_TOT] = target; F[FV_VENT_REF] = target;
	fw_filter_init(fw_vent_obj + 0x10, target);            /* as the factory does on entering Mode iVAPS */
	fw_filter_init(fw_vent_obj + 0xC0, target);
	fw_filter170_init(fw_vent_obj + 0x170, target);
	fw_vent_obj[0x184] = 0;
	VENT_F(0x188) = 0.0f;
	VENT_I(0x18C) = 0;
	VENT_F(0x190) = 0.0f;
	fw_servo_obj[0x10] = 0;
}

static void volume_stop(void)
{
	float *F = FV;
	int i;

	for (i = FV_SERVO; i <= FV_ERR_MEAN; i++)              /* 0xAC .. 0xB6, except 0xAE (kept by its own module) */
		if (i != 0xAE)
			F[i] = 0.0f;
	F[FV_TARGET] = 0.0f; F[FV_PS_MAX] = 0.0f; F[FV_PS_MIN] = 0.0f;
}

void pcv_wave_step(void *module)
{
	int *I = IV;
	float *F = FV;
	u32 now, w, change, avg, period, ti, elapsed;
	int high, started, vt;
	float epap, span, top, ps, target;
	union { float f; int i; } u;

	fw_wave_step(module);
	w = (u32)I[IV_STATE];
	if (!pcv_on()) {
		if ((w & 0xFFFF0000u) == MAGIC) {                  /* PCV was on: give the borrowed variables back */
			if (w & 2)
				volume_stop();
			I[IV_STATE] = 0; I[IV_CHANGE] = 0; I[IV_PS] = 0; I[IV_AVG] = 0;
		}
		return;
	}
	now = (u32)I[IV_TIME];
	ti = (u32)I[IV_TI];
	period = (u32)I[IV_PERIOD];
	if (ti < 30)
		ti = 30;
	if (period < ti + 50)
		period = ti + 50;
	change = (u32)I[IV_CHANGE];
	avg = (u32)I[IV_AVG];
	u.i = I[IV_PS];
	ps = u.f;
	if ((w & 0xFFFF0000u) != MAGIC || now - change > STALE) {  /* first pass of a therapy */
		if ((w & 0xFFFF0000u) == MAGIC && (w & 2))
			volume_stop();
		w = MAGIC; change = now; avg = period; ps = 0.0f;
	}
	high = w & 1;
	started = (w >> 1) & 1;
	vt = fw_variable_get(VAR_TARGET_VT);
	epap = F[FV_EPAP];
	span = F[FV_IPAP] - epap;
	if (span < 0.0f)
		span = 0.0f;

	/* the two-state timer of breath.c */
	elapsed = now - change;
	if (high) {
		if (elapsed >= ti) {
			high = 0; change = now;
		}
	} else {
		int start = elapsed >= period - ti;                /* machine breath: the backup rate */

		if (!start && vt > 0 && elapsed >= MIN_EXP && F[FV_FLOW] > F[FV_TRIGGER])
			start = 1;                                 /* patient breath, only with the volume loop */
		if (start) {
			avg = (u32)((int)avg + ((int)(ti + elapsed) - (int)avg) / 4);
			high = 1; change = now;
		}
	}

	/* the high pressure */
	top = span;
	if (vt > 0) {
		float floor = span < PS_FLOOR ? span : PS_FLOOR;

		if (avg < 100)
			avg = 100;
		target = (float)vt * 6.0f / (float)avg;            /* ml x breaths per minute / 1000 = L/min */
		F[FV_TARGET] = target;
		F[FV_PS_MIN] = floor;
		F[FV_PS_MAX] = span;
		if (!started) {
			volume_start(target);
			started = 1;
		}
		VENT_F(0x180) = 0.0f;                              /* dead space 0: total, not alveolar, ventilation */
		SERVO_F(0x0C) = span - floor;                      /* room of the servo */
		fw_vent_step(fw_vent_obj);
		fw_servo_step(fw_servo_obj);
		top = floor + F[FV_SERVO];
		if (top > span)
			top = span;
	} else if (started) {
		volume_stop();
		started = 0;
	}

	ps = ps * SMOOTH + (high ? top : 0.0f) * (1.0f - SMOOTH);
	F[FV_CMD_EPAP] = epap;
	F[FV_CMD_PS] = ps;

	u.f = ps;
	I[IV_PS] = u.i;
	I[IV_CHANGE] = (int)change;
	I[IV_AVG] = (int)avg;
	I[IV_STATE] = (int)(MAGIC | (u32)high | ((u32)started << 1));
}
