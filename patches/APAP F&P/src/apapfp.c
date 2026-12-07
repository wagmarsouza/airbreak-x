/* "Mode APAP F&P" for the AirCurve 10 SX567-0401 ASV images built with airbreak-plus.
 * Source of the injected payload. Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os, hard float,
 * -ffp-contract=off, -fno-strict-aliasing).
 *
 * APAP F&P is a 13th / 14th entry of the Mode page. Inside the machine it is Mode AutoSet (Mode setting = 1) plus a
 * flag (the reclaimed numeric variable 0x0098 = 1). While the flag is set the pressure response of the AutoSet is
 * replaced by rules measured on recordings of a Fisher & Paykel SleepStyle+ Auto, and the row "Response" of the
 * Comfort block gives place to a row "SensAwake" (On / Off). In every other mode each entry point only calls the
 * routine it replaced.
 *
 * Entry points
 *   menu (three call instructions of the clinical Settings list builder)
 *     fp_hook_mode      0x08062058  creation of the Mode row          -> the same row, one more option on its page,
 *                                                                        and the page in a new order
 *     fp_hook_response  0x08062442  append of the Response row        -> hidden in APAP F&P; row "SensAwake" after it
 *     fp_hook_start     0x080624C4  append of the Start Pressure row  -> in APAP F&P also shown while SensAwake is On
 *   therapy (four pointers in the method tables of the factory AutoSet modules: the routine called on every pass
 *   of the module, 100 ms)
 *     fp_flat_step      0x080F8B18  flow-limitation (flattening) response
 *     fp_snore_step     0x080F92B0  snore response
 *     fp_apnea_step     0x080F8D58  apnea response
 *     fp_sum_step       0x080F88B4  sum of the components and its limits
 *   Each of the seven chains to what the input image had there (the factory routine, or the entry point of an
 *   earlier package).
 *
 * Pressure response. As in the factory AutoSet the automatic pressure is the minimum pressure plus components kept
 * by the modules. In APAP F&P the three factory routines still run, so that their detectors stay current; the snore
 * and apnea components are held at 0 and the flattening component carries the whole level above the minimum, in
 * steps of 0.5 cmH2O, driven by fp_engine(). SensAwake lowers the floor of the automatic pressure while the factory
 * sum routine runs (fp_sum_step), so the factory ramp module delivers the descent and the return.
 *
 * The reference of the algorithm is the Python model tools/fp_model.py; the unit test runs this code in Unicorn
 * against it pass by pass. Every constant below names its source there.
 */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

extern void *fw_malloc(u32 size);                                  /* 0x08063D5C */
extern void fw_add_item(void *list, void *item);                   /* 0x08064E8C scrollbar_add_item */
extern void fw_inplace_ctor(void *item, int var_id, int units);    /* 0x0806645C numeric / option item edited in place */
extern int fw_item_update_visible(void *item);                     /* 0x0806E4C8 entry 12 of a variable row */
extern void fw_item_set_flag(void *item, int mask, int on);        /* 0x0806E4B2 */
extern int fw_item_text(void *item, char *buf, int size);          /* 0x08066500 entry 25: text of the value */
extern int fw_variable_get(int var_id);                            /* 0x08066FC6 */
extern void fw_variable_set(int var_id, int value);                /* 0x08066E7E */
extern const char *fw_string(const short *id);                     /* 0x0806D09E text of a string id in the language in use
                                                                       (0x0806D0CA, right after it, always gives the English text) */
extern int fw_set_text(void *set, int a, int b, int c);            /* 0x0806589E entry 7 of an option set: text of the option being shown */
extern int fw_opt_draw(void *row, int a, int b, int c);            /* 0x0806ECD2 entry 4 of an option row of a page: draws it */
/* what the input image had at the seven entry points and in the two tables of the Mode row */
extern void **fp_chain_mode(int var_id, int flag);                 /* target of the call at 0x08062058 */
extern void fp_prev_set_load(void *set);                           /* entry 2 of the option set table of the Mode row */
extern int fp_prev_set_commit(void *set);                          /* entry 3 */
extern int fp_prev_mode_text(void *item, char *buf, int size);     /* entry 25 of the table of the Mode row */
extern const char fp_prev_mode_vt[], fp_prev_set_vt[];             /* the two tables themselves (first entry) */
extern void fp_chain_response(void *list, void *item);             /* target of the call at 0x08062442 */
extern void fp_chain_start(void *list, void *item);                /* target of the call at 0x080624C4 */
extern void fp_chain_flat(void *module);                           /* pointer at 0x080F8B18 */
extern void fp_chain_snore(void *module);                          /* pointer at 0x080F92B0 */
extern void fp_chain_apnea(void *module);                          /* pointer at 0x080F8D58 */
extern void fp_chain_sum(void *module);                            /* pointer at 0x080F88B4 */
extern int fw_ivars[];                                             /* 0x2000E750 therapy integer variables */

