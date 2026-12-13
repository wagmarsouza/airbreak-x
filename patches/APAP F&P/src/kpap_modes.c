/* KPAP in Mode APAP and in Mode AutoSet for Her, for images that already have the KairosPAP package.
 * Second source file of the "Mode APAP F&P" payload; only the variant built on an image with KairosPAP has it.
 * It is compiled with the options of the KairosPAP package (no -ffp-contract=off, no -fsingle-precision-constant),
 * so that the relief it computes is, bit for bit, the one that package computes in Mode CPAP and Mode AutoSet.
 *
 * Entry point
 *   km_pressure_final  pointer at 0x080F93D0 (the routine that forms the final pressure command, every pass of
 *                      10 ms, in every therapy mode); in the input image it points to kp_pressure_final of the
 *                      KairosPAP package, which is called first and is not changed.
 *   km_epr_step        pointer at 0x080F886C (pass routine of the factory expiratory relief module); what the pointer
 *                      held is called first and is not changed. It tells the SD card record how low the pressure
 *                      goes in a breath while KPAP gives relief in Mode APAP or AutoSet for Her.
 *
 * kp_pressure_final acts only while the Mode setting is CPAP (0) or AutoSet (1). Here the same comfort layer is
 * applied while the Mode setting is APAP (2) or AutoSet for Her (11), with the KPAP setting On and the machine in
 * the AutoSet running mode. The layer itself, kp_step(), is the source text of the KairosPAP package, included
 * unchanged from kpap_step.inc (the build copies it out of that package's src/kpap.c). Only the three words that
 * hold its state are others: in Mode APAP the three words KairosPAP uses belong to the APAP Lowenstein package.
 */
typedef unsigned int u32;

extern int fw_variable_get(int var_id);              /* 0x08066FC6 variable_get_by_id */
extern void km_chain_final(void *module);            /* what the pointer at 0x080F93D0 held: kp_pressure_final */
extern void km_chain_epr(void *module);              /* what the pointer at 0x080F886C held */
extern int fw_ivars[];                               /* 0x2000E750 therapy integer variables; the floats start 0x7E words above */

#define IV (fw_ivars)
#define FV ((float *)(fw_ivars + 0x7E))
#define FW ((u32 *)(fw_ivars + 0x7E))

#define KPAP_VAR 0x023D   /* KPAP setting of the KairosPAP package: 1 = On */
#define MOP_VAR  0x020D   /* Mode setting: 2 = APAP, 11 = AutoSet for Her */
#define MODE_APAP 2
#define MODE_AFH  11

/* therapy variables read */
#define IV_TIME      0x00   /* pass counter of the therapy loop, 10 ms per count */
#define IV_MODE      0x6F   /* running mode: 2 = AutoSet / APAP / AutoSet for Her */
#define FV_FLOW      0x25   /* patient flow, leak removed, L/min, positive = inspiration */
#define FV_BASE      0x2D   /* therapy pressure after the ramp, cmH2O */
#define FV_COMMAND   0x2A   /* final pressure command, cmH2O */
#define FV_EXP       0x91   /* expiratory pressure as the factory EPR routine reports it: the SD card record reads it */
/* state: three working words of the iVAPS rate module, which does not run in the AutoSet running mode. Not the
 * words of KairosPAP (integer 0x08, 0x41, float 0x21: the APAP Lowenstein package keeps its state there in Mode
 * APAP) and not the words of APAP F&P. */
#define IV_W0        0x65
#define IV_W1        0x67
#define FV_W2        (0x68 - 0x7E)   /* integer slot 0x68, addressed through the float array */
#define FV_W3        0xB6            /* fourth word (2026-11-29): another working word of the iVAPS servo */

/* One comfort layer at a time. softPAP 3 raises the pressure in inspiration and KPAP lowers it in the same
 * inspiration, and each of the two reads the flow the other one causes. From 2026-11-29 to 2026-12-05 KPAP gave
 * nothing in Mode APAP while softPAP was On, and no menu showed it. Since 2026-12-05 it is not decided here, and
 * the menu shows it. The owner's rule (2026-12-08): the last setting wins. KPAP stored On puts softPAP and EPR at
 * Off; softPAP or EPR stored On puts KPAP at Off. The APAP Lowenstein package does it for softPAP (row and
 * therapy, once this package has put Mode APAP in the record of the KPAP row) and the KairosPAP package for EPR
 * (in every Mode of that record). Here KPAP simply acts whenever its setting is On. */

#include "kpap_step.inc"

void km_pressure_final(void *module)
{
	u32 mop;

	km_chain_final(module);
	if ((u32)IV[IV_MODE] != 2)
		return;
	mop = (u32)fw_variable_get(MOP_VAR);
	if (mop != MODE_APAP && mop != MODE_AFH)
		return;
	if (fw_variable_get(KPAP_VAR) != 1)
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

/* The "expiratory pressure" (float variable 0x91) is what the SD card record puts on its EprPress line. The routines
 * called first leave there the therapy pressure, or the pressure the factory EPR or softPAP lowers it to. While KPAP
 * is following the breathing in Mode APAP or AutoSet for Her (a phase of the breath known, the state not older than
 * RESTART_GAP passes) the value is lowered on every pass by the largest relief KPAP gives at this pressure,
 * min(5, pressure - 5), never below 5 cmH2O: one continuous line at the lowest pressure of the breath (in Mode CPAP,
 * AutoSet and APAP F&P the KairosPAP package does the same with its own state). Nothing reads that variable to
 * control pressure. */
void km_epr_step(void *module)
{
	km_chain_epr(module);
	u32 w0 = (u32)IV[IV_W0];

	if ((u32)IV[IV_MODE] == 2 && ((w0 >> 11) & 3) - 1 <= 1 && (((u32)IV[IV_TIME] - w0) & 0x7FF) <= RESTART_GAP) {      /* KPAP is following the breathing */
		u32 mop = (u32)fw_variable_get(MOP_VAR);

		if ((mop == MODE_APAP || mop == MODE_AFH) && fw_variable_get(KPAP_VAR) == 1) {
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
}
