/* The comfort layer of the KairosPAP package: this text is copied, unchanged, from that package (src/kpap.c).
 * Do not edit: the build writes it. */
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