#define IV fw_ivars
#define FV ((float *)(fw_ivars + 0x7E))                             /* 0x2000E948 */
#define FW ((u32 *)(fw_ivars + 0x7E))

/* settings */
#define VAR_MODE      0x020D
#define MODE_AUTOSET  1
#define VAR_FP        0x0098   /* reclaimed RCF: the flag, 0 or 1; it has no row */
#define VAR_SA        0x0099   /* reclaimed RCM: SensAwake, 1 = On */
#define VAR_OA_COUNT  0x0121   /* CAC: obstructive apneas counted by the firmware */
#define VAR_HYP_COUNT 0x0117   /* HYC: hypopneas counted by the firmware */
#define STR_OFF       318
#define STR_ON        319
#define STR_MODE_FP   (STR_MODE_BASE + MODE_FP)   /* text of the new option; both numbers come from the build */

/* therapy variables */
#define IV_TIME     0x00   /* pass counter of the therapy loop, 10 ms per count */
#define IV_RAMP     0x03   /* ramp time; less than 1 = no ramp */
#define IV_HOLD     0x76   /* not 0 during the settling time at the start of therapy: the factory holds the minimum */
#define FV_PSTART   0x05   /* Start Pressure */
#define FV_PMAX     0x09   /* Max Pressure */
#define FV_PMIN     0x0A   /* Min Pressure */
#define FV_FLOW     0x25   /* patient flow, leak removed, L/min, positive = inspiration */
#define FV_APNEA    0x2B   /* factory apnea component */
#define FV_FLAT     0xA2   /* factory flattening component; in APAP F&P the whole level above the minimum */
#define FV_FLOOR    0xC9   /* floor of the automatic pressure, read by the factory sum routine */
#define FV_SNORE    0xD5   /* factory snore component */
/* state: eight working words of the iVAPS modules (ventilation estimator, servo, rate), which do not run in the
 * AutoSet running mode */
#define S0 FW[0xAF]        /* last pass 12 | decay clock 11 | flow-limited run 3 | limited now 1 | SensAwake state 2 | awake run 2 */
#define S1 FW[0xB0]        /* apnea window 11 | apnea pause 12 | responses in the group 2 | detections 4 */
#define S2 FW[0xB1]        /* mark 4 | phase 2 | passes in the phase 6 | passes since the last breath 8 | breaths in the window 3 | level 6 */
#define S3 FW[0xB3]        /* last apnea count 4 | last hypopnea count 4 | quiet breaths 6 | SensAwake descent 18 */
#define S4 FW[0xB4]        /* breaths 0 and 1 of the window: volume 8, period 8 each */
#define S5 FW[0xB5]        /* breaths 2 and 3 */
#define S6 ((u32 *)IV)[0x64]   /* breath 4 | baseline volume 16 */
#define S7 FW[0xAE]        /* a decrease has happened 1 | consecutive decreases 3 | consecutive increases, half steps 2 | wait 8 |
                            * hypopnea block after a flow-limitation response 9 */
#define VACC (((float *)fw_ivars)[0x66])   /* inspired volume of the breath in course, ml (a float kept in an integer slot) */

#define MARK        0xA
/* fp_model.py: the same names */
#define DECAY_TICKS 1500   /* R1 */
#define FL_RUN      3      /* R2 */
#define WAIT_TICKS  100    /* R2, R3: 10 s after an increase */
#define DEC_RESET   7      /* six consecutive decreases count; the count starts again at the seventh */
#define HYP_BLOCK   300    /* 30 s: a hypopnea right after a flow-limitation response is the same event */
#define TC_TICKS    1500   /* R4 */
#define PAUSE_TICKS 3000   /* R4 */
#define EVENT_LIMIT 10.0f  /* R4 (apneas); R2 / R3: below 10 a response never passes 10 */
#define P_FLOOR     4.0f
#define Q           16384.0f   /* the SensAwake descent is kept in units of 1 / 16384 cmH2O */
#define SA_RETURN_Q 197    /* 0.12 cmH2O/s */
#define THR         2.0f
#define MINPH       5
#define ML_PER_TICK 1.6666666f
#define AWAKE_RUNS  2
#define AWAKE_QUIET 20
enum { ASLEEP, DESC, HOLD, RETURN };

