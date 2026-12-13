/* Mode HFT (high flow therapy) for the AirCurve 10 SX567-0401, ASV line.
 * Source of the injected payload. Build: build_hft.py (arm-none-eabi-gcc 12.2, -Os, hard float).
 *
 * What it adds
 *   - one more option, "HFT", at the end of the Mode page of the clinical Settings list;
 *   - one row, "Flow" (15 to 40 L/min, the range of the ResMed Lumis HFT), shown only in that mode, right below the Mode row;
 *   - in that mode every other row between Mode and the "Accessories" header is hidden, except the three climate
 *     rows (Climate Ctrl, Tube Temp, Humidity Level), which the factory shows when a heated tube or a humidifier
 *     is attached; the "Comfort" header is hidden too, so those rows come right below Flow;
 *   - the therapy: a flow servo. The pressure of the factory CPAP mode is moved every pass so that the total
 *     flow measured by the device stays at the Flow setting, between a floor and a ceiling.
 *
 * How the mode is stored
 *   HFT is never stored as a Mode value. It is Mode = CPAP (0) plus one persistent variable, HFT_VAR, which holds
 *   the flag and the setting together: 100 + flow means "HFT on, this flow"; a value below 100 means "HFT off"
 *   (the flow last used, or whatever the variable held before this package: it was a reminder period of 1 to 24).
 *   The image this package is applied on has one free persistent numeric variable left, so the flag and the flow
 *   share it.
 *
 * Entry points
 *   hft_hook_mode         0x08062058  creation of the Mode row (chained): the row and its option set get tables of
 *                                     this package that call the ones the input image used
 *   hft_hook_mask         0x08062414  append of the Mask row (chained): the Flow row is appended before it
 *   hft_hook_accessories  0x0806268E  append of the "Accessories" header: the rows appended so far, after Mode,
 *                                     are given a visibility method that hides them in HFT
 *   hft_cpap_step         pointer at 0x080F88D8 (pass routine of the factory CPAP module): the flow servo
 *   hft_timer_elapsed     pointer at 0x080F9DCC ("has this time passed?" of the timers of the humidifier state
 *                         machine): in HFT the cool-down after therapy lasts 90 minutes instead of 30 (drying)
 *
 * Nothing here runs differently while HFT is off: every routine first calls what was there and returns.
 */
typedef unsigned int u32;
typedef unsigned char u8;

/* firmware */
extern void *fw_malloc(u32 size);                                   /* 0x08063D5C */
extern void fw_add_item(void *list, void *item);                    /* 0x08064E8C */
extern void *fw_inplace_ctor(void *item, int var_id, int flag);     /* 0x0806645C: row for a variable edited in place */
extern int fw_item_update_visible(void *item);                      /* 0x0806E4C8: entry 12 of the row classes */
extern void fw_item_set_flag(void *item, int mask, int on);         /* 0x0806E4B2 */
extern int fw_item_text(void *item, char *buf, int size);           /* 0x08066500: entry 25 of the in-place class */
extern int fw_variable_get(int var_id);                             /* 0x08066FC6 */
extern void fw_variable_set(int var_id, int value);                 /* 0x08066E7E */
extern const char *fw_string(short *id);                            /* 0x0806D09E: the text of a string id in the language in use
                                                                        (0x0806D0CA, right after it, always gives the English text) */
extern void fw_alert_raise(int n);                                  /* 0x0806A3F8: sets bit n of the alert variable RYS; 1 = "Tubing blocked, check your tubing" */
extern int fw_ivars[];                                              /* 0x2000E750: therapy variables, integer view */

/* what the input image had at the points this package takes (resolved by the build) */
extern void **hft_chain_mode(int var_id, int flag);
extern void hft_chain_mask(void *list, void *item);
extern void hft_chain_acc(void *list, void *item);
extern void hft_chain_cpap(void *module);
extern int hft_chain_timer(void *timer, u32 limit_ms);
extern void hft_prev_set_load(void *set);
extern int hft_prev_set_commit(void *set);
extern int hft_prev_mode_text(void *item, char *buf, int size);
extern const void *const hft_prev_set_vt[];
extern const void *const hft_prev_mode_vt[];

#define IV (fw_ivars)
#define FV ((float *)(fw_ivars + 0x7E))

