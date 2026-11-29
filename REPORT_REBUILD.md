# REPORT_REBUILD — SOMA desk arm audit + rebuild (branch `arm-rebuild-opus`)

Date 28 Nov 2026. Base `main` @ `6e4beb5`. Every number below comes from a
script in this branch that was run on this branch. Nothing is quoted from
earlier reports unless it is marked "before (repo)", and every "before"
figure was re-run here (`rebuild/wrist/fea_r9/*_r9rep.txt` reproduces the R9
wrist FEA exactly: l4 16.92 / l5 τ 5.34 / gf 14.82 MPa). `[U]` = unverified
input, carried from the repo or flagged here.

## VERDICT: READY TO ORDER — **NO**

Two parts block it:

1. **The printed wrist link `w_link5` does not meet SF 2.** The part keeps
   the R9 geometry; I tried two redesigns and a J5-limit variant and none
   passed (§5). Under the repo's own FEA convention (raw filtered peak
   against the R7 mode allowables), its relief-lip edge reaches layer-normal
   tension 6.95 MPa at 0.15 kg (the SF 2 gate is 6.25) and compression
   16.4 MPa at 0.5 kg (gate 7.5).
2. **The forearm plate `fore_l2` drops to SF 1.75** (layer-normal
   compression next to a cross-tie bore) on the fine mesh at the 0.5 kg
   close-in wrench. That figure comes from the deliberately conservative
   FULLCHECK boundary conditions, where the whole wrist wrench goes through
   the four tie bores, and the mesh is not converged (2.21 → 1.75).

Everything else now meets SF 2 on the real worst-case static torque across
the full payload envelope:

- J2/J3 actuators at ≤ 0.03 mm effective flank clearance
- the other main links (§8), the other three wrist parts and all five servos
- firmware caps, servo torque limits and the payload gate

**Maximum safe payload: 0.12 kg proven** (SF ≥ 2 at every node, every pose
direction). This is set by `w_link5` and was solved directly at 0.12 kg in all
six wrist load directions (§5); 0.15 kg already fails.

The next two limits are bounds by linear scaling of solved cases, not direct
solves:

- `w_link4` cheek edge: 8.57 MPa at 0.5 kg → about 0.36 kg
- `fore_l2` envelope direction: SF 1.75 at 0.5 kg close-in → about 0.42 kg

- 0.25 kg is defensible only if the `w_link5` lip and `w_link4` cheek-edge
  peaks are accepted as mesh singularities. That was FULLCHECK's convention,
  and it overlooked the lip's layer-normal compression (SF 1.57 at 0.25 kg).
  I do not accept it for an SF 2 sign-off.
- The actuators, the other links and the servos carry **0.38 kg anywhere /
  0.5 kg close-in** at SF 2. Issues #1 (w_link5), #2 (fore_l2) and #3
  (w_link4 edge) are the remaining steps to the full rating.
- The planner now refuses payloads above `PAYLOAD_LIMIT_KG = 0.12 kg` (the
  verified limit) unless a caller explicitly opts in for bench or sim
  studies. Raise the gate only with new FEA evidence once issue #1 is closed.

## 1. Design rules applied

| Rule | How it is checked |
|---|---|
| Slow, light-duty | J2/J3 0.5 rad/s output, servos 600 counts/s (~88°/s); planner min-jerk, synchronized |
| Payload 0.25 normal / 0.5 close-in / 0.38 at full horizontal reach | `rebuild/model/torque_env.py`: 0.38 kg anywhere in the limits (incl. full horizontal reach, TCP r up to 413 mm), 0.50 kg where TCP radius ≤ 200 mm from the J1 axis, 0.25 kg = thermal/continuous case. 133,832 poses (4° grid on J2–J4 + 40k Monte-Carlo + J5-horizontal family); FK checked against robot-os to 1e-16 m |
| SF 2 on the real worst-case static torque | "Real" mass model: measured cyclo module 0.268 kg (not the 0.300 placeholder), STS3250 74.5 g at J4, rebuild wrist solids, plus a fastener/cable allowance (64 g, estimated). The actuator check uses the min SF over 0…T_worst because the contact SF is non-monotonic in torque (§4) |
| Printed cycloidal actuators in PETG-CF, steel dowel ring pins | Mid-task scope change from you: the bought 6702/6808/685 ball bearings and the dowels stay; discs, housing, carrier, hub and rings are PETG-CF |
| Bambu A1 printable | Every printed part ≤ 192.5 mm (carrier tray), watertight, orientation in `rebuild/PRINT_LIST_REBUILD.md` |
| STS3250 on J1 and J4 | Yes. Mass and ratings corrected everywhere (stall 4.90 / rated 1.569 N·m, 74.5 g [S Feetech ds A/0]) |
| J1 ±150° | robot-os, firmware, MuJoCo (the F2 sim had ±180°) |