static int fp_on(void)
{
	return fw_variable_get(VAR_FP) == 1 && fw_variable_get(VAR_MODE) == MODE_AUTOSET;
}

/* ---------------------------------------------------------------------------------------------------------------
 * Menu
 * ------------------------------------------------------------------------------------------------------------- */
#define ITEM_VALUE(item) (*(int *)((u8 *)(item) + 0x18))
#define ITEM_FLAGS(item) (*((u8 *)(item) + 0x10))
#define VISIBLE(item)    ((ITEM_FLAGS(item) >> 4) & 1)

static void put_string(char *buf, int size, short id)
{
	const char *s = fw_string(&id);
	int n;

	for (n = 0; n < size - 1 && *s; n++)
		buf[n] = *s++;
	buf[n] = 0;
}

/* The Mode row: see the PCV package for the mechanism. The option set of the row (accessor at offset 4, option
 * being shown in the byte at offset 0x15 of the accessor) reads and writes the variable through entries 2 and 3
 * of its method table. Option MODE_FP is never stored: it is Mode = AutoSet with the flag. */
#define ACC_CUR(set) (((u8 *)(set) + 4)[0x15])

/* Order of the Mode page. The page shows its rows in the order of the option numbers, and the option number is the
 * value that is stored. Here the page works with POSITIONS instead: fp_order[position] = option. Loading turns the
 * stored option into its position, storing turns the position back, and the two routines that fetch a text by
 * the number (the text of the option being shown, and the drawing of a row of the page) are given the option for
 * the time of the call. The stored values, the texts and everything else that goes by the option number stay as
 * they are. MODE_ORDER comes from the build: AutoSet for Her after AutoSet, APAP F&P after APAP. */
static const u8 fp_order[] = { MODE_ORDER };

static u32 to_option(u32 position)
{
	return position < sizeof(fp_order) ? fp_order[position] : position;
}

static u32 to_position(u32 option)
{
	u32 p;

	for (p = 0; p < sizeof(fp_order); p++)
		if (fp_order[p] == option)
			return p;
	return option;
}

static void fp_set_load(void *set)
{
	fp_prev_set_load(set);
	if (ACC_CUR(set) == MODE_FP) {                         /* must never be stored: put it right */
		fw_variable_set(VAR_MODE, MODE_AUTOSET);
		fw_variable_set(VAR_FP, 1);
	} else if (ACC_CUR(set) == MODE_AUTOSET && fw_variable_get(VAR_FP) == 1) {
		ACC_CUR(set) = MODE_FP;
	}
	ACC_CUR(set) = (u8)to_position(ACC_CUR(set));
}

static int fp_set_commit(void *set)
{
	u8 position = ACC_CUR(set);
	u32 option = to_option(position);
	int r;

	if (option == MODE_FP) {
		ACC_CUR(set) = MODE_AUTOSET;
		r = fp_prev_set_commit(set);
		fw_variable_set(VAR_FP, 1);
	} else {
		ACC_CUR(set) = (u8)option;
		r = fp_prev_set_commit(set);
		if (fw_variable_get(VAR_FP) != 0)
			fw_variable_set(VAR_FP, 0);
	}
	ACC_CUR(set) = position;
	return r;
}

/* entry 7: text of the option being shown */
static int fp_set_text(void *set, int a, int b, int c)
{
	u8 position = ACC_CUR(set);
	int r;

	ACC_CUR(set) = (u8)to_option(position);
	r = fw_set_text(set, a, b, c);
	ACC_CUR(set) = position;
	return r;
}

/* The factory table of the option set, 0x080F567C (two header words, 13 entries and a closing word), with the
 * entries 2, 3 and 7 replaced. The build compares the other words with the image. */
const void *const fp_set_vtable[2 + 14] = {
	0, 0,
	(void *)0x0806586F, (void *)0x08065875, (void *)fp_set_load, (void *)fp_set_commit, (void *)0x0806588D,
	(void *)0x08065893, (void *)0x08065899, (void *)fp_set_text, (void *)0x080658A5, (void *)0x080658AD,
	(void *)0x080658B3, (void *)0x080658B7, (void *)0x080658BB, 0,
};

/* A row of the Mode page (class table 0x080F4354; the option number is the word at offset 0x10 of the row).
 * Entry 4 draws the row and fetches its text by that number. */
static int fp_opt_draw(void **row, int a, int b, int c)
{
	void *position = row[4];
	int r;

	row[4] = (void *)to_option((u32)position);
	r = fw_opt_draw(row, a, b, c);
	row[4] = position;
	return r;
}