/* settings variables */
#define VAR_MODE      0x020D
#define MODE_CPAP     0
#define VAR_HFT       HFT_VAR  /* from the build: the free persistent numeric variable (0x009B) */
#define VAR_EPR       0x0232   /* EPR: 0 = Off */
#define VAR_RAMP      0x0240   /* Ramp Time: 0 = Off */
#define VAR_KPAP      0x023D   /* KPAP (KairosPAP package): 0 = Off */
#define VAR_CLIMATE   0x0223
#define VAR_TUBE_C    0x005A
#define VAR_TUBE_F    0x005B
#define VAR_HUMIDITY  0x0059
#define VAR_TARGET_VA 0x01ED   /* iVAPS: Target Va (the head of the block of four rows) */
#define VAR_RO_FIRST  0x014C   /* iVAPS: the read-only rows of the block, MV, Vt and Vt/kg ... */
#define VAR_RO_LAST   0x014E   /* ... 0x014C to 0x014E */

#define FLOW_MIN      15
#define FLOW_MAX      40
#define FLOW_DEFAULT  25
#define HFT_ON        100      /* stored value = HFT_ON + flow while the mode is HFT */

/* therapy variables */
#define IV_TIME       0x00     /* pass counter, 10 ms per count */
#define IV_STATE      0x08     /* free in the running mode CPAP: state word of the servo */
#define IV_FILT       0x41     /* free in the running mode CPAP: filtered flow (a float kept in an integer slot) */
#define FV_FLOW_RAW   0x03     /* total flow measured by the device, L/min */
#define FV_TARGET     0x28     /* pressure target of the mode; the factory ramp moves the therapy pressure towards it */
#define FV_BASE       0x2D     /* therapy pressure (what the factory ramp writes); the factory final command starts from it */
#define FV_PRESSURE   0x21     /* free in the running mode CPAP: pressure target of the servo */

/* flow servo */
#define P_FLOOR       2.0f     /* cmH2O */
#define P_CEILING     25.0f    /* cmH2O: maximum operating pressure */
#define KI            0.15f    /* cmH2O per second for each L/min of error */
#define RATE          0.5f     /* cmH2O per second: largest change of the target */
#define TAU_PASSES    100.0f   /* 1 s: smoothing of the measured flow */
#define RESTART_GAP   50u      /* passes without a call after which the servo starts again */
#define MAGIC         0x48u    /* "H" in the top byte of the state word */
#define BLOCK_FLOW    0.5f     /* blocked tube: the target at the ceiling and less than this part of the flow asked for ... */
#ifndef BLOCK_TICKS
#define BLOCK_TICKS   16u      /* ... for this many periods of 1.28 s (20 s) */
#endif
#ifndef BLOCK_AT
#define BLOCK_AT      (P_CEILING - 0.05f)   /* "at the ceiling" (a test build lowers it: the emulator has no airflow model) */
#endif

static int hft_value(void)
{
	return fw_variable_get(VAR_HFT);
}

static int hft_on(void)
{
	return hft_value() >= HFT_ON && fw_variable_get(VAR_MODE) == MODE_CPAP;
}

/* the flow in a stored value, inside the range of the setting */
static int flow_of(int v)
{
	if (v >= HFT_ON)
		v -= HFT_ON;
	if (v < FLOW_MIN)
		v = v <= 0 ? FLOW_DEFAULT : FLOW_MIN;
	if (v > FLOW_MAX)
		v = FLOW_MAX;
	return v;
}

/* ---------------------------------------------------------------------------------------------------------------
 * Menu
 * ------------------------------------------------------------------------------------------------------------- */
#define ITEM_ID(item)    (*(short *)((u8 *)(item) + 0x0A))   /* variable of a row; text of a header */
#define ITEM_FLAGS(item) (*((u8 *)(item) + 0x10))
#define ITEM_VALUE(item) (*(int *)((u8 *)(item) + 0x18))     /* value being shown or edited (in-place rows) */
#define VISIBLE(item)    ((ITEM_FLAGS(item) >> 4) & 1)
#define ACC_CUR(set)     (((u8 *)(set) + 4)[0x15])           /* option being shown by the option set of the Mode row */

static void put_string(char *buf, int size, short id)
{
	const char *s = fw_string(&id);
	int n;

	for (n = 0; n < size - 1 && *s; n++)
		buf[n] = *s++;
	buf[n] = 0;
}

/* The option set of the Mode row. Entry 2 loads the stored mode into "the option being shown", entry 3 stores it.
 * MODE_HFT (the number of the new option, also its position on the page) is never stored. */
static void hft_set_load(void *set)
{
	hft_prev_set_load(set);
	if (ACC_CUR(set) == MODE_HFT) {                         /* must never be stored: put it right */
		fw_variable_set(VAR_MODE, MODE_CPAP);
		fw_variable_set(VAR_HFT, HFT_ON + flow_of(hft_value()));
	} else if (ACC_CUR(set) == MODE_CPAP && hft_value() >= HFT_ON) {
		ACC_CUR(set) = MODE_HFT;
	}
}

