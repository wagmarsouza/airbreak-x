/* "KPAP" (KairosPAP-style comfort layer) for the AirCurve 10 SX567-0401 ASV images built with airbreak-plus.
 * Source of the injected payload at 0x0803F400 (factory-erased flash in the upper part of the configuration block).
 * Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os, hard float).
 *
 * Entry points:
 *   kp_pressure_final  pointer at 0x080F93D0  was  0x080BC993 (the routine that forms the final pressure command, every
 *                                                  pass, in every therapy mode)
 *   kp_menu_hook       call at 0x08062414     was  bl <append of the Mask item in the clinical Settings list>
 *   kp_epr_step        pointer at 0x080F886C  was  0x080BC081 (pass routine of the factory expiratory relief module):
 *                                                  tells the SD card record how low the pressure goes in a breath
 *
 * The comfort layer is a port of the reference model in the study package "KPAP_reconstrucao_modular_v2"
 * (src/paplab/kpap.py and respiration.py): pressure target = base pressure - relief, the relief being built from two
 * drops during inspiration and given back before the end of expiration. What that study takes from publications and
 * what is its own assumption is stated there and repeated in the README of this patch.
 *
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and common_code.h and from this project's own decode.
 */
typedef unsigned int u32;

extern void fw_pressure_final(void *module);         /* 0x080BC992 pressure_limit_max_difference */
extern void fw_epr_step(void *module);               /* 0x080BC080 pass routine of the factory EPR module */
extern int fw_variable_get(int var_id);              /* 0x08066FC6 variable_get_by_id */
extern void fw_add_item(void *list, void *item);     /* 0x08064E8C scrollbar_add_item */
extern void *fw_text_or_float(int var_id, int arg);  /* 0x08065D54 item bound to a g[8] option variable */
extern void kp_chain(void *list, void *item);        /* previous target of the hooked Mask call */
extern int fw_ivars[];                               /* 0x2000E750 therapy integer variables; the floats start 0x7E words above */

#define IV (fw_ivars)
#define FV ((float *)(fw_ivars + 0x7E))
#define FW ((u32 *)(fw_ivars + 0x7E))

#define KPAP_VAR 0x023D   /* reclaimed reminder variable RXM: 0 = Off, 1 = On */
#define MOP_VAR  0x020D   /* Mode setting: 0 = CPAP, 1 = AutoSet, 2 = APAP, ... 11 = AutoSet for Her */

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

/* constants of the reference model, times in passes of 10 ms */
#define FLOOR_CM        5.0f    /* no relief below this pressure (published) */
#define MAX_RELIEF_CM   5.0f
#define FLOW_THRESHOLD  1.3f    /* L/min, phase hysteresis */
#define PEAK_FRACTION   0.85f   /* a peak is recognised when the flow has fallen to this fraction of the phase maximum */
#define PEAK_DWELL      18      /* 0.18 s */
#define MIN_PHASE       28      /* 0.28 s */
#define NO_FLOW_TIMEOUT 270     /* 2.7 s */
#define FIRST_RAMP      20      /* 0.20 s */
#define SECOND_RAMP     30      /* 0.30 s */
#define REC_START_PCT   50      /* recovery starts at 50 % of the predicted expiration ... */
#define REC_SPAN        0.36f   /* ... and nominally lasts until 86 % of it */
#define MIN_RECOVERY    16      /* 0.16 s */
#define TE_INITIAL      250     /* 2.5 s */
#define TE_MIN          35      /* 0.35 s */
#define TE_MAX          1000    /* 10 s */
#define TE_SMOOTHING    0.30f
#define LEARN_RATE      0.25f
#define LEARN_MARGIN    0.14f   /* s */
#define SCALE_ONE       2047    /* duration scale 1.0; scale = 0.5 + n / 4095, n = 0 .. 4095 */
#define RESTART_GAP     50      /* passes without a call after which the state starts again */

enum { PH_UNKNOWN, PH_INSP, PH_EXP };
enum { ST_BASE, ST_FIRST, ST_SECOND, ST_EARLY_EXP, ST_RECOVERY };

static float smoothstep(float x)
{
	if (x <= 0.0f)
		return 0.0f;
	if (x >= 1.0f)
		return 1.0f;
	return x * x * (3.0f - 2.0f * x);
}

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