## 2. Branch comparison and what was merged

`git fetch --all`, then `git diff main <branch>`:

| Branch | Relation to `main` | Content vs `main` | Picked |
|---|---|---|---|
| `main` @6e4beb5 | — | R9 wrist, fullcheck/fullfix, cyclo4, firmware v0.2, pcb13_fix, BOM | **Base** — the most complete arm |
| `arm-final2` @79394a1 | ancestor of main | D6 wrist merged into the final arm | already in main (merge = no-op) |
| `arm-wrist2` @14096c0 | ancestor of main | D6 K-KEEL wrist | already in main |
| `arm-toolchg-print` @287bb87 | ancestor of main | tool-changer print pack | already in main |
| `arm-rebuild` @dd1923d | forked at 191f69d (v3 PCB era) | old SO-ARM-style v3 structure + `stages/` prompts. vs main: 153 files added/modified, ~1300 deleted | **nothing** — superseded geometry; merging would delete the current arm |
| `arm-sim` @e5fe7ba | forked at e9271b5 | arm2b-era MuJoCo model + "demo = series of coordinated routines" | **the coordinated-routine concept and its waypoints**, re-planned by the product planner in `rebuild/sim/run_sim_rb.py`. Its meshes/params are pre-cyclo4/pre-R9 and were not used |

## 3. Audit findings (on `main`, before the rebuild)

| # | Area | Finding |
|---|---|---|
| A1 | Payload rules | The design was rated 0.25 kg. Under the real mass model the J2 worst static torque at 0.38 kg full reach is **3.05 N·m, above the 3.0 N·m firmware cap**, so main cannot hold the 0.38 kg rule |
| A2 | Actuator | cyclo4 lobe-contact SF ≥ 2 only at 0.01 mm flank clearance. Min SF over 0…3.05 N·m is 1.08 at 0.03 mm and 0.90 at 0.05 mm (contact runs onto the lobe tips, ρ +1.7 mm). The D4 "SF 2.21" figure holds only at the 0.01 mm nominal |
| A3 | Actuator | SF is non-monotonic in torque. The D4 SF-2 bisection (3.65 N·m) is not a valid bound: at 0.03 mm, SF < 2 already at 1.9 N·m |
| A4 | Wrist | At 0.5 kg: l4 arm root in-layer 16.9 MPa (SF 1.48), l4 cheek edge tension 11.0 (SF 1.13), gf lateral 14.8 (SF 1.69), l5 lip compression 16.4 (SF 0.92), tension 16.5 (SF 0.76). **At 0.25 kg the l5 lip compression is 9.54 MPa (SF 1.57)**, which FULLCHECK did not report |
| A5 | Print orientation | `final/PRINT_LIST.md` printed w_link5 "−a end on bed" (up = a). All R5–R9 FEA assumed up = h, and REFINE-LOG §14 rejects up = a (SF ≈ 1.5). **Corrected** in final/PRINT_LIST.md and the rebuild print list |
| A6 | Firmware | No Feetech torque-limit writes, so all five servos could drive to stall (4.9 / 2.94 N·m) into the printed wrist, gripper racks and yaw stop. J2/J3 current clamp sized at η = 0.7 with no stated motor-driven bound |
| A7 | Host software | `RATED_TORQUE_NM` used 0.98 N·m (STS3215) for both STS3250 joints. `gravity.py` was the stale D6 model (J4 55 g, 0.300 kg modules). The planner derated the cyclo caps by 80 % (2.4 N·m) |
| A8 | Sim | F2 MuJoCo: J1 ±180°, J1 force 0.98 N·m (STS3215 value), J2/J3 3.5/2.25 (stale), no payload, no coordinated motion. arm-sim's demo used old geometry |
| A9 | Carrier PCB vs base | The 135×115 mm board (4× M3 at 127×107) and both ESCs have **no location**. The base plate is 140×200 mm with the 92×92 mm J1 drum centred, leaving two 54 mm strips |
| A10 | BOM | 3×18 wrist dowel was TBC. 6702 spec did not exclude the stainless W61702 (C0 0.29 kN — SF 1.94 at the new loads) |
| A11 | Kinematics | J2→TCP 380.5 mm (want 375 ± 10). J2 +60…+70° drives the wrist into the base plate (1.8 cm³); the planner has no floor check |

## 4. Actuator (J2/J3) — cyclo5, drop-in for cyclo4

Same envelope (Ø57 × 55.0 mm) and the same link interfaces (back PCD 50
6× M3; output PCD 27 / dowels PCD 24), so no arm part changes.
`rebuild/cyclo5/` (build123d CAD, STL/STEP in `out/`, all gates pass).

