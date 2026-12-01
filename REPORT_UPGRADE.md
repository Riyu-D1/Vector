# REPORT_UPGRADE — SOMA desk arm, branch `arm-upgrade-max`

Base `arm-fixes-swe` @ `83217bc`. Every number in this report comes from
a script run on this branch. The script and its output file are named
next to each number. Working log: `rebuild/UPGRADE_STATE.md`.

Design rules applied: PETG-CF printed parts on a Bambu A1 (256 mm bed);
bought 6702 ×2 / 6808 / 685 bearings and steel dowels; SF 2 on the real
worst-case static torque; 0.5 kg close-in and 0.38 kg anywhere; J1
±150°. FEA ran one ccx job at a time, and each job's mesh and scratch
files were deleted straight after its result was read (`rebuild/mainfea/run_lt.sh`).

## VERDICT: READY TO ORDER — **YES**, for procurement and printing

The order and print lists are complete: BOM 59 rows, £839.06 all-in.
That figure includes one new [U] tool row, a 4.05 mm reamer at an
estimated £12. **Proven payload: 0.38 kg anywhere / 0.5 kg close-in at
SF 2 at every node** (`PAYLOAD_LIMIT_KG = 0.5`, not raised). This
holds only for J2/J3 actuator units that pass the new build gate. That
gate is mandatory, not optional: **locked-motor backlash ≤ 0.65°**
(`python -m bringup.backlash`), which proves an effective flank
clearance of ≤ 0.05 mm.

What did not meet its goal (real numbers below):

1. **Cycloid at 0.08 mm: lobe SF 1.55, goal 2.0 — not met.** The best
   passing clearance is **0.05 mm** (SF ≥ 2.05 over 0…3.3 N·m at every
   0.01 mm step from 0.01 to 0.05).
2. **Correction to earlier reports.** REPORT_REBUILD/REPORT_FIXES state
   that the cyclo5 actuators meet SF 2 at ≤ 0.03 mm. That relied on a
   max-force-pin-only stress metric. With every loaded pin counted,
   cyclo5 is 1.23 at 0.03 mm and 1.59 at 0.01 mm. So the earlier
   "0.5 kg proven" claim was **not** valid for cyclo5. cyclo6 restores
   it up to 0.05 mm.
3. **Upper-plate lightening failed** (SF 0.95 / 1.72 / 1.97 against the
   2.3 gate) and was not adopted. Two dogleg_l pocket variants failed
   (SF 1.46; and 2.29 in the FULLCHECK direction). A third, smaller
   pocket was adopted.
4. **Backlash if the out-pin holes are not reamed.** If the holes grow
   by the same extra print error as the flank, total backlash at
   0.08 mm is 1.20°. The 0.87° figure (gate 0.90°) assumes the holes
   are reamed to Ø4.05, as the print list requires.
5. **Bench work still to do.** Stage B gives the tools but not the
   results: efficiency/Kt, servo calibration and the J1 limit must
   still be measured on hardware.

## Stage A — clearance-tolerant cycloid (`rebuild/cyclo6/`, cyclo5 untouched)

### A.1 A correction to the contact-stress metric (affects cyclo5 too)

`cyclo5/verify_act5.py` and the cyclo5 sweeps computed the lobe SF
(50 MPa / 0.6 p0) only at the ring pin carrying the **largest force**.
A lightly loaded pin touching the sharp convex lobe region (ρ 0.1–1 mm)
can carry a much higher Hertz pressure than the max-force pin on the
conforming concave flank. Example: cyclo5 at 0.03 mm and 3.3 N·m, pin 39
at 5.8 N and ρ 0.49 mm, p0 67 MPa. That pin governs, so cyclo5's true SF
is 1.24, not 2.08.

`cyclo6/load_model.py` keeps the cyclo5 physics unchanged (Blanche–Yang
rigid-disc rotation, Johnson line-contact Hertz, e·F correction). Three
things changed:

- It is vectorised: KD-tree contact search, bracketed Newton for the
  Hertz inversion, brentq for dφ. It is about 12× faster.
- `check_equiv.py` shows the per-pin forces match the cyclo5
  implementation to 2.7e-11, both discs, five geometries.
