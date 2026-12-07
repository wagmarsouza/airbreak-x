# Measurements on the recordings of a prisma 20A

Source: the SD card of a prisma 20A (device type 10, firmware 5.07) used with APAP 7.0 to 13.0 hPa,
dYn, softPAP level 3, soft start 15 minutes from 4.0 hPa. 31 recordings from 2026-01-05 to
2026-01-22, 97.9 hours. Nothing of this was read from code; everything below is counted on the
recorded signals.

## The files

`therapy.pdat` on the card is a ZIP archive. Each recording has a signal file
(`signals/<date>/signal_<n>.wmedf`) and an event file (`events/<date>/event_<n>.xml`).

A `.wmedf` file has an EDF header (18 signals, records of one second). A sample takes one byte when
the digital range of the signal fits in 8 bits and two bytes otherwise (54 bytes per record; the
body divides by 54 without remainder). Signals used:

| Signal | Rate | What it is |
|---|---|---|
| `Pressure` | 5 Hz | pressure, hPa |
| `SPRstatus` | 5 Hz | breath phase: 2 inspiration, 1 expiration |
| `RespFlow` | 10 Hz | flow, L/min |
| `IPAPsoll` (I) | 1 Hz | pressure target during inspiration |
| `EPAPsoll` (X) | 1 Hz | pressure target at the start of expiration |
| `EEPAPsoll` (E) | 1 Hz | pressure target at the end of expiration |

E is the therapy pressure of the APAP: it spends 90 267 s at exactly 7.00 hPa and never exceeds
13.00 hPa, the two limits set on the machine.

The event file lists the settings at time 0 (parameter 1123, the softPAP level, is 3 in every
recording) and the respiratory events with their end time and duration in tenths of a second.

## softPAP level 3

Targets, 352 522 seconds:

| E, hPa | I − E | E − X |
|---|---|---|
| 6.0 to below 8.0 | +1.0 | 2.0 |
| 8.0 to below 12.0 | +1.0 | 2.5 |
| 12.0 to 13.0 | +1.0 | 3.0 |

Not one second after the soft start departs from this table. The changes of depth are exactly at
8.0 and 12.0. I reaches 14.0 hPa while the maximum pressure is 13.0. X is never below 4.0 hPa.
During the soft start E rises from 4.0 to 6.0 hPa at 0.2 hPa per minute with I held at 7.0 and X at
4.0; then the three rise together.

Shape inside the breath (breaths with constant targets):

| | E below 8 | 8 to 12 | from 12 |
|---|---|---|---|
| Breaths | 4861 | 6473 | 160 |
| Inspiration: time to reach I | 0.2 to 0.4 s | 0.2 to 0.4 s | 0.2 to 0.4 s |
| Inspiration: fall before its end, hPa/s | 1.11 | 1.30 | 1.48 |
| (I − X) divided by that rate | 2.70 s | 2.69 s | 2.70 s |
| Expiration: time to reach X | 0.2 s | 0.2 s | 0.2 s |
| Expiration: time at X | 0.4 to 0.6 s | 0.4 to 0.6 s | 0.4 to 0.6 s |
| Expiration: length of the straight return (median) | 2.0 s | 2.0 s | 2.0 s |

On 38 999 breaths the fall in inspiration begins 0.72 to 0.85 s after the start of inspiration and
its rate does not depend on the length of the inspiration or of the previous expiration. In
inspirations longer than 2.6 s the pressure goes on below E. The return in expiration is shorter
in short expirations (1.2 s when the expiration lasts under 2.2 s) and at most about 2.5 s; in a
typical breath it ends about 0.2 s before the next inspiration.

## APAP, dYn

21 recordings longer than one hour; after the soft start, 281 increases and 788 decreases of E.
Every move is a step made within one second. Quarters of the range 7 to 13 hPa: below 8.5, below
10.0, below 11.5, the rest.

| Step | 1st quarter | 2nd | 3rd | 4th | Count |
|---|---|---|---|---|---|
| Increase after snoring (median of six snore events in the 60 s before) | +1.5 | +1.0 | +1.0 | +0.5 | 124 |
| Increase at the end of an epoch of type 3 | +0.5 | +0.5 | +0.2 | none | 36, and 7 epochs without a step |
| Increase at the end of an epoch of type 2 | +1.0 | +1.0 | +0.5 | +0.5 | 103 |
| Decrease | −0.25 | −0.25 | −0.5 | −1.0 | 788 |

Epochs are the events of type 1 to 4 of the event files; they last 120 to 125 s. An epoch of type
1 (127 of them, nearly always together with the snore epoch, type 4) is followed by no step. The
four rows are the tables T4, T2 dYn, T3 and T1 of `lowenstein_p28_findings.md`.

Pace of the decrease:

| | 1st quarter | 2nd | 3rd | 4th |
|---|---|---|---|---|
| Time between two decreases in a row, s | 244 | 244 (sometimes 122) | 122 | 122 |
| Time from the last increase to the first decrease, s | 240 to 370, most often 360 | 360 to 580 | 120 to 560, most often 360 | 240 to 540 |

Of 625 pairs of decreases in a row, none has an epoch of type 1 to 5 ending between the two, while
249 have single snore or flow-limitation events in between: single events do not hold the decrease,
a classified epoch ends the series.

## Not resolved

- What defines an epoch of type 2 (the class answered with table T3).
- The exact rule for the wait before the first decrease.
- The names of the event types; the numbers are those of the machine's files.
- The std variant and softPAP levels 1 and 2: the card has no recording with them.
