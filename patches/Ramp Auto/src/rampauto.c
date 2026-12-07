/* "Ramp Auto in every mode" for the AirCurve 10 SX567-0401 images built with airbreak-plus.
 * Source of the injected payload at 0x080FCE28. Build: src/build_payload.py (arm-none-eabi-gcc 12.2, -Os).
 *
 * Entry points:
 *   ra_onset_hook       0x080BA60A   was  bl 0x080BA654   (sleep-onset detector tick: the stable-breathing criterion)
 *   ra_settings_auto    0x080EB89E   was  mov.w r1,#-1 ; str r1,[r0] ; movs r1,#0   (Ramp Time = Auto, settings handler)
 *
 * Firmware addresses come from airbreak's patches/s10_0401_stubs.S and from this project's own decode.
 */
typedef unsigned int u32;

extern int fw_stable_breathing(void *detector);   /* 0x080BA654: factory criterion, 1 after 30 stable breaths */

/* The therapy variable tables (the firmware reaches them through 0x080A0840 / 0x080A082A, which add the index to
 * these bases; airbreak's s10_0401_stubs.S names them ivars and fvars). */
extern int fw_ivars[];                           /* 0x2000E750 */
#define IVARS fw_ivars
#define FVARS ((float *)(fw_ivars + 0x7E))        /* 0x2000E948 */

/* Therapy variables (index in the firmware's own tables). */
#define IV_TIME        0x00   /* therapy clock */
#define IV_RAMP_TIME   0x03   /* Ramp Time: 0 off, -1 Auto, else 6000 per minute */
#define IV_RAMP_END    0x0B   /* the ramp ended before its time ran out */
#define IV_ASV_STATE   0x3E   /* state of the ASV ramp (1 = rising to the start EPAP) */
#define IV_MODE        0x6F   /* therapy mode: 1 CPAP, 2 AutoSet, 3 VAuto, 4 S/ST/PAC, 6 iVAPS, 8 S/ST/PAC with Easy-Breathe, 9 ASV */
#define IV_ONSET       0x78   /* sleep onset detected */
#define IV_STABLE      0x79   /* detector: count of stable breaths */
#define IV_UNSTABLE    0x7A   /* detector: count of unstable breaths (the slot right after IV_STABLE) */
#define FV_EPAP_MIN    0x11   /* ASV: EPAP the ramp ends at */
#define FV_START_EPAP   0x12   /* ASV: EPAP the ramp starts at */
#define FV_FLOW        0x25   /* patient flow, leak compensated (L/min) */
#define FV_ASV_LEVEL   0x57   /* ASV: EPAP level of the ramp */
/* Slots of the same tables that no code of the image uses; they hold the state of the flow detector. */
#define IV_T_INSP      0x08   /* clock at the start of the current breath (0 = none yet) */
#define IV_AVERAGES    0x41   /* low half: average breath period; high half: average breath volume */
#define FV_BREATH      0x21   /* as an integer: bit 31 inspiring, bits 0..30 volume accumulated in this breath */

#define PER_CMH2O     6000    /* clock units per cmH2O at 1 cmH2O per minute */
#define PAUSE         1300    /* no new breath for this long: start counting again (factory value) */
#define NEED_STABLE   31      /* factory value: 30 stable breaths */
#define MAX_UNSTABLE  6       /* factory value */
#define FLOW_IN       3       /* L/min: above this an inspiration has started */
#define FLOW_OUT      (-3)    /* L/min: below this the inspiration is over */

/* The ASV ramp module (singleton at 0x200179EC): only the field this code reads or writes. */
struct asv_ramp {
	void *methods;
	u32 unused[2];
	int countdown;             /* +0x0C: clock units left of the ramp; the EPAP level reaches the EPAP when it runs out */
};
#define ASV_RAMP ((struct asv_ramp *)(fw_ramp_timer_left + 0x9B))   /* 0x200179EC */
/* The ramp timer module (singleton at 0x20017774): +0x0C is what is left of the ramp window. */
extern int fw_ramp_timer_left[];                 /* 0x20017780 */
#define TIMER_LEFT (fw_ramp_timer_left[0])

/* |value - average| <= average / 2^shift */
static int near(int value, int average, int shift)
{
	int d = value - average;
	if (d < 0) d = -d;
	return (d << shift) <= average;
}