static int hft_set_commit(void *set)
{
	u8 shown = ACC_CUR(set);
	int v = hft_value();
	int r;

	if (shown == MODE_HFT) {
		ACC_CUR(set) = MODE_CPAP;
		r = hft_prev_set_commit(set);
		ACC_CUR(set) = shown;
		fw_variable_set(VAR_HFT, HFT_ON + flow_of(v));
		/* nothing else may move the pressure in this mode: the rows of these settings are hidden */
		if (fw_variable_get(VAR_EPR) != 0)
			fw_variable_set(VAR_EPR, 0);
		if (fw_variable_get(VAR_RAMP) != 0)
			fw_variable_set(VAR_RAMP, 0);
#if HAS_KPAP
		if (fw_variable_get(VAR_KPAP) != 0)
			fw_variable_set(VAR_KPAP, 0);
#endif
	} else {
		r = hft_prev_set_commit(set);
		if (v >= HFT_ON)
			fw_variable_set(VAR_HFT, flow_of(v));   /* off, the flow is remembered */
	}
	return r;
}

/* Copies of the tables the input image uses for the option set and for the Mode row. The build fills every word
 * that is 0 here from those tables and checks the result. */
const void *const hft_set_vtable[2 + 14] = {
	[2 + 2] = (void *)hft_set_load, [2 + 3] = (void *)hft_set_commit,
};

static int hft_mode_text(void *item, char *buf, int size)
{
	int r = hft_prev_mode_text(item, buf, size);

	if (hft_on())
		put_string(buf, size, STR_MODE_HFT);
	return r;
}

const void *const hft_mode_vtable[2 + 31] = {
	[2 + 25] = (void *)hft_mode_text,
};

/* 0x08062058: the call that creates the Mode row. */
void **hft_hook_mode(int var_id, int flag)
{
	void **item = hft_chain_mode(var_id, flag);

	if (item && item[0] == (void *)hft_prev_mode_vt) {
		void **page = (void **)item[5];
		void **set = (void **)page[3];

		if (set[0] == (void *)hft_prev_set_vt) {
			set[0] = (void *)(hft_set_vtable + 2);
			item[0] = (void *)(hft_mode_vtable + 2);
		}
	}
	return item;
}

/* The Flow row: an object of the factory class for a variable edited in place (constructor 0x0806645C, table
 * 0x080F2BB8) with the entries 12 and 25 replaced. Shown only in HFT. */
static int hft_flow_update_visible(void *item)
{
	int before = VISIBLE(item);
	int v = hft_value();

	if (v >= HFT_ON && fw_variable_get(VAR_MODE) != MODE_CPAP)  /* Mode changed by something other than the Mode page */
		fw_variable_set(VAR_HFT, flow_of(v));
	fw_item_update_visible(item);
	if (!hft_on())
		fw_item_set_flag(item, 0x10, 0);
	return VISIBLE(item) != before;
}

/* Entry 25 draws the value (the factory routine formats the word at offset 0x18 of the row, the value being shown
 * or edited). The row shows the flow, 100 less than the value; and since the variable can also hold values below
 * 100 + the lowest flow, the value being edited is held at that limit here, before every drawing. The upper limit
 * is the maximum of the variable itself. */
static int hft_flow_text(void *item, char *buf, int size)
{
	int v = ITEM_VALUE(item);
	int r;

	if (v < HFT_ON + FLOW_MIN)
		v = HFT_ON + FLOW_MIN;
	ITEM_VALUE(item) = v - HFT_ON;
	r = fw_item_text(item, buf, size);
	ITEM_VALUE(item) = v;
	return r;
}

const void *const hft_flow_vtable[2 + 31] = {
	[2 + 12] = (void *)hft_flow_update_visible, [2 + 25] = (void *)hft_flow_text,
};

/* 0x08062414: the Mask row is about to be appended. */
void hft_hook_mask(void *list, void *mask_item)
{
	void **item = (void **)fw_malloc(0x1C);

	if (item) {
		fw_inplace_ctor(item, VAR_HFT, 0);
		item[0] = (void *)(hft_flow_vtable + 2);
		fw_add_item(list, item);
	}
	hft_chain_mask(list, mask_item);
}