| Change | Why |
|---|---|
| E 0.42 → 0.46 (K1 0.733 → 0.803) | keeps the loaded pins on the concave flank as clearance grows |
| Smooth lobe-tip relief h 0.03 mm from 50 % lobe height (C1, `cyc.profile`) | stops tip contact. Chosen by `sweep8/9.py` (24 profiles × 4 clearances × 14 torques) |
| Discs 4.25 → 5.00 mm | +18 % line length. Hub flange 4 → 3 mm and carrier plate 3.0 → 2.5 mm recover the axial space; L stays 55.0 |
| Ring pins Ø3×10 → Ø3×12; output pins Ø3×12 → Ø3×14 (4.1 mm press) | cover the thicker discs |
| Nominal flank clearance 0.01 → 0.03 mm | print-realistic target, verified robust |
| 12 OD weight-relief flutes (2 mm) over the motor zone | housing FEA SF ~790; −3 g per module |

`rebuild/cyclo5/verify_act5.txt` uses the same `load_model.py` physics for
both geometries (n_θ = 25, 0.25 N·m torque grid). T_worst J2 = 3.05 N·m, J3 =
1.95 N·m; the J2 cap is 3.3 N·m.

| Flank clearance | cyclo4 min SF 0…3.05 | **cyclo5 min SF 0…3.05** | cyclo5 min SF 0…3.3 | cyclo5 SF @ J2 worst | cyclo5 SF @ J3 worst |
|---|---|---|---|---|---|
| 0.01 mm | 1.91 | **3.20** | 3.20 | 3.38 | 3.96 |
| 0.03 mm | 1.08 | **2.14** | 2.09 | 2.13 | 2.41 |
| 0.05 mm | 0.90 | **1.87** | 1.82 | 1.86 | 2.49 |
| 0.08 mm | 0.83 | **1.71** | 1.67 | 1.70 | 1.95 |

Other actuator checks:

- 6702 eccentric bearing at J2 worst: 134–150 N. Static SF against the
  chrome-steel C0 of 0.58 kN is **3.9–4.3** (2.6 at the motor-driven bound).
  Against stainless W61702 (0.29 kN) it would be 1.94, so the BOM now
  mandates chrome.
- Output-pin bearing in the disc: 6.2 MPa (7.2 before).
- Flank backlash share: 0.21° at 0.03 mm. The out-pin holes add ≤ 0.83°.
- Gates: CYC PASS, ACT PASS, part interference 0 (`interf.py`; only the
  designed out-pin press fit), module mass 268 g (cyclo4 266 g).

## 5. Wrist — before/after FEA at 0.5 kg

Same decks, BCs and allowables as R9, and the governing-case subset of its
campaign (`rebuild/wrist/run_focus.py`). Allowables are in-layer VM 25,
layer-normal tension 12.5 / compression 15, interlayer shear 8 MPa
(6.1 MPa lower bound in brackets). SF 2 gates are 12.5 / 6.25 / 7.5 / 4.0.