const void *const fp_opt_vtable[2 + 25] = {
	0, 0,
	0, 0, (void *)0x0806D389, (void *)0x0806D437, (void *)fp_opt_draw, (void *)0x0806D381, (void *)0x0806D385, 0, 0,
	(void *)0x0806D3AB, (void *)0x0806D387, (void *)0x0806D5B7, (void *)0x0806D5BB, (void *)0x080FC955,
	(void *)0x0806D5C3, (void *)0x0806D5C7, (void *)0x0806D50D, (void *)0x0806D543, (void *)0x0806D50F,
	(void *)0x0806D511, 0, 0, 0, 0, 0,
};

static int fp_mode_text(void *item, char *buf, int size)
{
	int r = fp_prev_mode_text(item, buf, size);

	if (fp_on())
		put_string(buf, size, STR_MODE_FP);
	return r;
}

/* The factory table of a row with a page, 0x080F3714 (two header words, 31 entries), with entry 25 replaced. */
const void *const fp_mode_vtable[2 + 31] = {
	0, 0,
	0, 0, (void *)0x0806D389, (void *)0x0806D437, (void *)0x0806E605, (void *)0x0806D381, (void *)0x0806D385, 0, 0,
	(void *)0x0806D3AB, (void *)0x0806D387, (void *)0x0806E4C3, (void *)0x0806E4C9, (void *)0x0806E501,
	(void *)0x0806E50B, (void *)0x0806D5C7, (void *)0x08065BC7, (void *)0x0806D543, (void *)0x08065BD9,
	(void *)0x08065BF1, (void *)0x0806E5C3, (void *)0x0806E569, (void *)0x0806E585, (void *)0x0806E621,
	(void *)0x0806E689, (void *)fp_mode_text, (void *)0x0806E75D, 0, 0, 0, 0,
};

/* 0x08062058: the call that creates the Mode row. */
void **fp_hook_mode(int var_id, int flag)
{
	void **item = fp_chain_mode(var_id, flag);

	if (item && item[0] == (void *)fp_prev_mode_vt) {
		void **page = (void **)item[5];
		void **set = (void **)page[3];

		if (set[0] == (void *)fp_prev_set_vt) {
			void ***rows = (void ***)page[6];              /* one row per option, in the order of the page */
			u32 i;

			set[0] = (void *)(fp_set_vtable + 2);
			item[0] = (void *)(fp_mode_vtable + 2);
			for (i = 0; i <= MODE_FP; i++)
				if (rows[i] && rows[i][0] == (void *)0x080F4354)
					rows[i][0] = (void *)(fp_opt_vtable + 2);
		}
	}
	return item;
}

/* The Response row of the factory (a row with a page): hidden in APAP F&P, where the response is not the
 * AutoSet's. Entry 12 runs for every row when the list is refreshed. */
static int fp_resp_update_visible(void *item)
{
	int before = VISIBLE(item);

	fw_item_update_visible(item);
	if (fp_on())
		fw_item_set_flag(item, 0x10, 0);
	return VISIBLE(item) != before;
}

const void *const fp_resp_vtable[2 + 31] = {
	0, 0,
	0, 0, (void *)0x0806D389, (void *)0x0806D437, (void *)0x0806E605, (void *)0x0806D381, (void *)0x0806D385, 0, 0,
	(void *)0x0806D3AB, (void *)0x0806D387, (void *)0x0806E4C3, (void *)fp_resp_update_visible, (void *)0x0806E501,
	(void *)0x0806E50B, (void *)0x0806D5C7, (void *)0x08065BC7, (void *)0x0806D543, (void *)0x08065BD9,
	(void *)0x08065BF1, (void *)0x0806E5C3, (void *)0x0806E569, (void *)0x0806E585, (void *)0x0806E621,
	(void *)0x0806E689, (void *)0x0806E737, (void *)0x0806E75D, 0, 0, 0, 0,
};

/* The SensAwake row: an object of the factory class for a variable edited in place (constructor 0x0806645C,
 * table 0x080F2BB8) with the entries 12 and 25 replaced. Shown only in APAP F&P. A flag left set while Mode is
 * no longer AutoSet (Mode changed by something other than the Mode page) is cleared here. */
static int fp_sa_update_visible(void *item)
{
	int before = VISIBLE(item);

	if (fw_variable_get(VAR_FP) != 0 && fw_variable_get(VAR_MODE) != MODE_AUTOSET)
		fw_variable_set(VAR_FP, 0);
	fw_item_update_visible(item);
	if (!fp_on())
		fw_item_set_flag(item, 0x10, 0);
	return VISIBLE(item) != before;
}