/* Hiding the other rows. Entry 11 of a row's table tells whether the row is visible and entry 12 refreshes that
 * and tells whether it changed; entry 12 is called for every row when the list is refreshed. A row to be hidden in
 * HFT gets a copy of the table it has (made here, one copy for each different table):
 *   rows of a variable   entry 11 reads the "visible" bit of the row, entry 12 sets it from the variable: the copy
 *                        has entry 12 replaced by a routine that calls the old one and then clears the bit in HFT;
 *   section header       entry 11 is "always visible" and entry 12 does nothing: the copy has both replaced.
 * The copy keeps, in its two header words, the entry 12 it replaced and (header) what entry 11 answered last. */
#define TABLE_WORDS   40                                    /* 2 header words and 38 entries: more than any row class has */
#define HEADER_TABLE  ((void *)0x080F41F4)                  /* what a section header has at offset 0 (its table) */
#define TEXT_COMFORT  0x26
#define MAX_TABLES    14

static int hft_row_update_visible(void *item)
{
	void **vt = *(void ***)item;
	int (*prev)(void *) = (int (*)(void *))vt[-2];
	int before = VISIBLE(item);

	prev(item);
	if (hft_on())
		fw_item_set_flag(item, 0x10, 0);
	return VISIBLE(item) != before;
}

static int hft_header_visible(void *item)
{
	(void)item;
	return !hft_on();
}

static int hft_header_update_visible(void *item)
{
	void **vt = *(void ***)item;                    /* the copy: it lives in RAM */
	u32 now = (u32)!hft_on();
	int changed = (u32)vt[-1] != now;

	vt[-1] = (void *)now;
	return changed;
}

/* 0x0806268E: the "Accessories" header is about to be appended. list + 8: the rows; list + 0x0C: how many. */
void hft_hook_accessories(void *list, void *header)
{
	void ***rows = *(void ****)((u8 *)list + 8);
	u32 n = *(u32 *)((u8 *)list + 0x0C);
	void **seen[MAX_TABLES], **made[MAX_TABLES];
	u32 tables = 0, i, k, w;

	for (i = 0; i < n; i++)                                  /* the rows after the Mode row */
		if (rows[i][0] != HEADER_TABLE && ITEM_ID(rows[i]) == VAR_MODE)
			break;
	for (i++; i < n; i++) {
		void **row = rows[i];
		void **vt = (void **)row[0];
		int header_row = vt == (void **)HEADER_TABLE;
		short id = ITEM_ID(row);

		if (header_row ? id != TEXT_COMFORT
			       : (id == VAR_HFT || id == VAR_CLIMATE || id == VAR_TUBE_C || id == VAR_TUBE_F || id == VAR_HUMIDITY))
			continue;
		/* The iVAPS block (Target Va and the three read-only rows MV, Vt, Vt/kg) keeps its factory table. The
		 * menu package that selects those four rows as one block and previews the three values while Target Va
		 * is edited recognises its rows by the address of that table (0x080F2BB8) and by these variable numbers:
		 * with a copy in place of the table, the block and the live preview stop working. These rows are shown
		 * only in iVAPS by their own rule, so in HFT (Mode CPAP) they are hidden without any help. */
		if (!header_row && (id == VAR_TARGET_VA || (id >= VAR_RO_FIRST && id <= VAR_RO_LAST)))
			continue;
		for (k = 0; k < tables && seen[k] != vt; k++)
			;
		if (k == tables) {
			void **copy;

			if (tables == MAX_TABLES || !(copy = (void **)fw_malloc(TABLE_WORDS * 4)))
				continue;
			for (w = 0; w < TABLE_WORDS; w++)
				copy[w] = vt[(int)w - 2];
			copy[0] = vt[12];
			copy[1] = (void *)1u;
			if (header_row) {
				copy[2 + 11] = (void *)hft_header_visible;
				copy[2 + 12] = (void *)hft_header_update_visible;
			} else {
				copy[2 + 12] = (void *)hft_row_update_visible;
			}
			seen[tables] = vt;
			made[tables++] = copy + 2;
		}
		row[0] = (void *)made[k];
	}
	hft_chain_acc(list, header);
}

/* ---------------------------------------------------------------------------------------------------------------
 * Drying
 * ------------------------------------------------------------------------------------------------------------- */
/* When therapy stops with a humidifier attached, the factory state machine of the humidifier goes to its "cooling"
 * state (handler 0x080DABD8): heaters off, a gentle airflow, until 30 minutes have passed (the limit 1,800,000 ms,
 * the only use of that number in the image), then standby. The handler asks its timer through entry 3 of the
 * timer's method table. Here that question is answered for a limit of 90 minutes instead while the mode is HFT, so
 * that tube and cannula are blown dry, as the high flow devices do. Nothing else of the state machine is changed:
 * the heaters stay off as the factory leaves them, and a new therapy, a fault or the removal of the humidifier end
 * the state as before. */