- It records p0 at **every** loaded pin, and the SF is taken over all
  pins and all crank angles. It also records a/R (Hertz validity): at
  most 0.17 anywhere, so the model is valid.

All Stage A numbers use this corrected metric. The legacy max-force-pin
figure is shown in brackets for comparison.

### A.2 Sweeps (scripted, `rebuild/cyclo6/sweepA1..A4.py`, `verifyA4.py`)

| Sweep | Space | Designs | Result |
|---|---|---|---|
| A1 | Ø3 / Ø2.5 pins × E × tip relief (h, start, exponent), t 6.0 | 576 | best min(SF.03, SF.08) **1.63**; Ø2.5 pins always worse |
| A2 | pin circle R 23.5–24.5 × K1 0.76–0.82 × relief, t 6.5 (max allowed) | 864 | best min(SF.03, SF.08) **1.89**; max SF.08 alone 2.13 (SF.03 then 1.78); max SF.03 alone 2.16 (SF.08 1.77) |
| A3 | R × K1 × relief at **t 5.6** (largest disc that fits L 55.0), clr .01/.03/.05/.08 | 420 | c* = 0.03; best SF.08 1.73 |
| A4 | local refine at R 24.5, t 5.0 and 5.6 | 360 | t 5.6: c* = **0.05**; t 5.0: c* 0.03 |
| verifyA4 | short list at n_θ 37, both discs, clr 0.01–0.05 step 0.01 | 4 | chosen design: min SF 2.256 / 2.168 / 2.135 / 2.118 / 2.047 at 0.01…0.05 |

Design levers that were swept:

- **Pin count:** fixed at 41 by the 40:1 ratio, which the firmware
  current clamps and the Stage B formulas (`Kt·40`) depend on.
- **Pin diameter:** Ø2.5 / Ø3. Ø3.5 is not a stock ISO 8734 size, and
  Ø4 does not fit the 3.6–3.75 mm pitch.
- **Eccentricity:** K1 0.63–0.82. The undercut gate ρ_min > RP + 0.10
  caps E.
- **Pin-circle radius:** inside the fixed 57 mm housing OD.
- **Disc thickness:** up to 6.5.
- **Tip relief:** depth, start height and shape exponent.

**Why 0.08 mm is not reachable.** A relief that is sized for one
clearance moves the load onto a single low-flank pin at the other
clearance. At 0.03 mm, a relief tuned for 0.08 mm puts 56 N on one pin
at 43 % lobe height. Fixed geometry can't make the gap-to-moment-arm
ratio g_k/l_k uniform for two different clearances. Even at the 6.5 mm
limit the best design reaches only 1.89 at both. A 6.5 mm disc also
needs the carrier plate removed, which is not drop-in.

### A.3 Chosen design `cyclo6` (`rebuild/cyclo6/ap.py`, tags `[CYCLO6]`)

| Item | cyclo5 | cyclo6 |
|---|---|---|
| Pin circle R / eccentricity E / K1 | 23.5 / 0.46 / 0.803 | **24.5 / 0.49 / 0.820** (ρ_min 1.693) |
| Disc thickness | 5.0 | **5.6** (hub gap 0.45 → 0.25, carrier plate 2.5 → 1.5) |
| Tip relief (h, start, exponent) | 0.03 mm, 50 %, 2 | **0.08 mm, 20 %, 2.5** |
| Disc CAD outline | 1440-point polygon | periodic B-spline through 1800 equal-arc points. Max deviation from the exact profile 2.2 µm. The old uniform-parameter polygon cut 0.88 mm³ into the pins at K1 0.82 |
| Output pins / PCD / hole clearance | 3×14 / 33 / 0.07 | **3×16 / 34 / 0.035** (holes reamed to Ø4.05) |
| Ring pins | 41 × Ø3×12 | 41 × Ø3×12 (unchanged) |
| Housing pin bore | 47.4 | 49.4 (wall outside the pin grooves 2.47) |
| Housing OD / length / back PCD 50 6×M3 / output PCD 27 + dowels PCD 24 / 6808, 6702 ×2, 685 | — | **unchanged (drop-in)** |

### A.4 SF vs effective flank clearance