| Part | Change | Before (R9, re-run) | After | SF 2 @ 0.5 kg |
|---|---|---|---|---|
| w_link4 | U-yoke arm plate 2.8 → 4.3 mm, grown +b | arm-root VM_in 16.92–17.58 (SF 1.42–1.48); τ 4.87 (1.64) | VM_in 11.03–11.94 (**2.09–2.27**); τ 3.64–3.89 (**2.06–2.20**) [1.57–1.68 vs 6.1] | PASS except the cheek edge ↓ |
| w_link4 −b cheek / rib-end corner (42, −15.4, 32.5) | — (a tapered rib was tried and was worse: 14.2) | layer-normal tension +11.0 (1.13) | **+8.57 (1.46)**. R9 classed this as a divergent free-edge singularity with interior field ~0 | **FAIL raw** (issue #2) |
| w_grip_frame | cheeks 2.4 → 3.2 mm, rib to b 17.8 | lat/roll VM_in 14.82 (1.69), tension 7.68 (1.63) | VM_in ≤ 10.74 (**2.33**), tension ≤ 6.16 (**2.03**), τ ≤ 2.94 (**2.72**) | **PASS** |
| w_j4_cradle | none | all ≤ 3.72 MPa | same (SF ≥ 6.4) | **PASS** |
| w_link5 | **none kept** — round 1 (detached cheek: τ 6.47, comp 14.57) and round 2 (0.6 mm ceiling fillets: τ 7.09, comp 15.54) were both worse and were reverted | comp 16.36 (**0.92**), tension (flop) 16.52 (**0.76**), τ 5.34 (1.50) | unchanged | **FAIL** (issue #1) |

**w_link5 payload sweep** (R9 = final geometry, worst over keel/flop/up):

| Payload | Compression (gate 7.5) | Tension (gate 6.25) | τ (gate 4.0) | Status |
|---|---|---|---|---|
| 0.15 kg | 6.79 | **6.95** | 2.28 | FAIL (tension) |
| 0.20 kg | 8.16 | 8.32 | 2.73 | FAIL |
| 0.25 kg | 9.54 | 9.69 | 3.18 | FAIL |
| 0.38 kg | 13.09 | — | 4.28 | FAIL |
| 0.50 kg | 16.36 | 16.52 | 5.34 | FAIL |

**0.12 kg solved** (`fea_r9/l5_scrann_p12*_r9rep.txt`, all six directions):
tension 6.12 (flop, **SF 2.04**), compression 5.96 (SF 2.52), τ 2.01 (SF 3.98;
3.03 against the 6.1 bound), VM_in ≤ 5.48. **Every metric passes, so 0.12 kg
is the proven limit.**

**J5-limit variant** (`var_j5lim/`): the loft diagnostic
(`loft_diag.txt`, J4 × J5 at 4° steps) shows that |J5| ≤ 23° removes every
phantom intrusion, so the relief can go. With a full 4.0 mm plate at
0.5 kg: compression 12.43, tension 12.55, τ 3.53. That is better, but it
still FAILS compression and tension. The lip is not the only cause: the
up = h cheek/plate re-entrant corner itself is overloaded.

Wrist geometry checks (`wrist_checks_rb.txt`, final parts), 44 PASS / 0 FAIL:

- reach J2→TCP 380.5 mm
- horn and pocket fits 0.00 mm³
- J4 −95…+85°, J5 ±70°, J6 ±180° free
- J3 −180…+35°, J2 −125…+60°
- l4 × cradle swept clearance 0.50 mm (gate 0.50), l4 × J4 case 0.55 mm
- plug channels empty, overhang audit pass

Wrist + gripper mass 0.240 → 0.242 kg (l4 +0.55 g, gf +0.90 g).

## 6. Joints, servos, firmware caps

Real mass model, payload envelope (`torque_env.py --real`):

| Joint | Worst static (before model → after real) | Limit | SF / utilisation |
|---|---|---|---|
| J1 STS3250 | 0 (yaw, no gravity) | torque limit 40 % = 1.96 N·m | — |
| J2 cyclo5 | 2.98 → **3.05 N·m** (0.38 kg, back horizontal reach) | cap 3.0 → **3.3** | lobe SF ≥ 2.09 (≤ 0.03 mm) |
| J3 cyclo5 | 1.91 → **1.95 N·m** (0.5 kg close-in) | cap 2.0 → **2.2** | lobe SF ≥ 2.41 at J3 worst |
| J4 STS3250 | 0.84 → **0.85** | stall 4.90 / rated 1.569; limit 22 % = 1.08 | **SF 5.8 vs stall**, 54 % rated |
| J5 STS3215 | 0.57 → **0.58** | stall 2.94 / rated 0.981; limit 26 % = 0.76 | **SF 5.1 vs stall**, 59 % rated |
| J6 STS3215 | 0.008 | limit 20 % = 0.59 | — |
| Gripper STS3215 | 0.5 kg needs ≥ 12.3 N/finger (μ 0.4 [U], SF 2) | limit 15 % = 0.44 N·m → 27.5 N/finger (m1 16T, r 8 mm) | hand calcs at 27.5 N: finger root bending 4.95 MPa (4 × 25.2 mm section, 12.1 mm lever, in-layer) SF 5.0 vs 25; printed rack tooth (Lewis, b 6 mm, m 1, Y 0.48) 9.5 MPa SF 2.6 |

Firmware (`firmware/base-node`, `firmware/joint-driver`), FW 0.3.0. Both
targets **build clean** (PlatformIO 6.1.18: ESP32-S3 RAM 6.0 % / flash
8.6 %; G431 RAM 14.5 % / flash 39.1 %).

- J2/J3 phase clamps are now 4.08 / 2.72 A. At η 0.7 [U] the arm can lift the
  worst static loads. The motor-driven bound at η → 1 is 4.71 / 3.14 N·m, and
  the J2 lobe SF there is ≥ 1.82–2.0 at ≤ 0.03 mm (fault case).
- New `FT_TORQUE_LIMIT` = {400, 220, 260, 200, 150} (J1, J4, J5, J6, grip),
  written at boot and on every ARM.

robot-os changes, **86/86 tests pass** (84 before, 4 updated, 2 added):

- `config.py`: rated torques, caps, per-joint derate (J2/J3 = full cap),
  servo torque limits, `PAYLOAD_LIMIT_KG = 0.12`.
- `gravity.py`: regenerated from the real mass model.
- `planner.check_payload` added.

## 7. MuJoCo sim with coordinated motion

`rebuild/sim/`. The model is built from the actual meshes (masses from
PETG-CF 1.31 g/cc × fill plus datasheet vendor masses). Joint limits come
from config and actuator force limits equal the firmware caps. J2/J3 carry
reflected rotor inertia, and there is a payload body at the TCP. Routines are
planned by the **product planner** (synchronized min-jerk, velocity and
acceleration limits, torque gate) and streamed at 50 Hz with velocity
feed-forward.

| Check | Before (main caps, `--before`) | After |
|---|---|---|
| Static gravity, sim vs design model (7 envelope poses) | sim/model 0.954–0.993 | **0.957–0.994** (sim 1.034 kg moving mass vs model 1.117; model is conservative) |
| Hold at home, max error | 0.16° | 0.16° |
| pick & place / wide sweep @ 0.25 kg | track ≤ 0.50°, effort ≤ 0.65 cap | track ≤ 0.50°, effort ≤ **0.59** |
| reach & wave, fold & unfold @ 0 kg | ≤ 0.37°, ≤ 0.49 | ≤ 0.37°, ≤ 0.45; TCP z min 84 mm |
| **full reach @ 0.38 kg** (to 413 mm, J1 150° back reach) | J2 **at its 3.0 N·m cap** (saturated 0.2 % of samples) | J2 **0.94** of 3.3, no saturation, track 0.69° |
| **close-in @ 0.5 kg** | J3 0.98 of 2.0 | J3 **0.89** of 2.2, track 0.82° |
| Joint speed / limits | ≤ 1.01 × vmax | ≤ 1.01 × vmax, J1 stays in ±150° |
| Planner gate | — | 0.5 kg back reach refused (J2 3.51 > 3.3); 0.6 kg close-in refused (J3 2.21 > 2.2); 0.38 / 0.5 kg in-envelope pass the torque gate and are refused only by the 0.12 kg rating gate |

Frames: `rebuild/renders/sim_coordinated_frames.png`.

## 8. Main structure FEA (bolted/pinned per-part pipeline, re-run)

Same pipeline as FULLCHECK (`rebuild/mainfea/`), with the new wrenches from
`rb_loads.py`. Each part is run at two load cases:

- the envelope pose with the largest |M| at its joint
- the FULLCHECK pose direction with the envelope payload at that pose

The lower SF governs. Before = FULLCHECK at 0.25 kg. Allowables: VM 25,
normal 12.5, compression 15, shear 8 MPa.

| Part | Before SF @0.25 kg (FULLCHECK) | After SF, envelope max-|M| pose | After SF, FULLCHECK pose dir. @ envelope payload | Governing after | SF2 |
|---|---|---|---|---|---|
| cy2_carrier | 71.67 (shear) | 53.61 (shear) | - | **53.61 (shear)** | PASS |
| cy2_housing | 786.62 (comp) | 699.71 (norm) | - | **699.71 (norm)** | PASS |
| cy2_out_flange | 30.53 (norm) | 27.77 (norm) | - | **27.77 (norm)** | PASS |
| dogleg_l | 3.34 (comp) | 4.35 (comp) | - | **4.35 (comp)** | PASS |
| dogleg_r | 3.22 (comp) | 4.08 (comp) | 2.75 (comp) | **2.75 (comp)** | PASS |
| fore_l2 | 3.16 (comp) | 1.75 (comp) | 2.39 (comp) | **1.75 (comp)** | FAIL |
| fore_r2 | 10.03 (comp) | 6.59 (comp) | - | **6.59 (comp)** | PASS |
| front_spacer_j2 | 7.18 (comp) | 6.64 (comp) | - | **6.64 (comp)** | PASS |
| front_spacer_j3 | 17.99 (comp) | 9.87 (comp) | - | **9.87 (comp)** | PASS |
| link1 | 3.44 (comp) | 3.04 (norm) | - | **3.04 (norm)** | PASS |
| upper_back | 5.62 (comp) | 3.23 (comp) | - | **3.23 (comp)** | PASS |
| upper_out | 6.28 (comp) | 3.23 (comp) | 4.98 (comp) | **3.23 (comp)** | PASS |
| back_spacer_j2 (scaled) | 23.73 (comp) | - | - | **19.33 (comp, x1/1.23)** | PASS |
| back_spacer_j3 (scaled) | 43.04 (comp) | - | - | **27.74 (comp, x1/1.55)** | PASS |
| base_link (scaled) | 75.17 (comp) | - | - | **61.86 (comp, x1/1.22)** | PASS |
| base_plate (scaled) | 3462.01 (shear) | - | - | **2849.22 (shear, x1/1.22)** | PASS |
| base_reinf (scaled) | 15.80 (comp) | - | - | **13.00 (comp, x1/1.22)** | PASS |
| cy3_carrier (scaled) | 146.85 (shear) | - | - | **94.63 (shear, x1/1.55)** | PASS |
| cy3_housing (scaled) | 1662.86 (norm) | - | - | **1071.56 (norm, x1/1.55)** | PASS |
| cy3_out_flange (scaled) | 61.47 (comp) | - | - | **39.61 (comp, x1/1.55)** | PASS |
| flange_j2 (scaled) | 28.44 (comp) | - | - | **23.17 (comp, x1/1.23)** | PASS |
| flange_j3 (scaled) | 79.42 (comp) | - | - | **51.18 (comp, x1/1.55)** | PASS |
| j1_cradle (scaled) | 7636.20 (comp) | - | - | **6284.56 (comp, x1/1.22)** | PASS |
| j4_cradle (scaled) | 841.42 (comp) | - | - | **496.96 (comp, x1/1.69)** | PASS |
| yaw_limit (scaled) | 311.24 (shear) | - | - | **256.15 (shear, x1/1.22)** | PASS |

Reading the table:

- **Re-run** rows were solved on this branch: the cl 2.0 mesh, plus cl 1.4
  for the binding parts. Fine-mesh values govern where present.
- The fore_l2 FULLCHECK-direction run converged (2.40 → 2.39). The
  envelope-direction run did not (2.21 → 1.75) — that is issue #2.
- dogleg_r alt is coarse-only (2.75). FULLCHECK's coarse → fine shift for
  that part was −6 %, which would put it at about 2.6.
- **(scaled)** rows were not re-run (host time budget). They are the
  FULLCHECK SF divided by the worse of the |M| and |F| load ratios over both
  after-cases. This is linear elastic, so it is exact for the same pose
  direction.
- The cy3 cyclo5 parts are bounded by the re-run cy2 parts: same geometry,
  1.56× the wrench.
- Load cases are in `rebuild/mainfea/loads.json` and `loads_alt.json`, raw
  results in `res_*.txt`.

## 9. Print orientation, fit, fasteners, wiring, PCB/base, BOM

- **Print**: `rebuild/PRINT_LIST_REBUILD.md` covers orientation, the w_link5
  up = h correction, disc 100 % infill at 0.12 mm layers, and the coupon to
  0.00–0.03 mm.
- **Fit / backlash acceptance**: total output backlash ≤ 1.05° with the motor
  locked, reject > 1.2°.
- **Fasteners**: unchanged except ring pins Ø3×12, output pins Ø3×14, and the
  hub flange M3×5 with 1.3 mm under-head (≤ 0.5 N·m + Loctite 243).
- **Carrier PCB**: new **`rebuild/electronics/carrier_tray.stl/.step`**
  (150 × 192.5 × 30 mm, 128 cc, A1-printable, watertight). It holds the
  v1.3 board on 4 standoffs with M3 inserts on its 127 × 107 hole pattern,
  plus two ESC bays. It bolts to the base plate's +y strip with 2× M3 into
  inserts, and its overlap with base_plate / base_link / base_reinf /
  j1_cradle is 0.00 mm³.
- **Wiring**: routing inside the arm is unchanged (`ROUTING_GUIDE.md`). The
  tray adds a 40 mm cable notch toward the base and a side port for XT60,
  USB and e-stop.
- **BOM**: `rebuild/BOM_REBUILD_GBP.csv`, 57 lines.
  - Lines changed: 3×12 ring pins, 3×14 output pins, chrome 6702, priced
    3×18 dowel, printed tray.
  - Before: £674.07 verified / £825.16 all-in + 1 TBC.
  - After: **£663.97 verified / £825.56 all-in, 0 TBC**. Verified drops only
    because the 3×12 box line is re-marked [U] — the same supplier listing,
    but the variant price is not confirmed.

## 10. Before → after summary

| Item | Before (main) | After (this branch) |
|---|---|---|
| Real worst J2 / J3 static torque | 3.05 / 1.95 N·m vs caps 3.0 / 2.0 (**J2 under-capped**) | caps 3.3 / 2.2, sim effort ≤ 0.94 |
| Lobe min SF over 0…T_worst at 0.01 / 0.03 / 0.05 / 0.08 mm | 1.91 / 1.08 / 0.90 / 0.83 | **3.20 / 2.14 / 1.87 / 1.71** |
| 6702 static SF @ J2 worst | 4.5 (chrome C0) | 3.9 (chrome mandated; 1.94 if stainless) |
| w_link4 governing SF @ 0.5 kg | 1.48 (VM), 1.13 (edge) | **2.09** (VM), 2.06 (τ), 1.46 (edge) |
| w_grip_frame governing SF @ 0.5 kg | 1.47–1.69 | **2.03** |
| w_link5 governing SF @ 0.5 / 0.25 kg | 0.76 / 1.29 | unchanged (issue #1) |
| Main links min SF | 3.16 @ 0.25 kg | 1.75 fore_l2 (envelope direction, conservative BC, issue #2; 2.39 in the FULLCHECK direction); every other part ≥ 2.75 at the 0.38 / 0.5 envelope (§8) |
| Servo torque limits | none | 5 registers set + re-asserted |
| Planner mass model / J4 rating | stale D6, 0.98 N·m | real model, 1.569 N·m |
| Sim | J1 ±180, stale forces, no payload | J1 ±150, firmware caps, payload, 6 planner-streamed routines |
| PCB/ESC location | none | printed tray |
| Arm mass (real model incl. 64 g hardware allowance) | 1.120 kg (cyclo4 modules 266 g) | 1.117 kg (cyclo5 modules 268 g incl. −3 g flutes each; wrist +1.5 g) |
| Tests | 84 pass | 86 pass |
| Verified payload (SF 2, every node) | claimed 0.25 kg | **0.12 kg** (planner gate). Actuators, other links and servos: 0.38 / 0.5 kg |

## 11. Remaining issues, ranked (each with an exact fix spec)

### 1 — CRITICAL: w_link5 misses SF 2 above 0.12 kg

**Problem.** Layer-normal tension and compression peak at the relief lip /
cheek-plate re-entrant corner (26.2, ±13.2, −6.2) in the W frame.

**Fix — split the part.** The failure is a layer-interface stress at the
plate/cheek junction in an up = h print. A J5 limit alone does not fix it
(§5 variant). Steps in `rebuild/wrist/`:

1. In `p_wrist_rb.py` add `w_link5_plate()`: the current `w_link5()`
   intersected with `box(14.0, 66.0, -17.5, 17.5, -6.15, -2.15)`, plus 4×
   Ø4.6 × 5.7 insert pockets from the underside at (a, b) = (28.5, ±14.0)
   and (40.0, ±14.0).
2. Add `w_link5_cage()`: `w_link5()` minus that box, with 4× Ø3.4 through
   holes on the same (a, b), coaxial in h.
3. Raise the cheek tops under the plate to h = −6.15 over a 28–46. Keep the
   R9 cage outline elsewhere.
4. In `build_wrist_rb.py`, export `fix_w_link5_plate` and `fix_w_link5_cage`.
5. In `rebuild/wrist/fea/run_r9fea.py`, add part keys `l5p` (layer axis z,
   STEP fix_w_link5_plate) and `l5c` (layer axis y, STEP fix_w_link5_cage).
6. In `msh2_r9.py`, copy `l5_case` to `l5p_case`: the horn annulus fixed,
   the wrench applied at the 4 insert faces. Copy it to `l5c_case`: fix the
   4 screw-hole bands, apply the same wrench at the case pocket.
7. Run `run_focus.py` with `{l5p,l5c}_scrann{,_flop,_up,_lat,_roll,_comb}`.

**Acceptance** at 0.5 kg: VM_in ≤ 12.5, tension ≤ 6.25, compression ≤ 7.5,
τ ≤ 4.0 MPa on both parts. Then re-run `wrist_checks_rb.py` (ROM / clearance
must stay all PASS), set `config.PAYLOAD_LIMIT_KG = 0.5` (or the proven
bound), and add M3×8 ISO 7380 ×4 + inserts ×4 to the BOM.

### 2 — HIGH: fore_l2 at the 0.5 kg close-in wrench

**Problem.** Layer-normal compression next to cross-tie bore (53.6, 202.7)
is 8.58 MPa (cl 1.4, SF 1.75) against 6.77 MPa at cl 2.0 — not converged.
The BC is conservative: the full wrench goes through the 4 tie bores.

**Fix.**

1. In `cad/arm2b/p_arm2b.py` `fore2(side)`, add an outer-face boss Ø10 ×
   1.0 mm (y −36.6 → −37.6 for L, +36.6 → +37.6 for R) at each `FORE_TIE`
   (x, z) of `fullcheck/fea/fc_deck.py`. Re-drill Ø3.4 through.
2. Specify DIN 9021 M3 washers (Ø9) under both heads.
3. Rebuild arm2b, then run `rebuild/mainfea/run_fcfea.py fore_l2 2.0 1.4`
   and `... 1.0` (fine). Use `loads.json` and `loads_alt.json` (`RB_LOADS`).
4. Re-run `rebuild/wrist/wrist_checks_rb.py`; J3 / J5 ROM must stay PASS.

**Acceptance:** governing SF ≥ 2 with the cl 1.4 → 1.0 peak change ≤ 15 %.
If the boss is not enough, fall back to a 5.0 mm plate (`FORE_L_Y` /
`FORE_R_Y` grown outward by 1 mm) and repeat the same checks.

### 3 — HIGH: w_link4 cheek / rib-end corner peel

**Problem.** Layer-normal tension at (42, −15.4, 32.5) is 8.57 MPa at 0.5 kg
(gate 6.25).

**Fix.** In `p_wrist_rb.w_link4()`, after the rib box, fillet the rib's
bottom (h = 32) end (a = 42) edge with r = 2.0. Select the edges with
`s.edges()` filtered by `abs(center.X-42)<0.3 and abs(center.Z-32)<0.3 and
-30.7<center.Y<-12.7` and apply `s = s.fillet(2.0, sel)`.

Re-run `l4_scrann_{lat,roll,comb}` at cl 1.5 and l4_scrann_lat at cl 0.8
(`CONVERGE_CL`). **Acceptance:** tension ≤ 6.25 MPa, or a converged interior
value ≤ 6.25 MPa at 0.5 mm depth (report both).

### 4 — HIGH: cycloid SF depends on as-built clearance

**Problem.** Lobe SF ≥ 2 holds only at ≤ 0.03 mm (1.87 at 0.05 mm).

**Fix (build gate, already in the print list).** Coupon first. After run-in,
locked-motor backlash must be ≤ 1.05° total. If it is above, reprint both
discs with the slicer XY hole/contour compensation reduced by 0.02 mm and
repeat. Do not load J2 above 0.25 kg until a unit passes. No geometry change.

### 5 — MEDIUM: tray and wrist are unguarded desk obstacles

**Problem.** The carrier tray (x ±75, y 100–293, z < 40 mm) and the wrist
below the table plane (J2 > +60°) are obstacles the planner does not see.

**Fix.** In `software/robot-os/soma_arm/planner.py` `check_in_limits`,
compute `ArmKinematics().joint_positions(q)` for points J4, J5, J6 and TCP.
Raise `PlanError` if any z < 0.020 m, or if a point lies inside the
axis-aligned box (−0.080, 0.095, 0)–(0.080, 0.300, 0.045) m. Add tests for
J2 = +68° with J3 = 0 and for a pose over the tray.

### 6 — MEDIUM: [U] actuator constants

**Problem.** Motor Kt 0.0289 N·m/A (from KV), η 0.7, PETG-CF allowables and
the Feetech register-to-torque linearity are all unverified.

**Fix (bench, before any payload test).**

1. Hang 0.5 kg at 0.20 m on a locked J2 output and log iq at hold, raise and
   lower. Compute η = T/(iq·Kt·40) in each direction.
2. If η_fwd > 0.75, reduce `J2_TORQUE_CAP_NM` so that I_cap·Kt·40 ≤ 4.71 N·m.
3. For each servo, read Present_Load at its torque-limit register value
   against a spring scale. Record the results in `docs/bringup.md`.

### 7 — LOW: out-pin lost motion

**Problem.** The out-pin holes (CLR_OUT 0.12) add ≤ 0.83° backlash.

**Fix (optional).** Set `rebuild/cyclo5/ap.py` CLR_OUT 0.12 → 0.07,
rebuild the discs, re-run `cyc.py` (gate: disc r_min − hole outer ≥ 1.6)
and `verify_act5.py`.

### 8 — LOW: J1 STS3250 torque limit is a judgement value

**Problem.** The 40 % value is not derived from a load case.

**Fix.** Measure J1 friction and inertia torque at 600 counts/s with the
arm extended. Set the limit to max(1.5 × measured, 25 %) and keep the
config.h / config.py mirror test passing.

## 12. Files

| Area | Path |
|---|---|
| Actuator | `rebuild/cyclo5/` — ap / cyc / load_model / p_act / build, out/*.stl,*.step, verify_act5.txt, sweeps |
| Wrist | `rebuild/wrist/` — ap_rb, p_wrist_rb, build, out/, fea*/ summaries, loft_diag, var_j5lim/, wrist_checks_rb.txt |
| Main FEA | `rebuild/mainfea/` |
| Torque model | `rebuild/model/torque_env.py` |
| Sim | `rebuild/sim/` (build_mjcf_rb.py, run_sim_rb.py, sim_results_{rb,before}.json) |
| Assembly | `rebuild/assembly/out/assembly.stl`, `assembly.step.gz` (73 parts, 165 solids) |
| Renders | `rebuild/renders/` |
| BOM / print | `rebuild/BOM_REBUILD_GBP.csv`, `rebuild/PRINT_LIST_REBUILD.md` |
| Tray | `rebuild/electronics/` |
| Firmware / host | `firmware/`, `software/robot-os/` |

Scratch FEA/mesh outputs were deleted after each run (gitignored).