/* 0x080BA60A: the detector tick asks "30 stable breaths?". The factory answer is kept. In the modes where the
 * firmware does not produce the breath-by-breath data that answer needs (4, 5, 6 and 9) a criterion on the flow
 * signal answers instead, with the bookkeeping of the factory one: the count of stable breaths starts again
 * after a pause and once six unstable breaths have been seen. A breath is stable when its period is within
 * 12.5 % and its volume within 25 % of their running averages. Runs once per pass of the therapy loop while
 * Ramp Time is Auto.
 * In ASV (mode 9) the answer is not passed on: the ramp there belongs to another module, which only knows a
 * timed ramp and, with Auto, is given the 30-minute window as its time (ra_settings_auto). This routine keeps
 * its EPAP level at the start EPAP until sleep onset or until the time left is only what a ramp at 1 cmH2O per
 * minute needs, and then gives it that time. */
int ra_onset_hook(void *detector)
{
	int *I = IVARS;
	float *F = FVARS;
	int *count = &I[IV_STABLE];
	int now, t, mode, onset = fw_stable_breathing(detector);
	u32 b;
	int flow;

	if (onset)
		return onset;
	mode = I[IV_MODE];
	if (mode != 9 && (mode < 4 || mode > 6))
		return onset;

	now = I[IV_TIME];
	t = I[IV_T_INSP];
	b = ((u32 *)F)[FV_BREATH];
	flow = (int)F[FV_FLOW];                          /* whole L/min are enough here */
	if (t && (u32)(now - t) >= PAUSE) {              /* pause, or left over from an earlier session */
		t = 0; b = 0; I[IV_AVERAGES] = 0; count[0] = 0; count[1] = 0;
	}
	if ((int)b >= 0) {
		if (flow > FLOW_IN) {                        /* a new inspiration starts: the previous breath is complete */
			if (t) {
				u32 a = (u32)I[IV_AVERAGES];
				int ap = a & 0xFFFF, av = a >> 16;
				int period = now - t, volume = b >> 2;
				if (ap) {
					if (near(period, ap, 3) && near(volume, av, 2))
						count[0]++;
					else if (++count[1] >= MAX_UNSTABLE)
						count[0] = 0;
					period = ap + ((period - ap) >> 2);
					volume = av + ((volume - av) >> 2);
				}
				I[IV_AVERAGES] = period | (volume << 16);
			}
			t = now;                                 /* (a breath that starts at clock 0 is not counted) */
			b = 0x80000000u;
		}
	} else {
		if (flow > 0)
			b += flow;
		if (flow < FLOW_OUT)
			b &= 0x7FFFFFFF;
	}
	I[IV_T_INSP] = t;
	((u32 *)F)[FV_BREATH] = b;
	onset = count[0] >= NEED_STABLE;
	if (mode != 9)
		return onset;

	if (ASV_RAMP->countdown <= 2) {
		I[IV_RAMP_END] = 1;                          /* ramp finished: lets the ramp timer close the window */
	} else if (I[IV_ONSET] != 1) {                   /* in ASV this flag means "the ramp has been started" */
		int need = (int)((F[FV_EPAP_MIN] - F[FV_ASV_LEVEL]) * (float)PER_CMH2O);
		if (onset || TIMER_LEFT <= need) {
			I[IV_ONSET] = 1;
			if (ASV_RAMP->countdown > need)
				ASV_RAMP->countdown = need;
		} else if (I[IV_ASV_STATE] != 1) {
			F[FV_ASV_LEVEL] = F[FV_START_EPAP];      /* wait at the start EPAP */
		}
	}
	return 0;
}

/* 0x080EB89E: Ramp Time = Auto in the settings handler; r0 = &ivars[IV_RAMP_TIME]. The factory code stores -1
 * there and 0 in the timed ramp time, which is the only ramp time the ASV ramp and the ramp timer in ASV mode
 * read. Returns with r1 = the 30-minute window (180000), which the caller stores as the timed ramp time. */
__attribute__((naked)) void ra_settings_auto(void)
{
	__asm__("mov.w r1, #-1\n"
	        "str r1, [r0]\n"
	        "movs r1, #0x2C\n"
	        "lsls r1, r1, #12\n"            /* 0x2C000 */
	        "subs r1, #0xE0\n"              /* 0x2BF20 = 180000 */
	        "bx lr\n");
}
