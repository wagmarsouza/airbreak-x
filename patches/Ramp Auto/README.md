# Ramp Auto in every mode (SX567-0401, ASV image)

*Ramp Time = Auto* means: therapy starts at the start pressure, stays there until the device
detects that the patient has fallen asleep, and only then ramps up, at 1 cmH₂O per minute. If no
sleep onset is detected, the ramp is started anyway so that it ends 30 minutes after the start.

The input images already offer the value **Auto** for Ramp Time in every therapy mode (an earlier,
one-byte change, section 3.1). But the firmware only acts on it in the modes of the AutoSet family
(CPAP, AutoSet, APAP, AutoSet For Her); by the analysis of section 3.5 also in VAuto and in S with
Easy-Breathe, which this patch leaves as they are. In the other modes the value could be selected
and did not work:

| Mode | Before this patch, with Ramp Time = Auto |
|---|---|
| S, ST, T, PAC, iVAPS | waits at the start pressure for the whole window: sleep onset is never detected, the ramp only starts when the 30 minutes are about to run out |
| ASV, ASVAuto | no ramp at all: EPAP goes straight to its set value |

**This patch makes Auto work in all of them**: sleep onset is detected in every mode, and the ASV
ramp gets the wait-then-ramp behaviour.

It applies to the ASV image only. It writes nothing inside the area that airbreak-plus reserves
for its own payloads (`0x080FCF98`–`0x080FFFFE`), nor in the flash that the other packages of this
folder use.

Nothing here writes to a device. The tools only produce files. **This patch changes when the
therapy pressure rises. It was tested on a PC only (section 8); it has not been run on a device
and it has no clinical validation.**

There are two variants of the same patch, for two input images:

| Folder | Input → output | SHA-1 in → out |
|---|---|---|
| `.` | ASV base → base + Ramp Auto (`…-0401-RampAuto.bin`) | `60d7846b…` → `06bd32ccf507a4a0ac0bffd2ccfff55cefa9f15e` |
| `from_v20/` | ASV v20 → **v21** (`…_v21_…_ColPalette_PermodeLive_RampAuto.bin`) | `1cdcb7c3…` → `f5a8eb36fcfa5b746776f6fa0879e964f489d0d6` |

The base image is the output of the *Base iVAPS+AutoEPAP* package. v20 is the output of the
*Permode* package (`from_v19/`). The two variants change the same bytes with the same payload;
only the input images differ.

## Input images and credit (added 2026-12-12)

The variant `.` of this patch starts from the base image of this collection, not from a factory image, and
`apply_patch.py` refuses any input whose SHA-1 is not the expected one. From a factory image the path is:

| Step | Model | SHA-1 |
|---|---|---|
| factory SX567-0401 image (not distributed here) | | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* | ASV | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | ASV | `06bd32ccf507a4a0ac0bffd2ccfff55cefa9f15e` |

