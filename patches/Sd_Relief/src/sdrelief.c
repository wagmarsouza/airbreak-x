/* "Relief on the card" for the AirCurve 10 SX567-0401 ASV images that carry the APAP Lowenstein and KairosPAP packages.
 * Source of the injected payload at 0x0803BE00 (factory-erased flash below the area of the Mode APAP F&P package).
 * Build: build_sdrelief.py (arm-none-eabi-gcc 12.2, -Os, hard float).
 *
 * What it is for. The detail file of the SD card (the "PLD" record, one value every 2 s) has two pressure lines in
 * the running modes CPAP and AutoSet: "Press.2s" (variable 0x0043) and "EprPress.2s" (variable 0x0042). The factory
 * routine 0x080D06F8 fills them from two therapy variables: the therapy pressure (float variable 0x2D) and the
 * expiratory pressure (float variable 0x91). Only the factory expiratory relief routine (EPR, 0x080BC080) writes the
 * second one: the lowered expiratory target while EPR is acting, the therapy pressure otherwise.
 *   softPAP (APAP Lowenstein package) keeps the factory EPR in its "off" state and writes the relief itself;
 *   KPAP (KairosPAP package) takes its relief from the final pressure command, after everything else.
 * Neither told the factory code about the lower pressure, so the card showed the two lines equal. The mask pressure
 * line ("MaskPress.2s") and the fast pressure signal always showed the real pressure.
 *
 * Entry point
 *   sr_epr_step   pointer at 0x080F886C (pass routine of the factory EPR module, every pass of 10 ms); what the
 *                 pointer held (the routine of the APAP Lowenstein package, which calls the factory one) runs first
 *                 and is not changed.
 * After it, and only in the running modes CPAP and AutoSet, the expiratory pressure variable is lowered to the lowest
 * pressure the relief in use reaches in a breath:
 *   softPAP   therapy pressure - depth of the level (the table of the APAP Lowenstein package), while that package
 *             is following the breathing;
 *   KPAP      a further min(5, therapy pressure - 5) cmH2O, never below 5, while KPAP is following the breathing.
 * Nothing else is written. Float variable 0x91 is read only by routines that record or summarise (0x080D06F8 for the
 * card, 0x080BD9EC for the per-breath lowest pressure, the summary object built at 0x080E2396): the pressure
 * delivered is, pass for pass, the one of the input image.
 */
typedef unsigned int u32;

extern int fw_variable_get(int var_id);              /* 0x08066FC6 variable_get_by_id */
extern void sr_chain_epr(void *module);              /* what the pointer at 0x080F886C held */
extern int fw_ivars[];                               /* 0x2000E750 therapy integer variables; the floats start 0x7E words above */

#define IV (fw_ivars)
#define FV ((float *)(fw_ivars + 0x7E))

/* settings */
#define VAR_MODE        0x020D   /* Mode: 0 = CPAP, 1 = AutoSet, 2 = APAP, 11 = AutoSet for Her */
#define VAR_SOFTPAP     0x023A   /* APAP Lowenstein: 0 = On, 1 = Off */
#define VAR_SOFTPAP_LVL 0x023B   /* APAP Lowenstein: options "1", "2", "3" = values 0, 1, 2 */
#define VAR_KPAP        0x023D   /* KairosPAP: 1 = On */
#define MODE_AUTOSET    1
#define MODE_APAP       2
#define MODE_AFH        11

/* therapy variables */
#define IV_MODE     0x6F   /* running mode: 1 = CPAP, 2 = AutoSet / APAP / AutoSet for Her */
#define FV_BASE     0x2D   /* therapy pressure after the ramp, cmH2O */
#define FV_EXP      0x91   /* expiratory pressure, as the factory EPR routine reports it */
/* state words of the other packages, read only */
#define IV_SOFTPAP  0x41   /* softPAP in Mode APAP: bit 31 valid, bits 0-1 phase (0 = no breathing phase) */
#define IV_KPAP     0x08   /* KPAP in Mode CPAP and AutoSet: bits 21-22 phase (0 = no breathing phase) */
#define IV_KPAP_2   0x65   /* KPAP in Mode APAP and AutoSet for Her: the same word of its second state */

#define HPA 1.0197f        /* cmH2O per hPa */
#define SOFTPAP_FLOOR 4.0f /* APAP Lowenstein: the relief never takes the pressure below this */
#define KPAP_FLOOR    5.0f /* KairosPAP: no relief below this pressure */
#define KPAP_MAX      5.0f /* KairosPAP: largest relief */

/* Depth of the expiratory drop of softPAP: the table of the APAP Lowenstein package (level 1 -1.0 / -1.3 / -1.6 hPa,
 * levels 2 and 3 -2.0 / -2.5 / -3.0 hPa for a therapy pressure below 8, below 12 and from 12 hPa). */
static float softpap_depth(int level, float p)
{
	static const float depth[2][3] = { { 1.0f * HPA, 1.3f * HPA, 1.6f * HPA }, { 2.0f * HPA, 2.5f * HPA, 3.0f * HPA } };
	int band = p < 8.0f * HPA ? 0 : p < 12.0f * HPA ? 1 : 2;
	float d = depth[level >= 2][band];

	if (d > p - SOFTPAP_FLOOR)
		d = p - SOFTPAP_FLOOR;
	return d > 0.0f ? d : 0.0f;
}

void sr_epr_step(void *module)
{
	u32 mode, mop;
	float p, e;

	sr_chain_epr(module);
	mode = (u32)IV[IV_MODE];
	if (mode - 1 > 1)
		return;
	mop = (u32)fw_variable_get(VAR_MODE);
	p = FV[FV_BASE];
	e = FV[FV_EXP];
	if (mop == MODE_APAP && mode == 2) {
		u32 w = (u32)IV[IV_SOFTPAP];
		int level = fw_variable_get(VAR_SOFTPAP_LVL) + 1;

		if ((w >> 31) && (w & 3) != 0 && level >= 1 && level <= 3 && fw_variable_get(VAR_SOFTPAP) == 0)
			e = p - softpap_depth(level, p);
	}
	if (fw_variable_get(VAR_KPAP) == 1) {
		u32 w;

		if (mop <= MODE_AUTOSET)
			w = (u32)IV[IV_KPAP];
		else if ((mop == MODE_APAP || mop == MODE_AFH) && mode == 2)
			w = (u32)IV[IV_KPAP_2];
		else
			w = 0;
		if (((w >> 21) & 3) != 0 && p > KPAP_FLOOR && e > KPAP_FLOOR) {
			float d = p - KPAP_FLOOR;

			if (d > KPAP_MAX)
				d = KPAP_MAX;
			e -= d;
			if (e < KPAP_FLOOR)
				e = KPAP_FLOOR;
		}
	}
	if (e < FV[FV_EXP])
		FV[FV_EXP] = e;
}