/* One pass of the breath tracker and of the comfort layer. Returns the relief in cmH2O for this pass.
 * State, packed in the three scratch words:
 *   w0  bits 0-10 last pass seen | 11-20 passes in the phase | 21-22 phase | 23-25 stage | 26 peak of the phase seen
 *       | 27-31 passes since the inspiratory peak + 1 (0 = no peak)
 *   w1  bits 0-12 largest flow of the phase (1/64 L/min) | 13-21 passes without flow | 22-31 predicted expiration time
 *   w2  bits 0-9 passes since the recovery started | 10-19 recovery duration (0 = none) | 20-31 duration scale */
static float kp_step(u32 now, float flow, float base)
{
	u32 w0 = (u32)IV[IV_W0], w1 = (u32)IV[IV_W1], w2 = FW[FV_W2];
	u32 dt = (now - w0) & 0x7FF;
	u32 tphase = (w0 >> 11) & 0x3FF, phase = (w0 >> 21) & 3, stage = (w0 >> 23) & 7, peak = (w0 >> 26) & 1, tpeak = w0 >> 27;
	u32 maxflow = w1 & 0x1FFF, noflow = (w1 >> 13) & 0x1FF, te = w1 >> 22;
	u32 rec_t = w2 & 0x3FF, rec_dur = (w2 >> 10) & 0x3FF, scale = w2 >> 20;
	float a, b, relief, mag;
	u32 q;
	int insp_onset = 0;

	if (dt > RESTART_GAP || phase > PH_EXP || stage > ST_RECOVERY || te < TE_MIN || te > TE_MAX ||
	    (stage == ST_RECOVERY && rec_dur == 0)) {      /* long gap, or the words do not hold a state of this layer */
		tphase = 0; phase = PH_UNKNOWN; stage = ST_BASE; peak = 0;
		maxflow = 0; tpeak = 0; noflow = 0; te = TE_INITIAL;
		rec_t = 0; rec_dur = 0; scale = SCALE_ONE;
		dt = 1;
	}
	/* clocks */
	tphase += dt; if (tphase > 0x3FF) tphase = 0x3FF;
	noflow += dt; if (noflow > 0x1FF) noflow = 0x1FF;
	if (tpeak && stage != ST_RECOVERY) { tpeak += dt; if (tpeak > 0x1F) tpeak = 0x1F; }
	if (rec_dur) { rec_t += dt; if (rec_t > 0x3FF) rec_t = 0x3FF; }

	two_drops(base, &a, &b);
	mag = flow < 0.0f ? -flow : flow;
	q = (u32)(mag * 64.0f + 0.5f); if (q > 0x1FFF) q = 0x1FFF;

	if (!(mag == mag)) {                                   /* not a number: no usable signal */
		phase = PH_UNKNOWN; stage = ST_BASE; rec_dur = 0;
	} else {
		int lost = 0;

		if (mag >= FLOW_THRESHOLD)
			noflow = 0;
		else if (phase != PH_UNKNOWN && noflow > NO_FLOW_TIMEOUT)
			lost = 1;
		if (lost) {                                        /* breathing lost: full pressure */
			phase = PH_UNKNOWN; stage = ST_BASE; rec_dur = 0;
		} else if (phase == PH_UNKNOWN) {
			if (flow > FLOW_THRESHOLD) {
				phase = PH_INSP; insp_onset = 1;
			} else if (flow < -FLOW_THRESHOLD) {
				phase = PH_EXP; tphase = 0; maxflow = q; peak = 0;
			}
		} else if (phase == PH_INSP) {
			if (q > maxflow) maxflow = q;
			if (!peak && tphase >= PEAK_DWELL && flow > 0.0f && flow <= (float)maxflow * (PEAK_FRACTION / 64.0f)) {
				peak = 1;
				if (stage == ST_FIRST && base > FLOOR_CM) { tpeak = 1; stage = ST_SECOND; }
			}
			if (flow < -FLOW_THRESHOLD && tphase >= MIN_PHASE) {
				phase = PH_EXP; tphase = 0; maxflow = q; peak = 0;
				if (base > FLOOR_CM) stage = ST_EARLY_EXP;
			}
		} else {
			if (q > maxflow) maxflow = q;
			if (!peak && tphase >= PEAK_DWELL && flow < 0.0f && mag <= (float)maxflow * (PEAK_FRACTION / 64.0f))
				peak = 1;
			if (flow > FLOW_THRESHOLD && tphase >= MIN_PHASE) {
				if (tphase >= TE_MIN && tphase <= TE_MAX)
					te = (u32)((1.0f - TE_SMOOTHING) * (float)te + TE_SMOOTHING * (float)tphase + 0.5f);
				phase = PH_INSP; insp_onset = 1;
			}
		}
		if (insp_onset) {
			tphase = 0; maxflow = q; peak = 0;
			if (base > FLOOR_CM) {
				if (rec_dur) {                             /* adapt the recovery duration to where the last one ended */
					float s = 0.5f + (float)scale * (1.0f / 4095.0f);

					s += LEARN_RATE * ((float)((int)rec_t - (int)rec_dur) * 0.01f - LEARN_MARGIN);
					if (s < 0.5f) s = 0.5f;
					if (s > 1.5f) s = 1.5f;
					scale = (u32)((s - 0.5f) * 4095.0f + 0.5f);
				}
				tpeak = 0; rec_t = 0; rec_dur = 0;
				stage = ST_FIRST;
			}
		}
	}
	if (base <= FLOOR_CM) {
		stage = ST_BASE;
	} else {
		if (stage == ST_EARLY_EXP && phase == PH_EXP && peak && tphase * 100 >= te * REC_START_PCT) {
			float d = REC_SPAN * (float)te * (0.5f + (float)scale * (1.0f / 4095.0f));

			rec_dur = (u32)(d + 0.5f);
			if (rec_dur < MIN_RECOVERY) rec_dur = MIN_RECOVERY;
			if (rec_dur > 0x3FF) rec_dur = 0x3FF;
			rec_t = 0;
			stage = ST_RECOVERY;
		}
		if (stage == ST_RECOVERY && rec_t >= rec_dur)
			stage = ST_BASE;
	}

	relief = 0.0f;
	if (stage == ST_FIRST) {
		relief = a * smoothstep((float)tphase * (1.0f / FIRST_RAMP));
	} else if (stage != ST_BASE) {
		float first = stage == ST_SECOND ? a * smoothstep((float)tphase * (1.0f / FIRST_RAMP)) : a;
		float second = tpeak ? b * smoothstep((float)(tpeak - 1) * (1.0f / SECOND_RAMP)) : 0.0f;

		relief = first + second;
		if (stage == ST_RECOVERY)
			relief *= 1.0f - smoothstep((float)rec_t / (float)rec_dur);
	}
	if (relief > a + b)
		relief = a + b;

	IV[IV_W0] = (int)((now & 0x7FF) | (tphase << 11) | (phase << 21) | (stage << 23) | (peak << 26) | (tpeak << 27));
	IV[IV_W1] = (int)(maxflow | (noflow << 13) | (te << 22));
	FW[FV_W2] = rec_t | (rec_dur << 10) | (scale << 20);
	return relief;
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

/* Pass routine of the factory expiratory relief (EPR) module, every pass of 10 ms. The factory routine runs first and
 * unchanged; it writes the "expiratory pressure" (float variable 0x91) that the SD card record puts on its EprPress
 * line: the lowered target while EPR acts, the therapy pressure otherwise. With KPAP giving relief (setting On, Mode
 * CPAP or AutoSet, breathing phase known) that value is lowered by the largest relief KPAP gives at this pressure,
 * min(5, pressure - 5), never below 5 cmH2O, so that the card shows the pressure difference. Nothing reads that
 * variable to control pressure (readers: 0x080D06F8 card record, 0x080BD9EC lowest pressure of the breath, the
 * summary object built at 0x080E2396). Kept in a section of its own, after everything else of the payload. */
__attribute__((section(".kptail"))) void kp_epr_step(void *module)
{
	fw_epr_step(module);
	if ((u32)IV[IV_MODE] - 1 <= 1 && ((u32)IV[IV_W0] & (3u << 21)) && fw_variable_get(KPAP_VAR) == 1 &&
	    (u32)fw_variable_get(MOP_VAR) <= 1) {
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