Source: `rebuild/cyclo6/verify_act6.txt`. Both geometries use the same
corrected physics. Settings: n_θ 49, both discs, T grid 0.25…3.3 N·m
plus 1.96 and 3.06. The legacy max-force-pin value is shown in brackets.

| Clearance (mm) | cyclo5 min SF 0…3.3 | **cyclo6 min SF 0…3.3** | cyclo6 SF at J2 worst 3.06 | cyclo6 SF at J3 worst 1.96 |
|---|---|---|---|---|
| 0.01 | 1.59 [2.93] | **2.26** [2.40] | 2.33 | 2.71 |
| 0.03 | 1.23 [2.06] | **2.14** [2.34] | 2.19 | 2.61 |
| 0.05 | 1.13 [1.78] | **2.05** [2.27] | 2.12 | 2.50 |
| 0.08 | 0.95 [1.66] | 1.55 [1.91] | 1.65 | 2.00 |
| 0.10 | 0.87 [1.54] | 1.35 [1.58] | 1.41 | 1.76 |

**Goal ≥ 2.0 at 0.08 mm: NOT met (1.55).** The goal at 0.03 mm is met
(2.14).

- **Best clearance that passes: 0.05 mm.** SF ≥ 2.05 at every 0.01 mm
  step from 0.01 to 0.05 (`verifyA4.txt`).
- The REBUILD/FIXES claim that "J2/J3 actuators meet SF 2 at ≤ 0.03 mm"
  does **not** hold for cyclo5 under the corrected metric (1.23 at
  0.03 mm, 1.59 at 0.01 mm). cyclo6 closes that gap up to 0.05 mm.

### A.5 Other actuator gates

| Gate | cyclo5 | cyclo6 | Pass |
|---|---|---|---|
| `cyc.py` (disc r_min − hole outer ≥ 1.6) | CYC PASS, 3.010 | **CYC PASS, 3.485** | ✓ |
| `act_checks.py` (L ≤ 55.0, OD ≤ 57.0, watertight) | PASS | **PASS** (55.00 / 57.00) | ✓ |
| `interf.py out` | PASS | **PASS** (only the designed out-pin press, 6.30 mm³) | ✓ |
| Module mass (`module_mass.py`) ≤ 0.290 kg | 268.2 g | **269.0 g** | ✓ |
| Locked-motor backlash at 0.08 mm ≤ 0.90° | 0.56 flank + 0.49 out-pin = 1.04° | **0.63 + 0.24 = 0.87°** | ✓ |
| Same, if the out-pin holes also grow by the extra 0.05 mm print error | 1.39° | 1.20° | (reported only) |
| 6702 static SF at J2 worst (chrome C0 0.58 kN / stainless 0.29 kN) | 4.07 / 2.04 | 3.56 / 1.78 | chrome mandated ✓ |
| Lobe SF at the motor-driven fault bound 4.71 N·m, ≤ 0.05 mm | 0.78–1.06 | 1.69–1.95 (`motor_bound.txt`) | fault case, > 1 |
| Carrier FEA, 1.5 mm plate (`res_up_cy2_carrier_c6_*`) | SF 53.6 | **39.3 (cl 2.0) / 34.4 (cl 1.4)** | ✓ |
| Housing FEA (`res_up_cy2_housing_c6_c20`) | 699.7 | 456.6 | ✓ |
| Assembly interference with the arm (`arm_interf.py`, 38 module parts × 36 arm parts, posed) | 0 pairs | **0 pairs > 0.5 mm³** | ✓ |
| J2 worst static torque with the cyclo6 mass (`torque_env.py --real --act-kg 0.2690`) | 3.060 | 3.062 N·m (cap 3.3) | ✓ |

STL/STEP for all 19 module parts are in `rebuild/cyclo6/out/`. All
checks are collected in `rebuild/cyclo6/cyclo_checks_final.txt`.

The print-list backlash gate is now **accept ≤ 0.65°** (0.05 mm) and
**reject > 0.87°** (0.08 mm). `config.BACKLASH_ACCEPT/REJECT_DEG`
mirrors it, and a test checks the print-list text against it.

## Stage B — bring-up tools (`software/robot-os/bringup/`)