static int fp_sa_text(void *item, char *buf, int size)
{
	int r = fw_item_text(item, buf, size);

	put_string(buf, size, ITEM_VALUE(item) == 1 ? STR_ON : STR_OFF);
	return r;
}

const void *const fp_sa_vtable[2 + 31] = {
	0, 0,
	0, 0, (void *)0x0806D389, (void *)0x0806D437, (void *)0x0806E605, (void *)0x0806D381, (void *)0x080662F5, 0, 0,
	(void *)0x08066301, (void *)0x0806D387, (void *)0x0806E4C3, (void *)fp_sa_update_visible, (void *)0x0806E501,
	(void *)0x0806E50B, (void *)0x0806D5C7, (void *)0x0806629D, (void *)0x0806D543, (void *)0x080662BB,
	(void *)0x080662D9, (void *)0x0806E5C3, (void *)0x08066499, (void *)0x0806E585, (void *)0x0806E621,
	(void *)0x0806E689, (void *)fp_sa_text, (void *)0x0806E75D, (void *)0x0806632D, (void *)0x08066489,
	(void *)0x080664AB, (void *)0x080664B7,
};

/* 0x08062442: the Response row is about to be appended. */
void fp_hook_response(void *list, void **resp_item)
{
	void **item;

	if (resp_item && resp_item[0] == (void *)0x080F3714)
		resp_item[0] = (void *)(fp_resp_vtable + 2);
	fp_chain_response(list, resp_item);
	item = (void **)fw_malloc(0x1C);
	if (item) {
		fw_inplace_ctor(item, VAR_SA, 0);
		item[0] = (void *)(fp_sa_vtable + 2);
		fw_add_item(list, item);
	}
}

/* The Start Pressure row of the AutoSet (variable 0x01D4, edited in place). The factory shows it only while Ramp
 * Time is not Off. In APAP F&P the same setting is also the pressure SensAwake descends to, so there the row is
 * shown while SensAwake is On as well. */
static int fp_start_update_visible(void *item)
{
	int before = VISIBLE(item);

	fw_item_update_visible(item);
	if (fp_on() && fw_variable_get(VAR_SA) == 1)
		fw_item_set_flag(item, 0x10, 1);
	return VISIBLE(item) != before;
}

const void *const fp_start_vtable[2 + 31] = {
	0, 0,
	0, 0, (void *)0x0806D389, (void *)0x0806D437, (void *)0x0806E605, (void *)0x0806D381, (void *)0x080662F5, 0, 0,
	(void *)0x08066301, (void *)0x0806D387, (void *)0x0806E4C3, (void *)fp_start_update_visible, (void *)0x0806E501,
	(void *)0x0806E50B, (void *)0x0806D5C7, (void *)0x0806629D, (void *)0x0806D543, (void *)0x080662BB,
	(void *)0x080662D9, (void *)0x0806E5C3, (void *)0x08066499, (void *)0x0806E585, (void *)0x0806E621,
	(void *)0x0806E689, (void *)0x08066501, (void *)0x0806E75D, (void *)0x0806632D, (void *)0x08066489,
	(void *)0x080664AB, (void *)0x080664B7,
};

/* 0x080624C4: the Start Pressure row is about to be appended. */
void fp_hook_start(void *list, void **item)
{
	if (item && item[0] == (void *)0x080F2BB8)
		item[0] = (void *)(fp_start_vtable + 2);
	fp_chain_start(list, item);
}

/* ---------------------------------------------------------------------------------------------------------------
 * Pressure response (fp_model.py, class Model)
 * ------------------------------------------------------------------------------------------------------------- */
struct state {
	u32 last, decay, fl_run, fl_cur, sa, awk;
	u32 tc, pause, grp, det;
	u32 phase, tph, per, rn, n;
	u32 oa, hyp, quiet, offq;
	u32 ring[5];               /* volume in units of 16 ml (8 bits) | passes since the breath before (8 bits) */
	u32 baseq;                 /* baseline volume, 1 / 16 ml */
	u32 any_dec, dec_count, inc_total, wait, hb;
};

