/* The comfort layer of the KairosPAP package: this text is copied, unchanged, from that package (src/kpap.c).
 * Do not edit: the build writes it. */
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