Run with `python -m bringup.<tool> --port … | --sim`. Each run appends
its inputs, raw samples, fit and verdict to
`docs/bringup_results/<date>.json`. A change to the
`config.h` / `config.py` mirror is written only after `[y/N]` = y, and
both files are re-read afterwards to confirm they still agree. Usage:
`docs/bringup.md` Stage 5.

| Tool | What it does | Check (mock truth → recovered) |
|---|---|---|
| `backlash` | **locked-motor** (print-list method: ESC holds the motor, masses on an output lever, dial-indicator or inclinometer reading, motor-side encoder subtracted) and **locked-output** (clamp the output, sweep the motor at a 1.0 A test clamp, then restore). Zero-torque intercepts of the loaded branches; PASS / MARGINAL / FAIL against the print-list gate | 0.60 → 0.600°, PASS; 0.80 → MARGINAL; 1.10 → FAIL; locked-output 0.75 → within 0.03°; current clamp restored |
| `efficiency` | 0.5 kg at 0.20 m on J2: iq at hold, raise and lower; η = T/(iq·Kt·40) per direction. If η_fwd > 0.75 it recommends J2_TORQUE_CAP_NM = 3.3·0.7/η_fwd (delivered torque at the clamp back to 3.3; I_cap·Kt·40 = cap/0.7 ≤ 4.71), with GEAR_EFF = η_fwd offered as the alternative | η_fwd matches (T)/((T+friction)/η) within 2 %; η 0.85 → cap 2.71, I·Kt·40 3.87 ≤ 4.71; mirror unchanged unless y |
| `servo_load` | per STS servo: torque-limit register steps, horn into a spring scale, Present_Load vs scale reading; register→N·m and load→N·m fits; proposes the register that gives the design torque | register gain 0.80 → ratio 0.80, register 275 for the design 1.078 N·m; Present_Load gain 1.25 calibrated out; R² > 0.999 |
| `j1_friction` | arm extended (FK reach ≥ 0.30 m, checked), J1 ±60° at 600 counts/s; cruise friction and accel peak; limit = max(1.5 × peak, 25 %) → FT_TORQUE_LIMIT[J1] | friction 0.35 N·m within 5 %, register 250 (the 25 % floor); 1.2 N·m friction → peak 1.407 N·m → register 431, written to both files on y; refuses a folded arm or a swing outside ±150° |

Tests (`tests/test_bringup.py`, 19) drive a mock base node over the real
host-link frames. That node talks to mock ESCs through `can_proto`
SDO/PDO frames and to mock STS servos through `feetech` packets.
**robot-os suite: 108 passed** (89 before + 19).

No firmware change was needed: every frame the tools use already exists
(SET_TORQUE, SET_CURRENT_LIM, READ_PARAM CAN SDO IQ_MEAS_A, servo
READ/WRITE). Only the `config.h` comments were updated, for the cyclo6
numbers.

## Stage C — main-link mass reduction (`rebuild/lighten/`)

**Method.** `lighten.py` cuts scripted **through-pockets along the
print layer axis Y**:

- Region: the plate section, minus an edge rim, minus keep-out rings
  around every hole, opened by a fillet radius.
- New walls are therefore vertical in the print orientation: no new
  overhangs and no supports.

`lighten_checks.py` (**PASS**) verifies:

- single solid, watertight, bbox unchanged (A1 bed);
- every original fastener hole has an untouched boss ring
  (|ΔV| = 0.0000 mm³ inside r_hole + boss);
- down-facing (overhang) area does not increase for either
  flat-side-down choice.

**FEA setup.** Same pipeline as REPORT_REBUILD §8 (`run_fcfea.py`, R7
allowables, comp/tension/VM/shear), with the gate SF ≥ 2.3.

- Loads were regenerated with the upgrade mass model:
  `rb_loads.py --up` → `loads_up.json` (envelope max-|M| pose), and
  `--up --alt` → `loads_up_alt.json` (FULLCHECK pose direction at the
  envelope payload).
- These loads differ from the REBUILD loads by ≤ 0.1 %.
- Convergence: cl 1.4 → 1.0 with a peak change ≤ 15 %.
- Raw outputs: `rebuild/mainfea/res_up_*.txt`.

Candidates: parts with SF ≥ 2.75 that move with J2/J3.