static void load(struct state *s)
{
	u32 w = S0;

	s->last = w & 0xFFF; s->decay = (w >> 12) & 0x7FF; s->fl_run = (w >> 23) & 7; s->fl_cur = (w >> 26) & 1;
	s->sa = (w >> 27) & 3; s->awk = (w >> 29) & 3;
	w = S1;
	s->tc = w & 0x7FF; s->pause = (w >> 11) & 0xFFF; s->grp = (w >> 23) & 3; s->det = (w >> 25) & 0xF;
	w = S2;
	s->phase = (w >> 4) & 3; s->tph = (w >> 6) & 0x3F; s->per = (w >> 12) & 0xFF; s->rn = (w >> 20) & 7; s->n = (w >> 23) & 0x3F;
	w = S3;
	s->oa = w & 0xF; s->hyp = (w >> 4) & 0xF; s->quiet = (w >> 8) & 0x3F; s->offq = w >> 14;
	s->ring[0] = S4 & 0xFFFF; s->ring[1] = S4 >> 16;
	s->ring[2] = S5 & 0xFFFF; s->ring[3] = S5 >> 16;
	s->ring[4] = S6 & 0xFFFF; s->baseq = S6 >> 16;
	w = S7;
	s->any_dec = w & 1; s->dec_count = (w >> 1) & 7; s->inc_total = (w >> 4) & 3; s->wait = (w >> 6) & 0xFF; s->hb = (w >> 14) & 0x1FF;
}

static void store(const struct state *s)
{
	S0 = s->last | (s->decay << 12) | (s->fl_run << 23) | (s->fl_cur << 26) | (s->sa << 27) | (s->awk << 29);
	S1 = s->tc | (s->pause << 11) | (s->grp << 23) | (s->det << 25);
	S2 = MARK | (s->phase << 4) | (s->tph << 6) | (s->per << 12) | (s->rn << 20) | (s->n << 23);
	S3 = s->oa | (s->hyp << 4) | (s->quiet << 8) | (s->offq << 14);
	S4 = s->ring[0] | (s->ring[1] << 16);
	S5 = s->ring[2] | (s->ring[3] << 16);
	S6 = s->ring[4] | (s->baseq << 16);
	S7 = s->any_dec | (s->dec_count << 1) | (s->inc_total << 4) | (s->wait << 6) | (s->hb << 14);
}

static int state_live(void)
{
	return (S2 & 0xF) == MARK && (((u32)IV[IV_TIME] - (S0 & 0xFFF)) & 0xFFF) <= 50;
}

/* a pressure increase of k half steps (R2, R3, R4); it also ends a SensAwake descent or stay */
static void respond(struct state *s, u32 k, u32 nmax)
{
	s->n += k;
	if (s->n > nmax)
		s->n = nmax;
	s->decay = 0;
	if (s->sa == DESC || s->sa == HOLD)
		s->sa = RETURN;
}

/* A flow limitation (hyp = 0) or a hypopnea (hyp = 1) recognised with the pressure at p. The size of the increase
 * follows US 7,882,834 (fig. 9): 1.0 while no decrease has happened yet, or after consecutive increases adding up to
 * 1.0, with the pressure below 10; otherwise by the consecutive decreases. Below 10 it never passes 10. */
static void obstruction(struct state *s, int hyp, float p, u32 nmax)
{
	u32 k, n0;

	if (s->sa == DESC || s->sa == HOLD) {                  /* at the awake pressure an event only brings the pressure back */
		s->sa = RETURN;
		s->decay = 0;
		if (!hyp)
			s->hb = HYP_BLOCK;
		return;
	}
	if (s->sa == RETURN || s->wait)
		return;
	if (hyp && s->hb)                                      /* the hypopnea of a flow limitation just answered */
		return;
	if (p < EVENT_LIMIT && (!s->any_dec || s->inc_total >= 2))
		k = 2;
	else if (s->dec_count <= 3)
		k = hyp ? 2 : 1;
	else if (s->dec_count == 4)
		k = hyp ? 3 : 2;
	else
		k = 3;
	if (p < EVENT_LIMIT) {
		u32 room10 = (u32)((EVENT_LIMIT - p) * 2.0f + 0.5f);

		if (k > room10)
			k = room10;
	}
	n0 = s->n;
	s->n += k;
	if (s->n > nmax)
		s->n = nmax;
	s->decay = 0;
	s->inc_total += s->n - n0;
	if (s->inc_total > 3)
		s->inc_total = 3;
	s->dec_count = 0;
	s->wait = WAIT_TICKS;
	if (!hyp)
		s->hb = HYP_BLOCK;
}