#define COOLING_MS    1800000u
#define DRYING_MS     5400000u

int hft_timer_elapsed(void *timer, u32 limit_ms)
{
	if (limit_ms == COOLING_MS && hft_on())
		limit_ms = DRYING_MS;
	return hft_chain_timer(timer, limit_ms);
}

/* ---------------------------------------------------------------------------------------------------------------
 * Therapy: the flow servo
 * ------------------------------------------------------------------------------------------------------------- */
/* Pass routine of the factory CPAP module (it copies the Set Pressure into the pressure target of the mode, float
 * variable 0x28; the factory ramp then moves the therapy pressure, float variable 0x2D, towards that target, and
 * the factory final command starts from the therapy pressure and adds its own limit). In HFT the pressure is the
 * servo's instead:
 *     error  = Flow setting - total flow (smoothed over 1 s)
 *     target = target + KI * error * dt, moved by no more than RATE * dt, held between P_FLOOR and P_CEILING
 * and it is written to BOTH variables, the target and the therapy pressure. The factory ramp of the running mode
 * CPAP cannot be left to carry the one to the other: once the pressure has reached its target, that code
 * (0x080BBCEC, helper 0x080BB4F8) raises it again only while float variable 0x26, a signal of the breath
 * analysis, is above zero, and lowers it only while that signal is not. With no breathing detected the pressure
 * never rises (seen in the emulator: the therapy pressure stayed at 3 cmH2O with the target above it). With the
 * two variables equal the factory ramp finds nothing to do, and the servo's own limit of speed is what remains.
 * A blocked cannula takes the target to the ceiling; when it has been there for 20 s with less than half the flow
 * asked for, the factory alert "Tubing blocked, check your tubing" is raised (the factory then stops therapy and
 * shows the message; OK clears it). An open circuit takes the target to the floor.
 * State: the target (float variable 0x21), the smoothed flow (integer slot 0x41) and a word (integer slot 0x08):
 * a mark, the count of the blocked-tube periods and the time of the last pass; a pause in the calls starts the
 * servo again at the floor. */
void hft_cpap_step(void *module)
{
	u32 now, w, dt, blocked;
	float flow, filt, p, step, limit;
	int setting;

	hft_chain_cpap(module);
	setting = hft_value();
	if (setting < HFT_ON || fw_variable_get(VAR_MODE) != MODE_CPAP)
		return;
	setting = flow_of(setting);
	now = (u32)IV[IV_TIME] & 0xFFFF;
	w = (u32)IV[IV_STATE];
	flow = FV[FV_FLOW_RAW];
	if (!(flow > 0.0f))                                      /* also a value that is not a number */
		flow = 0.0f;
	if (flow > 300.0f)
		flow = 300.0f;
	dt = (now - w) & 0xFFFF;
	p = FV[FV_PRESSURE];
	filt = *(float *)&IV[IV_FILT];
	blocked = (w >> 16) & 0xFF;
	if ((w >> 24) != MAGIC || dt > RESTART_GAP || !(p >= P_FLOOR) || !(p <= P_CEILING) || !(filt >= 0.0f) || !(filt <= 300.0f)) {
		p = P_FLOOR;
		filt = flow;
		dt = 0;
		blocked = 0;
	}
	if (dt) {
		float a = (float)dt / TAU_PASSES;

		if (a > 1.0f)
			a = 1.0f;
		filt += (flow - filt) * a;
		step = KI * ((float)setting - filt) * (float)dt * 0.01f;
		limit = RATE * (float)dt * 0.01f;
		if (step > limit)
			step = limit;
		if (step < -limit)
			step = -limit;
		p += step;
		if (p < P_FLOOR)
			p = P_FLOOR;
		if (p > P_CEILING)
			p = P_CEILING;
		/* blocked tube */
		if (!(p >= BLOCK_AT && filt < BLOCK_FLOW * (float)setting)) {
			blocked = 0;
		} else if (((now ^ w) & 0x80) && ++blocked >= BLOCK_TICKS) {
			blocked = 0;
			fw_alert_raise(1);
		}
	}
	FV[FV_PRESSURE] = p;
	*(float *)&IV[IV_FILT] = filt;
	IV[IV_STATE] = (int)((MAGIC << 24) | (blocked << 16) | now);
	FV[FV_TARGET] = p;
	FV[FV_BASE] = p;
}