| Part (SF in REPORT_REBUILD §8) | Variant | Volume cc (before → after) | Governing SF after (cl 1.4 / 1.0) | Peak change 1.4→1.0 | Result |
|---|---|---|---|---|---|
| upper_out (3.23; re-run cl 1.4: 3.25) | slot widened, rails 8 / 14 / 16.5 mm | 18.89 → 12.50 / 15.96 / 17.31 | 0.95 / 1.72 / 1.97 (cl 1.4, loads.json) | — | **FAIL, not adopted.** The slot-end corner at the J3 collar governs; 16.5 mm rails save only 1.2 g |
| upper_back (3.23) | same slot | 27.58 → 21.18 / 24.64 / 25.99 | not run: same plate, same hot spot as upper_out | — | not adopted |
| dogleg_l (4.35; FULLCHECK direction 3.03, cl 1.4, loads_up_alt) | v1 rim 5 | 19.41 → 14.83 | 1.46 (cl 1.4) | — | FAIL |
| dogleg_l | v2 rim 10 / boss 7 / bore 8 | 19.41 → 14.43 | envelope 2.81 / 2.85; **FULLCHECK direction 2.18 / 2.29** | −1.2 % / −4.7 % | FAIL (direction) |
| **dogleg_l** | **v3 rim 10 / boss 10 / bore 10** | **19.41 → 17.90 (−1.52)** | envelope 3.16 / 3.14; **FULLCHECK direction 2.46 / 2.48** | +0.7 % / −0.8 % | **PASS, adopted** |
| **fore_r2** (5 mm plate, cl 1.4 re-run: 9.34) | rim 5 / boss 4 / bore 4, 3 pockets | **29.67 → 18.72 (−10.95)** | **envelope 3.33 / 3.74**; FULLCHECK direction 4.65 (cl 1.4) | −11.1 % | **PASS, adopted** |

Not attempted, with the reason:

- **dogleg_r:** governing SF 2.75 coarse only, about 2.6 fine (REPORT_REBUILD).
- **fore_l2:** SF 2.47.
- **back_spacer_j2/j3:** the only pocket region is the bolted clamp
  face and 6803 seat.
- **front_spacer_j3 / flange_j3:** clamp discs on the J3 axis; about
  0.3 g available.
- **link1:** a 3-D bracket on the yaw; its mass does not load J2/J3.
- **Base parts:** static, and they keep the anti-tip mass.

**Mass saved.** The mass model uses PETG 1.27 g/cc × 0.6 fill, row
scaled by the volume ratio (`mass_lt.py`). Solid filament is at
1.31 g/cc.

| Part | Mass model (g) | Solid filament (g) |
|---|---|---|
| dogleg_l | −1.15 | −2.0 |
| fore_r2 | −8.27 | −14.3 |
| **Total links** | **−9.42** | **−16.3** |
| cyclo6 modules (Stage A, ×2) | +1.6 | |

Moving mass in the real model (`torque_env`): 1.124 → **1.117 kg**.

**Re-runs with the new masses:**

- `torque_env.py --real --act-kg 0.2690 --light` →
  `torque_env_upgrade.txt`. Envelope J2 3.062 → **3.041**, J3 1.958 →
  **1.950**, J4 0.850, J5 0.576 N·m (caps 3.3 / 2.2 / 1.26 / 0.78).
- `export_gravity_parts.py` → robot-os `gravity.py` (1.1184 kg).
- `make_static_ref.py`.
- MuJoCo (`build_mjcf_rb.py` + `run_sim_rb.py --frames`,
  `run_sim_upgrade.txt`):
  - static sim/model 0.957–0.994; hold error 0.159°;
  - six coordinated routines with no saturation; worst effort 0.94 of
    cap (J2, full reach 0.38 kg) and 0.89 (J3, close-in 0.5 kg);
    tracking ≤ 0.82°; J1 stays within ±150°;
  - planner gates as before: 0.38 kg back-horizontal accepted, 0.5 kg
    refused (J2 3.51 > 3.30); 0.5 kg close-in accepted, 0.6 kg refused
    (J3 2.21 > 2.20).
- `wrist_checks_rb.py` with the lightened fore_r2: **CHECKS PASS
  58/58**, wrist ROM unchanged.