/* One pass of 100 ms. fl: the factory flattening routine has just raised its component (a flow-limited breath). */
static void fp_engine(int fl)
{
	struct state s;
	u32 now = (u32)IV[IV_TIME];
	float pmin = FV[FV_PMIN], room = FV[FV_PMAX] - pmin, flow = FV[FV_FLOW];
	float pawake = FV[FV_PSTART], d, level;
	int sa_on = fw_variable_get(VAR_SA) == 1;
	u32 oa = (u32)fw_variable_get(VAR_OA_COUNT) & 0xF, hyp = (u32)fw_variable_get(VAR_HYP_COUNT) & 0xF;
	u32 dropq, nmax, roomq, aboveq, k;
	int breath = 0, cond = 0;

	if (pawake > pmin)
		pawake = pmin;
	if (pawake < P_FLOOR)
		pawake = P_FLOOR;
	d = pmin - pawake;
	dropq = d > 0.0f ? (u32)(d * Q) : 0;
	if (room < 0.0f)
		room = 0.0f;
	nmax = (u32)(room * 2.0f + 0.999f);
	if (nmax > 63)
		nmax = 63;
	roomq = (u32)(room * Q);

	if (!state_live()) {                                   /* first pass of a therapy (R8) */
		int i;

		for (i = 0; i < (int)(sizeof(s) / sizeof(u32)); i++)
			((u32 *)&s)[i] = 0;
		s.baseq = 300 * 16;
		s.oa = oa; s.hyp = hyp;
		if (sa_on && IV[IV_RAMP] < 1 && dropq > 0) {
			s.sa = HOLD;
			s.offq = dropq;
		}
		VACC = 0.0f;
	} else {
		load(&s);
	}
	s.last = now & 0xFFF;

	/* breaths (class Breaths) */
	if (s.tph < 63)
		s.tph++;
	if (s.per < 255)
		s.per++;
	if (s.phase != 1 && flow > THR && (s.phase == 0 || s.tph >= MINPH)) {
		s.phase = 1; s.tph = 0;
		VACC = 0.0f;
	} else if (s.phase == 1 && flow < -THR && s.tph >= MINPH) {
		float v = VACC * 16.0f;
		u32 vq = v > 65535.0f ? 65535u : (u32)v;

		s.phase = 2; s.tph = 0;
		if (vq * 4 >= s.baseq) {
			u32 lim = 3 * s.baseq, x = vq < lim ? vq : lim;

			if (s.per >= 250) {                            /* a long pause: the window starts again */
				s.rn = 0;
			} else {
				u32 v8 = (vq + 128) >> 8, i, sumv = 0, sump = 0, maxp = 0, minp = 255;

				if (v8 > 255)
					v8 = 255;
				for (i = 0; i < 4; i++)
					s.ring[i] = s.ring[i + 1];
				s.ring[4] = v8 | (s.per << 8);
				if (s.rn < 5)
					s.rn++;
				for (i = 0; i < 5; i++) {
					u32 p = s.ring[i] >> 8;

					sumv += s.ring[i] & 0xFF; sump += p;
					if (p > maxp)
						maxp = p;
					if (p < minp)
						minp = p;
				}
				breath = 1;
				/* awake: mean volume of the 5 breaths above 1.40 x the baseline and period spread above 0.50 x
				 * its mean */
				cond = s.rn == 5 && sumv * 256 > 7 * s.baseq && (maxp - minp) * 10 > sump;
			}
			s.baseq = (u32)((int)s.baseq + ((int)x - (int)s.baseq) / 40);
			s.per = 0;
		} else {                                           /* too small to be a breath: the baseline comes down */
			s.baseq -= s.baseq / 40;
			if (s.baseq < 40 * 16)
				s.baseq = 40 * 16;
		}
	}
	if (s.phase == 1 && flow > 0.0f)
		VACC = VACC + flow * ML_PER_TICK;

	if (fl)
		s.fl_cur = 1;
	if (IV[IV_HOLD] != 0) {                                /* R9: settling time of the factory */
		s.n = 0; s.decay = 0; s.fl_run = 0; s.fl_cur = 0; s.tc = 0; s.grp = 0; s.awk = 0;
		s.any_dec = 0; s.dec_count = 0; s.inc_total = 0; s.wait = 0; s.hb = 0;
		s.oa = oa; s.hyp = hyp;
	} else {
#define PRESS() (pmin + ((level = 0.5f * (float)s.n) > room ? room : level))
		if (s.wait)
			s.wait--;
		if (s.hb)
			s.hb--;
		for (k = (hyp - s.hyp) & 0xF; k; k--) {            /* R3 hypopneas (answered above 10 too) */
			s.decay = 0;
			obstruction(&s, 1, PRESS(), nmax);
		}
		s.hyp = hyp;
		for (k = (oa - s.oa) & 0xF; k; k--) {              /* R4 obstructive apneas */
			s.decay = 0;
			if (s.pause)
				continue;
			if (s.tc && PRESS() < EVENT_LIMIT) {
				respond(&s, 2, nmax);
				if (++s.grp >= 3) {
					s.grp = 0;
					s.pause = PAUSE_TICKS;
				}
			}
			s.tc = TC_TICKS;
		}
		s.oa = oa;
		if (s.tc && --s.tc == 0)
			s.grp = 0;
		if (s.pause)
			s.pause--;
		if (breath) {
			if (s.fl_cur) {                                /* R2 flow limitation, per breath */
				s.decay = 0;
				if (s.fl_run < FL_RUN)
					s.fl_run++;
				if (s.fl_run >= FL_RUN)
					obstruction(&s, 0, PRESS(), nmax);
			} else {
				s.fl_run = 0;
			}
			s.fl_cur = 0;
			/* a descent is left on three flow-limited breaths in a row or on an event (obstruction() above), not
			 * when the breathing settles */
			if (cond) {
				if (s.awk <= AWAKE_RUNS)
					s.awk++;
				if (s.awk == AWAKE_RUNS && sa_on) {
					if ((s.sa == ASLEEP || s.sa == RETURN) && (s.n || dropq)) {
						s.sa = DESC; s.det = 1; s.quiet = 0;
						s.any_dec = 1; s.inc_total = 0;        /* a SensAwake descent counts as a decrease */
					} else if (s.sa == DESC && s.det < 15) {
						s.det++;
					}
				}
			} else {
				s.awk = 0;
			}
		}
		if (s.sa == ASLEEP && ++s.decay >= DECAY_TICKS) {  /* R1 */
			s.decay = 0;
			if (s.n) {
				s.n--;
				s.any_dec = 1; s.inc_total = 0;
				if (++s.dec_count >= DEC_RESET)
					s.dec_count = 0;
			}
		}
	}

	/* SensAwake (R7, R8) */
	aboveq = s.n * 8192;
	if (aboveq > roomq)
		aboveq = roomq;
	if (!sa_on && s.sa != ASLEEP)
		s.sa = RETURN;
	if (s.sa == DESC) {
		s.offq += s.det <= 1 ? 41 : s.det <= 5 ? 82 : s.det <= 9 ? 164 : 328;   /* 0.025, 0.05, 0.1, 0.2 cmH2O/s */
		if (s.offq >= aboveq + dropq) {
			s.offq = dropq; s.n = 0; s.sa = HOLD; s.decay = 0;
		}
	} else if (s.sa == HOLD) {
		s.offq = dropq;
	} else if (s.sa == RETURN) {
		if (s.offq <= SA_RETURN_Q) {
			s.offq = 0; s.sa = ASLEEP; s.det = 0;
		} else {
			s.offq -= SA_RETURN_Q;
		}
	} else {
		s.offq = 0;
	}
	level = 0.5f * (float)s.n;
	FV[FV_FLAT] = level > room ? room : level;
	store(&s);
}