The base image is the output of **airbreak-plus**
([m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus), MIT licence), which builds on
**Airbreak** ([osresearch/airbreak](https://github.com/osresearch/airbreak)); the *Base iVAPS+AutoEPAP* package
repackages that output as a byte-exact patch and lists the airbreak-plus option set that produces it. This patch
was built and checked on that base (the sites it shares with the base are listed by `tools/check_stack.py`
where the package has that tool); a factory image patched with a smaller airbreak-plus option set was not tried.
Nothing else of this package changed on this date.

## 1. Contents of this folder

| Path | What it is |
|---|---|
| `patch.json` | The patch: 4 regions (376 bytes) with the bytes before and after |
| `apply_patch.py` | Applies, reverts or checks the patch (Python 3 standard library only) |
| `payload/rampauto_code.bin` | 364 bytes of code injected at `0x080FCE28` |
| `payload/rampauto.lst`, `payload/rampauto.sym` | Disassembly and symbol map of the payload |
| `src/rampauto.c` | Source of the payload |
| `src/build_payload.py` | Rebuilds the payload and checks it against each `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pair |
| `tools/check_readme.py` | Checks the addresses and bytes quoted in this file against the images |
| `tools/unit_test_rampauto.py` | Runs the firmware's own ramp code with the patch in Unicorn (section 8.1) |
| `tools/check_stack.py` | Checks the patch against the packages it is stacked on (section 8.3) |
| `screens/` | Emulator screenshots referred to in section 8.2 |
| `from_v20/` | The other variant: `patch.json`, `apply_patch.py`, `payload/` |

## 2. Applying the patch

```
python apply_patch.py <ASV base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The tool recognises the input by its SHA-1, checks that every patched site holds the expected
bytes, writes the new bytes, recomputes the block checksum and checks the SHA-1 of the result. If
anything does not match, nothing is written. For the v20 image use the `apply_patch.py` inside
`from_v20/`.

## 3. Background: how the firmware handles the ramp

Therapy variables are referred to by their index in the firmware's two tables: integer variables
(`ivar`, RAM `0x2000E750 + 4 × index`) and float variables (`fvar`, RAM `0x2000E948 + 4 × index`).
The therapy mode is ivar `0x6F`:

| ivar `0x6F` | Mode on the menu |
|---|---|
| 1 | CPAP |
| 2 | AutoSet, APAP, AutoSet For Her |
| 3 | VAuto |
| 4 | S, ST, T, PAC |
| 6 | iVAPS |
| 8 | S, ST, PAC with Easy-Breathe |
| 9 | ASV, ASVAuto |

(Names from airbreak's `common_code.h`; the values for AutoSet, VAuto, S, iVAPS and ASV were
read from RAM in the emulator.)

### 3.1 The setting, and the earlier one-byte change

Ramp Time on the menu is two variables: **RMA** (`0x0240`, Ramp Enable: 0 Off, 1 On, 2 Auto) and
**RMT** (`0x01EF`, minutes). The descriptor of RMA is at `0x08008980`:

```
08008980  07 00 1a 00 68 01 27 00 00 03 00 00 07 00 00 00 ff 00 00 00
```

The byte at `0x0800898C` is the mask of the options that may be selected. In the factory ASV
firmware it is `03` (Off, On); **the input images of this patch already have `07`** (Off, On,
Auto). That is the earlier, partial change: it is region `parent_ramp_auto_option_0001` of the
*Base iVAPS+AutoEPAP* package, and it only makes the value selectable. This patch does not touch
that byte; `tools/unit_test_rampauto.py` and the build check that it is `07`.

| Address | Factory | Input images of this patch | Meaning |
|---|---|---|---|
| `0x0800898C` | `03` | `07` | RMA: allowed options (bit 2 = Auto) |

### 3.2 From the setting to the therapy variables

The ramp settings handler (`0x080EB886`) turns the two settings into two therapy variables, the
same way in every mode:

```
080EB886  38 b5        push    {r3, r4, r5, lr}
080EB888  00 f0 49 f8  bl      #0x80eb91e
080EB88C  04 f1 68 00  add.w   r0, r4, #0x68
080EB890  7e f7 5a fe  bl      #0x806a548
080EB894  01 28        cmp     r0, #1
080EB896  07 d0        beq     #0x80eb8a8
080EB898  02 28        cmp     r0, #2
080EB89A  a0 68        ldr     r0, [r4, #8]
080EB89C  19 d1        bne     #0x80eb8d2
080EB89E  4f f0 ff 31  mov.w   r1, #-1
080EB8A2  01 60        str     r1, [r0]
080EB8A4  00 21        movs    r1, #0
080EB8A6  16 e0        b       #0x80eb8d6
```

and, at `0x080EB8D6`, `ldr r0, [r4, #0xc]` / `str r1, [r0]` / `pop`.

| RMA | ivar 3 (Ramp Time) | ivar `0x0F` (timed ramp time) |
|---|---|---|
| Off | 0 | 0 |
| On | minutes × 6000 | minutes × 6000 |
| Auto | −1 | 0 |

One minute is 6000 clock units; the therapy loop runs 50 times a second and counts 2 units per
pass.

### 3.3 The ramp timer

A timer module (object at RAM `0x20017774`, enter `0x080A2454`, tick `0x080A2544`) keeps the flag
"ramp in progress" (ivar `0x76`), which many parts of the therapy code read. Its counter A, at
object `+0x0C`, is the time left: ivar 3, or **180000 (30 minutes) when ivar 3 is −1**; in mode 9
it is ivar `0x0F` instead. The flag is cleared when A runs out, or earlier when the ramp reports
that it has finished (ivar `0x0B` = 1) and a minimum time has passed.

### 3.4 The generic ramp (modes 1 to 8)

The module with the method table `0x080F96D0` (enter `0x080BB5D0`, tick `0x080BB734`) produces
the ramp pressure (fvar `0x2D`) for every mode except ASV. It handles Auto itself: after taking
the pressure to the start pressure it waits (state 5 in ivar `0x1B`) and starts the ramp, at
1 cmH₂O per minute, on the rising edge of ivar `0x78` (**sleep onset detected**), or when the time
the ramp needs equals what is left of the 30-minute window.

In the emulator, with Ramp Time = Auto, AutoSet, VAuto, S and iVAPS were all found in state 5
with the window counting down. So the waiting works in all of them; what differs is whether sleep
onset is ever detected.

### 3.5 The sleep-onset detector

The detector (method table `0x080F8BD8`, enter `0x080BA3E4`, tick `0x080BA604`) is active in any
mode, but only while Ramp Time is Auto. Its tick asks two criteria; when either says yes it sets
ivar `0x78` to 1 and switches itself off:

```
080BA604  10 b5        push    {r4, lr}
080BA606  86 b0        sub     sp, #0x18
080BA608  04 46        mov     r4, r0
080BA60A  00 f0 23 f8  bl      #0x80ba654
080BA60E  18 b9        cbnz    r0, #0x80ba618
080BA610  20 46        mov     r0, r4
080BA612  00 f0 cb f8  bl      #0x80ba7ac
```

`0x080BA654` is the **stable-breathing criterion**: once per breath it looks at four
breath-by-breath measures (fvars `0xCF`, `0x97`, `0x92` + `0xA7`, `0xC7`); a breath is stable
when at least three are within their limits; 30 stable breaths mean sleep onset; the count starts
again after a pause of 1300 clock units and once six unstable breaths have been seen.
`0x080BA7AC` is a criterion on respiratory events.

Both depend on the breath-by-breath analysis of the AutoSet family. Running the enter routine of
every therapy module for every mode shows where that analysis exists:

| What the criterion needs | Produced in modes |
|---|---|
| the "new breath" event (published by `0x080A9234`) | 1, 2, 3, 8 (and the unused 7) |
| fvars `0x92`, `0x97`, `0xA7` | 1, 2, 3, 8 (and 7) |
| fvars `0xCF`, `0xC7` | 1, 2, 3, 8, 9 |
| the respiratory-event counters | 1, 2, 3, 8 |

**In modes 4, 6 and 9 the "new breath" event is never published, so the stable-breathing
criterion never runs.** That is why Auto never detected sleep in S, ST, T, PAC and iVAPS.

### 3.6 The ASV ramp (mode 9)

ASV has its own ramp module (object at RAM `0x200179EC`, enter `0x080A17C0`, tick `0x080A1940`).
It ramps an EPAP level (fvar `0x57`) from the start EPAP (fvar `0x12`) to the EPAP (fvar `0x11`):
first the level rises to the start EPAP, then, on every pass, it moves by
(EPAP − level) ÷ (countdown ÷ 2), where the countdown (object `+0x0C`) starts at ivar `0x0F` and
loses 2 per pass. It only knows this timed ramp. With Auto, ivar `0x0F` is 0 (section 3.2), so
there is no ramp: in the emulator the module was found in its "no ramp" state and the timer's
counter A at 0.

## 4. What the patched firmware does

1. **A second stable-breathing criterion, on the flow signal.** The call of the factory criterion
   in the detector tick now goes to `ra_onset_hook`. It calls the factory criterion first and
   returns its answer. Only in the modes where that criterion cannot run (4, 5, 6 and 9) it then
   applies its own, which needs nothing but the patient flow (fvar `0x25`, leak compensated),
   available in every mode:
   - a breath starts when the flow rises above +3 L/min and its inspiration ends when the flow
     falls below −3 L/min;
   - for each completed breath it has the period (start to start) and the volume (flow summed
     over the inspiration), and running averages of both (a quarter of the difference is added
     per breath);
   - a breath is **stable** when its period is within 12.5 % and its volume within 25 % of the
     averages;
   - the bookkeeping is the factory one, in the factory's own counters (ivars `0x79`, `0x7A`):
     30 stable breaths mean sleep onset; the count starts again after 1300 clock units without a
     new breath and once six unstable breaths have been seen.

   In modes 4, 5 and 6 the answer goes back to the detector tick, which sets ivar `0x78`; the
   generic ramp then starts as it does in the AutoSet modes (section 3.4). Modes 1, 2, 3 and 8
   are not affected: there the hook only passes the factory answer on.
2. **Auto for the ASV ramp.** With Auto, the settings handler now stores the 30-minute window
   (180000) as the timed ramp time, so the ASV ramp module and the ramp timer in mode 9 see a
   ramp. Left alone, that would be a 30-minute linear ramp. `ra_onset_hook`, which runs on every
   pass in mode 9 too, turns it into the Auto behaviour:
   - while waiting it keeps the EPAP level at the start EPAP (it writes the start EPAP back to
     fvar `0x57` on every pass, once the level has risen to it);
   - when the flow criterion reports sleep onset, or when the time left of the window (the ramp
     timer's counter A) is no more than what a ramp at 1 cmH₂O per minute needs, it marks the ramp
     as started (ivar `0x78` = 1, which nothing else reads in mode 9) and sets the module's
     countdown to (EPAP − level) × 6000, i.e. 1 cmH₂O per minute;
   - when the countdown has run out it sets ivar `0x0B`, so that the ramp timer clears "ramp in
     progress".

Ramp Time = Off or a number of minutes is not affected in any mode: the detector, and with it the
hook, only runs while Ramp Time is Auto, and the settings handler is only changed in its Auto
branch.

The thresholds of the flow criterion (±3 L/min, 12.5 %, 25 %, the averaging) are choices made for
this patch. They follow the structure of the factory criterion, but they are not ResMed's and they
have not been tuned or validated on patients.

## 5. Changes to the image

All addresses are flash addresses; the file offset is the address minus `0x08000000`. Every change
is in the code block.

| Address | Bytes | Region id | Before | After |
|---|---|---|---|---|
| `0x080BA60A` | 4 | `hook_onset` | `00f023f8` | `42f00dfc` |
| `0x080EB89E` | 4 | `hook_settings_auto` | `4ff0ff31` | `11f071fb` |
| `0x080EB8A2` | 4 | `settings_auto_nops` | `01600021` | `00bf00bf` |
| `0x080FCE28` | 364 | `payload_code` | `ff` × 364 | `payload/rampauto_code.bin` |

Plus the checksum of the code block (section 7). The byte at `0x0800898C` (section 3.1) is not
part of this patch because the input images already have it.

### 5.1 `0x080BA60A` — the detector hook

```
080BA60A  00 f0 23 f8  bl      #0x80ba654       ->   080BA60A  42 f0 0d fc  bl      #0x80fce28
```

r0 is the detector object, and the result comes back in r0 as before. The factory criterion is
not modified; the hook calls it.

### 5.2 `0x080EB89E` — Ramp Time = Auto in the settings handler

```
080EB89E  4f f0 ff 31  mov.w   r1, #-1          ->   080EB89E  11 f0 71 fb  bl      #0x80fcf84
080EB8A2  01 60        str     r1, [r0]         ->   080EB8A2  00 bf        nop
080EB8A4  00 21        movs    r1, #0           ->   080EB8A4  00 bf        nop
080EB8A6  16 e0        b       #0x80eb8d6
```

r0 is the address of ivar 3. `ra_settings_auto` stores −1 there, as the factory code did, and
returns with r1 = 180000; the unchanged code at `0x080EB8D6` then stores r1 as ivar `0x0F`. Only
the ASV ramp module and the ramp timer in mode 9 read ivar `0x0F`.

## 6. The payload

`payload/rampauto_code.bin` is 364 bytes at `0x080FCE28`–`0x080FCF93`.

### 6.1 Where it is

The factory image ends at `0x080FCD17`; `0x080FCD18`–`0x080FCF97` is erased in the factory image
and lies below the airbreak-plus payload area, outside its list of code caves for firmware 0401
and outside the ranges reserved for the other packages of this folder. The Col. Palette package
uses `0x080FCD18`–`0x080FCD87` and the Permode package `0x080FCD88`–`0x080FCE27`; this payload
starts right after them in both variants. After this patch 4 bytes of that range are left
(`0x080FCF94`–`0x080FCF97`).

| Symbol | Address | Size |
|---|---|---|
| `ra_onset_hook` | `0x080FCE28` | 336 of code, then three literals (to `0x080FCF83`) |
| `ra_settings_auto` | `0x080FCF84` | 14, then 2 bytes of padding |

### 6.2 `ra_settings_auto`

```
080FCF84  4f f0 ff 31  mov.w   r1, #-1
080FCF88  01 60        str     r1, [r0]
080FCF8A  2c 21        movs    r1, #0x2c
080FCF8C  09 03        lsls    r1, r1, #0xc
080FCF8E  e0 39        subs    r1, #0xe0
080FCF90  70 47        bx      lr
```

`0x2C000 − 0xE0 = 0x2BF20 = 180000`.

### 6.3 `ra_onset_hook`

In C (`src/rampauto.c`; `I` and `F` are the integer and float variable tables):

```c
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
```

The machine code starts with:

```
080FCE28  f8 b5        push    {r3, r4, r5, r6, r7, lr}
080FCE2A  bd f7 13 fc  bl      #0x80ba654
080FCE2E  68 bb        cbnz    r0, #0x80fce8c
080FCE30  51 4b        ldr     r3, [pc, #0x144]   ; [0x080FCF78] = 0x2000E750
080FCE32  d3 f8 bc 61  ldr.w   r6, [r3, #0x1bc]
080FCE36  09 2e        cmp     r6, #9
080FCE38  02 d0        beq     #0x80fce40
080FCE3A  32 1f        subs    r2, r6, #4
080FCE3C  02 2a        cmp     r2, #2
080FCE3E  25 d8        bhi     #0x80fce8c
```

and ends with its three literals: the base of the variable tables, the address of the ramp
timer's counter A, and the constant 6000.0:

```
080FCF78  50 e7 00 20
080FCF7C  80 77 01 20
080FCF80  00 80 bb 45
```

The full listing is `payload/rampauto.lst`.

### 6.4 Firmware code and data used

| Address | What | Use |
|---|---|---|
| `0x080BA654` | factory stable-breathing criterion | called first; its answer is passed on |
| RAM `0x2000E750` | integer therapy variables | see the table below |
| RAM `0x2000E948` | float therapy variables | see the table below |
| RAM `0x20017780` | ramp timer, counter A (object `0x20017774` `+0x0C`) | read: time left of the window |
| RAM `0x200179F8` | ASV ramp, countdown (object `0x200179EC` `+0x0C`) | read; written once, when the ramp starts |

The payload addresses the tables and the two objects directly, as airbreak's own payloads do with
the tables. The two object addresses are the ones the firmware's own getters use (literals at
`0x080A260C` and `0x080A1BCC`).

| Variable | Meaning | Access |
|---|---|---|
| ivar `0x00` | therapy clock | read |
| ivar `0x6F` | therapy mode | read |
| fvar `0x25` | patient flow, leak compensated (L/min) | read |
| ivar `0x79`, `0x7A` | detector: stable and unstable breath counts (the factory's own counters) | read, written in modes 4, 5, 6, 9 |
| ivar `0x08`, ivar `0x41`, fvar `0x21` | **state of the flow criterion** (start of the current breath; running averages; volume of the current breath and the "inspiring" bit) | read, written in modes 4, 5, 6, 9 |
| ivar `0x78` | sleep onset detected; in mode 9: "the ASV ramp has been started" | read, written in mode 9 |
| ivar `0x3E` | state of the ASV ramp | read |
| fvar `0x11`, `0x12` | ASV: EPAP, start EPAP | read |
| fvar `0x57` | ASV: EPAP level of the ramp | read, written while waiting |
| ivar `0x0B` | the ramp has finished | written in mode 9 |

**The three state slots.** ivar `0x08`, ivar `0x41` and fvar `0x21` are slots of the firmware's
tables that no code uses: in the factory image, in the input images and in the output images
there is no call of the two table accessors (`0x080A0840`, `0x080A082A`) with those indices, the
airbreak payload helpers do not use them either, and they read 0 in RAM dumps taken in the
emulator during therapy in six mode/ramp combinations. The state does not need to be cleared
between sessions: a breath start older than 1300 clock units makes the routine start again.

## 7. Checksums

The image has three blocks, each ending with a big-endian CRC-16/CCITT-FALSE of the rest of the
block. `apply_patch.py` recomputes them. Only the code block changes.

| Block | Range | Base variant | v20 variant |
|---|---|---|---|
| boot | `0x08000000`–`0x08003FFF` | unchanged | unchanged |
| configuration | `0x08004000`–`0x0803FFFF` | unchanged | unchanged |
| code | `0x08040000`–`0x080FFFFF` | `54fa` → `cddb` | `85cd` before, `1cec` after |

## 8. Testing

Nothing was written to a device. Everything below was run on a PC.

### 8.1 The firmware's ramp code with the patch, in Unicorn (`tools/unit_test_rampauto.py`)

```
python tools/unit_test_rampauto.py <image> [<image> ...]
```

The emulator of section 8.2 has no patient: no flow, so no breathing and no sleep onset. The
behaviour of the patch was therefore tested by replaying the therapy loop pass by pass in Unicorn,
with **the image's own routines and nothing stubbed**: the ramp timer (enter and tick), the
sleep-onset detector (enter and tick, which in a patched image calls the hook), and the ramp of
the mode — the generic ramp for modes 4 and 6, the ASV ramp for mode 9. The breathing is
synthetic: a sine flow of ±30 L/min. Start pressure 4, target 10 cmH₂O (generic ramp); start EPAP
4, EPAP 8 (ASV).

| Scenario (Ramp Time = Auto unless said) | Unpatched (base, v20) | Patched (base + patch, v21) |
|---|---|---|
| Settings handler, Auto (the real code `0x080EB89E`–`0x080EB8DA`) | Ramp Time −1, timed ramp time 0 | Ramp Time −1, timed ramp time 180000 |
| S / ST / PAC (mode 4), regular breathing, period 4 s | no onset in 10 min; pressure still 4.0 | at 4.0 after 4 s; **sleep onset at 128 s** (30 stable breaths); then **1.01 cmH₂O/min**; at 10.0 after 488 s; "ramp in progress" cleared |
| iVAPS (mode 6), regular breathing | no onset in 10 min; pressure still 4.0 | the same figures as mode 4 |
| modes 4 and 6, irregular breathing (period 2.4–6.4 s, amplitude 12–45 L/min) | no onset | no onset in 10 min, stable count 0 |
| mode 4, 20 regular breaths, 20 s pause, regular again | no onset | onset at 228 s: 30 stable breaths counted from the end of the pause |
| mode 4, no breathing | the window starts the ramp at 24.1 min; 1.01 cmH₂O/min; at 10.0 at 30.1 min | identical |
| AutoSet (mode 2), regular flow but no "new breath" event | no onset | no onset, stable count 0: the flow criterion is not used in this mode |
| ASV (mode 9), regular breathing | **no ramp**: EPAP level at 8.0 after 8 s | level at 4.0 after 4 s, waits there; **started at 128 s**; then **1.01 cmH₂O/min**; at 8.0 after 368 s; ramp closed |
| ASV (mode 9), no breathing | (no ramp) | waits at 4.0; the window starts the ramp at 26.0 min; 1.01 cmH₂O/min; at 8.0 at 30.0 min |
| ASV (mode 9), Ramp Time = 10 min | timed ramp, at 8.0 after 9.99 min | identical: the 64 samples of the level trace are the same in the patched and the unpatched image |

44 checks on four images (ASV base, base + patch, v20, v21), all passed. The unpatched columns are
the control: they reproduce the behaviour this patch removes.

In the regular-breathing rows the onset comes after 32 breaths: the first breath only sets the
averages, and the next 31 are counted as stable.

### 8.2 Emulator (screenshots in `screens/`)

The images were run headless in the project's STM32 emulator, driven by scripted dial and key
presses: Ramp Time set on the My Options page, the mode changed in the clinical menu, therapy
started with the power key, and the RAM read at the end of the run. All runs listed ended without
a fault.

The emulator has no patient: the flow signal stays at zero, so no run can show a sleep onset. What
these runs show is how the firmware as a whole arms the ramp in each mode, read from the RAM about
7.6 s after the ramp timer started (756 ticks of 10 ms). "base" is the unpatched base image, "v21"
is the v20 image with this patch.

| Run | Ramp Time | Ramp time (ivar 0x03) | Timed ramp time (ivar 0x0F) | Ramp timer, time left | ASV ramp countdown | ASV ramp state (ivar 0x3E) | Generic ramp state (ivar 0x1B) | Minutes left (fvar 0x2E) |
|---|---|---|---|---|---|---|---|---|
| base, ASV | Auto | -1 | 0 | 0 | 0 | 6 (no ramp) | 0 | 0.000 |
| v21, ASV | Auto | -1 | 180000 | 179244 | 179244 | 4 (ramp open) | 0 | 29.874 |
| base, ASV | 10 min | 60000 | 60000 | 59244 | 59244 | 4 | 0 | 9.874 |
| v21, ASV | 10 min | 60000 | 60000 | 59244 | 59244 | 4 | 0 | 9.874 |
| base, S | Auto | -1 | 0 | 179244 | 0 | 1 | 5 (waiting for sleep onset) | 29.874 |
| v21, S | Auto | -1 | 180000 | 179244 | 180000 (idle) | 1 | 5 | 29.874 |
| base, iVAPS | Auto | -1 | 0 | 179244 | 0 | 1 | 5 | 29.874 |
| v21, iVAPS | Auto | -1 | 180000 | 179244 | 180000 (idle) | 1 | 5 | 29.874 |

Reading of the table:

- ASV with Ramp Time = Auto is the case the whole firmware gets wrong without the patch: the ASV
  ramp is closed at once (state 6) and the ramp timer has nothing to count. With the patch the
  timer runs its 30-minute window and the ASV ramp stays open, with its level (fvar 0x57) equal to
  the start EPAP (fvar 0x12).
- ASV with a timed ramp is the same with and without the patch, value for value.
- In S and iVAPS the firmware already waited for sleep onset before the patch (generic ramp state
  5); what was missing there is the onset itself, which needs breathing and is covered by section
  8.1. The only difference in these rows is the timed ramp time, which is now the window instead of
  0. The ASV ramp module copies it into its countdown when therapy starts but does not run outside
  mode 9 (the value stays at 180000 and its state stays at 1).
- In every run the three scratch variables of the patch (ivar 0x08, ivar 0x41, fvar 0x21) and the
  two counters (ivar 0x79, ivar 0x7A) were zero at the end, as expected with no flow.

The therapy screens of these runs are pixel for pixel the same in the base image and in v21 (same
PNG files): the ramp symbol at the bottom left shows "Auto" in both, although the base image does
no ramp in ASV. The difference this patch makes is in the pressure over time, not in what is drawn.

| Screenshot | What it shows |
|---|---|
| `00_v21_My_Options_Ramp_Time_Auto.png` | My Options, Ramp Time set to Auto |
| `01_v21_Settings_Mode_ASV.png` | Clinical menu, Settings, Mode = ASV |
| `02_base_therapy_ASV_Ramp_Time_Auto.png` | Base image, therapy in ASV with Ramp Time = Auto (RAM: no ramp) |
| `03_v21_therapy_ASV_Ramp_Time_Auto.png` | v21, same settings (RAM: window running, ramp open) |
| `04_v21_therapy_ASV_Ramp_Time_10_min.png` | v21, ASV with a 10-minute ramp, minutes left shown at the bottom |
| `05_v21_Settings_Mode_iVAPS.png` | v21, Mode = iVAPS |
| `06_v21_therapy_iVAPS_Ramp_Time_Auto.png` | v21, therapy in iVAPS with Ramp Time = Auto |
| `07_v21_therapy_S_Ramp_Time_Auto.png` | v21, therapy in S with Ramp Time = Auto |
| `08_v21_ASV_therapy_stopped_Sleep_Report.png` | v21, Sleep Report shown when therapy is stopped (ASV, patient view) |
| `09_v21_iVAPS_therapy_stopped_Sleep_Report_clinical.png` | v21, Sleep Report shown when therapy is stopped (iVAPS, clinical view) |
| `10_v21_Sleep_Report_More_Info_rows_same_in_every_mode.png` | v21, rows further down the Sleep Report (the same file in every mode run) |

The Sleep Report page after a session was compared between v20 and v21: the six frames of the
iVAPS run (mode page, therapy, report, and three dial steps down the report) are identical files in
both images, and the ASV frame is identical to the one recorded for v20 in the Permode tests.

The same sequence (therapy, stop, the Sleep Report page and twelve dial steps down its rows) was
then run on v21 in CPAP, AutoSet, APAP, S, ST, T, VAuto, ASVAuto, iVAPS and PAC, with a longer
session in ASV and iVAPS, and on the factory image in ASV. The report frames are identical files
in every one of these runs, the factory image included: the page has the same
rows in every mode (Usage hours, Events (AHI), Mask Seal, More Info, Period, Days Used, Days
4hrs+, Avg. Usage, Used Hrs, Pressure, Exp. Pressure, Leak, Vt, RR, MV, TgMV, ...). All values are
empty in the emulator, also in ASV, the mode the device was built for, so these runs say nothing
about the values on a real device; they show that this patch does not change the report and that
the page is not built differently per mode.

### 8.3 Package checks

- `apply_patch.py`: each variant applied to its input gives the output image byte for byte, and
  `--revert` gives the input back.
- `src/build_payload.py`: the payload rebuilt from `src/rampauto.c` is identical to
  `payload/rampauto_code.bin` in both variants, and the two hook instructions computed from the
  symbol addresses equal those in each `patch.json`.
- `tools/check_stack.py`: for each variant it finds the chain of packages behind the input image
  by SHA-1 (down to the stock image) and checks that no region of this patch touches a region of
  any of them, that nothing of this patch lies in the airbreak-plus payload area, in the other
  airbreak-plus code caves for 0401 or in the ranges reserved for the other packages, that the
  injected code replaces erased flash only, and that both hooks branch into the injected code.
  All passed; no site is shared with another package.
- `tools/check_readme.py`: the addresses and bytes quoted in this file match the images.

### 8.4 Not tested

- **A real device and a real patient.** Sleep onset from real breathing, in any mode, was not
  observed; the flow criterion was only exercised with synthetic flow. Its thresholds are
  untuned (section 4).
- The interaction of the ASV algorithm with an EPAP that waits at the start EPAP for up to
  30 minutes. The timed ramp of the factory firmware also keeps the EPAP below its set value
  during the ramp, for up to 45 minutes, so the situation is not new to the algorithm, but the
  Auto timing is.
- The therapy modes T, ST, PAC, ASVAuto and S with Easy-Breathe on screen. By airbreak's notes ST
  and PAC share mode 4 with S, and ASVAuto shares mode 9 with ASV; the number T runs under was not
  read. S with Easy-Breathe is mode 8, where the factory criterion runs and the patch changes
  nothing.
- VAuto with real breathing. The patch does not change mode 3; that Auto works there follows from
  the module analysis of section 3.5, not from a test.
- A noisy flow signal (large leak, coughing, talking). Such breathing counts as unstable or as a
  pause, which delays the ramp; it cannot shorten the 30-minute limit.

## 9. Notes

- If sleep onset is never detected, the behaviour in every mode is the factory fallback: the ramp
  starts so that it ends 30 minutes after the start of therapy.
- In ASV the ramp indicator on the therapy screen follows the ramp timer; with Auto it now shows
  for the whole wait and ramp, as it does in the other modes.
- The flow criterion counts in the detector's own counters (ivars `0x79`, `0x7A`), which the
  factory criterion does not use in modes 4, 5, 6 and 9 because it never runs there.
- Mode 5 is included in the mode test only for completeness; no menu mode was found to use it.
- Reverting this patch gives back the input image, in which Auto can be selected in every mode
  but works only in CPAP, AutoSet, APAP, AutoSet For Her and VAuto.

## 10. Rebuilding the payload

```
python src/build_payload.py
```

Needs `arm-none-eabi-gcc`, `objcopy` and `nm` (GCC 12.2 was used). It compiles `src/rampauto.c`
with `-mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard -Oz -ffreestanding -nostdlib`,
`.text` at `0x080FCE28`, the factory criterion and the two RAM bases as absolute symbols, and
compares the result with the stored payload and with the hook bytes of each `patch.json`.

## 11. Every address of the Ramp Auto feature

| Address | What | Earlier change (in the input images) | This patch |
|---|---|---|---|
| `0x0800898C` | RMA descriptor, allowed options | `03` → `07`: Auto can be selected | not changed |
| `0x080BA60A` | detector tick, call of the stable-breathing criterion | — | `bl` retargeted to `ra_onset_hook` |
| `0x080EB89E`–`0x080EB8A5` | settings handler, Auto branch | — | `bl ra_settings_auto`, two `nop` |
| `0x080FCE28`–`0x080FCF93` | payload (364 bytes) | — | injected |
| `0x080FCE28` | `ra_onset_hook` | — | flow criterion; Auto for the ASV ramp |
| `0x080FCF84` | `ra_settings_auto` | — | Ramp Time −1, timed ramp time 180000 |
| `0x080BA654` | factory stable-breathing criterion | — | not changed; called by the hook |
| `0x080BA3E4`, `0x080BA604`, `0x080BA7AC` | sleep-onset detector: enter, tick, event criterion | — | tick contains the hooked call |
| `0x080BB5D0`, `0x080BB734` | generic ramp: enter, tick | — | not changed |
| `0x080A17C0`, `0x080A1940` | ASV ramp: enter, tick | — | not changed; steered through its countdown and level |
| `0x080A2454`, `0x080A2544` | ramp timer: enter, tick | — | not changed |
| `0x080EB886` | ramp settings handler | — | contains the changed Auto branch |
| variables `0x0240`, `0x01EF` | RMA (Ramp Enable), RMT (Ramp Time) | RMA mask | — |
| ivar 3, ivar `0x0F` | Ramp Time (−1 = Auto), timed ramp time | — | ivar `0x0F` = 180000 with Auto |
| ivar `0x78`, `0x79`, `0x7A`, `0x0B` | onset, stable count, unstable count, ramp finished | — | written in modes 4, 5, 6, 9 (section 6.4) |
| ivar `0x08`, ivar `0x41`, fvar `0x21` | unused slots | — | state of the flow criterion |
| fvar `0x57` | ASV EPAP level of the ramp | — | held at the start EPAP while waiting |
| RAM `0x20017780`, `0x200179F8` | ramp timer counter A; ASV ramp countdown | — | read; countdown written when the ramp starts |