**Payload headroom** (`payload_headroom.py`, torque gate only, by
bisection):

| Limit | Before | After |
|---|---|---|
| Anywhere: J2 ≤ 3.3 N·m | 0.442 kg | **0.447 kg** |
| Close-in: J3 ≤ 2.2 N·m | 0.592 kg | **0.595 kg** |
| Close-in: J4 ≤ 80 % rated | 0.798 kg | 0.798 kg |
| Close-in: J5 ≤ 80 % rated | 0.712 kg | 0.712 kg |

The gain is +5 g anywhere and +3 g close-in. Printed-link mass hardly
moves the payload; the actuator cap and the module mass dominate.
**PAYLOAD_LIMIT_KG is not raised.** The links and wrist parts are
FEA-proven only at 0.38 / 0.5 kg, and the actuator is proven only up to
the 3.3 N·m cap.

## FINAL regression (all on this branch, after the last geometry change)

| Check | Result |
|---|---|
| robot-os `python -m pytest -q` | **108 passed** (89 + 19 bring-up) |
| Firmware, PlatformIO 6.1.18 | base-node ESP32-S3 **SUCCESS** (RAM 6.0 %, flash 8.6 %); joint-driver G431 **SUCCESS** (RAM 14.5 %, flash 39.1 %); `.pio/` deleted |
| `wrist_checks_rb.py` | CHECKS PASS 58/58 |
| cyclo6 `cyc.py` / `act_checks.py` / `interf.py` / `arm_interf.py` / `verify_act6.py` | CYC PASS / ACT PASS / INTERF PASS / 0 interferences with the arm / table A.4 (`cyclo_checks_final.txt`) |
| MuJoCo sim | `run_sim_upgrade.txt`, SIM DONE, no saturation |
| `lighten_checks.py` | PASS |
| `artifact_check.py` | **PASS**: every printed part of the current build has a watertight STL and a STEP, ≤ 256 mm; assembly and renders present (`rebuild/artifact_check_upgrade.txt`) |
| Assembly `export_assembly_rb.py` (now cyclo6 + lightened links) | 74 parts, 166 solids; `assembly.stl` 15.1 MB, `assembly.step.gz` 3.5 MB |
| Renders `render_rb.py` | 5 views regenerated |
| BOM `BOM_REBUILD_GBP.csv` | 59 rows, £839.06 all-in. Changes: output pins 3×16; the disc row; a [U] 4.05 reamer row |
| Print list `PRINT_LIST_REBUILD.md` | cyclo6 rows [CYC6]; lightened links [LT]; coupon to 0.00–0.05 mm; reaming; backlash gate 0.65 / 0.87° |
| FEA scratch | every `*.msh/*.inp/*.frd/*.dat` deleted after each job (0 left in `rebuild/mainfea`) |

### Before / after summary

| Item | Before (arm-fixes-swe) | After (arm-upgrade-max) |
|---|---|---|
| Lobe SF over 0…3.3 N·m at 0.01 / 0.03 / 0.05 / 0.08 / 0.10 mm (all pins) | 1.59 / 1.23 / 1.13 / 0.95 / 0.87 | **2.26 / 2.14 / 2.05** / 1.55 / 1.35 |
| Largest clearance with SF ≥ 2 | none (< 0.01 mm) | **0.05 mm** |
| Locked-motor backlash at 0.08 mm | 1.04° | **0.87°** |
| Module mass | 268.2 g | 269.0 g |
| Bring-up tools | none (manual instructions only) | 4 CLI tools + 19 mock-hardware tests + docs |
| Lightened links | — | dogleg_l −1.52 cc, fore_r2 −10.95 cc (−9.4 g model, −16.3 g filament); governing SF 2.46 / 3.33 |
| J2 / J3 worst static torque | 3.060 / 1.958 N·m | 3.041 / 1.950 N·m |
| Torque-gate payload headroom (anywhere / close-in) | 0.442 / 0.592 kg | 0.447 / 0.595 kg |
| Proven payload (SF 2, every node) | stated 0.5 / 0.38, but the actuator was not SF 2 (metric error) | **0.5 kg close-in / 0.38 kg anywhere**, for units passing the ≤ 0.65° backlash gate |
| Tests | 89 | 108 |