void fp_flat_step(void *module)
{
	float before;

	if (!fp_on()) {
		fp_chain_flat(module);
		return;
	}
	before = FV[FV_FLAT];
	fp_chain_flat(module);
	fp_engine(FV[FV_FLAT] > before);
}

void fp_snore_step(void *module)
{
	fp_chain_snore(module);
	if (fp_on())
		FV[FV_SNORE] = 0.0f;
}

void fp_apnea_step(void *module)
{
	fp_chain_apnea(module);
	if (fp_on())
		FV[FV_APNEA] = 0.0f;
}

/* The sum routine reads the floor of the automatic pressure (float 0xC9), adds the components and keeps the result
 * between the floor and Max Pressure. During its pass the floor is lowered by the SensAwake descent (never below
 * 4 cmH2O) and put back afterwards. */
void fp_sum_step(void *module)
{
	float floor;
	u32 offq;

	if (!fp_on() || !state_live() || (offq = S3 >> 14) == 0) {
		fp_chain_sum(module);
		return;
	}
	floor = FV[FV_FLOOR];
	FV[FV_FLOOR] = floor - (float)offq * (1.0f / Q);
	if (FV[FV_FLOOR] < P_FLOOR)
		FV[FV_FLOOR] = floor < P_FLOOR ? floor : P_FLOOR;
	fp_chain_sum(module);
	FV[FV_FLOOR] = floor;
}
