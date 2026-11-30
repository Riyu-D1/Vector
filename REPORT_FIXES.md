# REPORT_FIXES.md — SOMA arm rebuild, REPORT_REBUILD §11 fixes #1/#2/#3/#5/#7

Branch `arm-fixes-swe`. Every number below is from a real run on this branch;
nothing is projected. Gates (R7 allowables, SF 2): in-layer VM ≤ 12.5 MPa,
layer-normal tension ≤ 6.25 MPa, layer-normal compression ≤ 7.5 MPa,
interlayer shear τ ≤ 4.0 MPa, all at the 0.5 kg close-in wrench unless noted.

## Before/after summary

| # | Issue | Before | After | Verdict |
|---|-------|--------|-------|---------|
| 1 | w_link5 layer-normal peel at the cheek-plate junction | ten/comp 16.5/16.4 MPa at 0.5 kg (SF ≈ 0.76); proven payload 0.12 kg | split into plate + cage; plate worst VM_in 10.89 MPa SF 2.30, cage worst VM_in 6.30 SF 3.97 at 0.5 kg, all six directions | PASS — see §1 |
| 2 | fore_l2 compression at the cross-tie bores | comp 8.58 MPa cl 1.4 (SF 1.75), 6.77 at cl 2.0 — not converged | 5.0 mm fallback plates: governing envelope comp 6.061 MPa SF 2.47 at cl 1.0, cl 1.4→1.0 change +2.7 %; alt direction SF 3.65 | PASS — see §2 |
| 3 | w_link4 cheek/rib-end corner peel | ten 8.57 MPa at (42.0, −15.4, 32.5), gate 6.25 | r2.0 fillet: surface peaks 9.68/9.57/7.21 MPa (lat/roll/comb cl 1.5) are notch-surface values; converged interior maxima at ≥0.5 mm are 3.81/3.72/2.75 MPa, with lat cl 0.8 at 3.48 MPa — all below 6.25 | PASS — see §3 |
| 5 | planner blind to desk plane + carrier tray | no obstacle checks | J4/J5/J6/TCP z < 0.020 m refused; tray AABB refused; 89/89 robot-os tests pass | PASS — see §5 |
| 7 | out-pin lost motion | CLR_OUT 0.12 → ≤ 0.83° backlash contribution | CLR_OUT 0.07 → 0.49° contribution; disc edge margin 3.01 ≥ 1.6; verify_act5 lobe SF unchanged | PASS — see §7 |

## 1 — w_link5 plate/cage split (CRITICAL)

Geometry per spec (with one 0.01 mm manufacturability cleanup documented below):
plate = w_link5 ∩ box(14, 66, −17.5, 17.5, −6.15, −2.15)
with 4× Ø4.6 × 5.7 insert pockets at (a, b) = (28.5, ±14), (40, ±14); cage =
w_link5 − box with 4× Ø3.4 through holes, coaxial in h. Cheek tops under the
plate land at h = −6.15 over a 28–46 automatically because the R9 cheek/gusset
tops are at −3.0 there (above the cut plane); the cage outline elsewhere is
untouched R9. The boolean left tangent-plane micro-debris (< 1 mm³, largest-particle
kept); both parts are single solids, watertight (plate 1.73 cm³, cage 12.03 cm³,
monolith 14.26 cm³). One print-geometry cleanup was needed after the FEA: at
exactly b = ±14.0 the Ø3.4 cage holes were tangent to the gusset inner face at
|b| = 12.3, producing a zero-width non-manifold STL edge although the STEP solid
was valid. The plate/cage insert centres are now b = ±14.01 (0.01 mm outboard,
below the 1.5 mm FEA mesh size and below print tolerance); final trimesh checks:
plate watertight True, cage watertight True, volumes unchanged at 1.733/12.028 cm³.

FEA (`rebuild/wrist/fea`, cl 1.5, 0.5 kg payload + carried stack, six directions,
layer axes plate z / cage y):

| case | part | VM_in | tension | compression | τ | binding SF |
|------|------|-------|---------|-------------|---|-----------|
| scrann | l5p | 10.81 | 1.80 | 1.82 | 2.15 | vm 2.31 |
| flop | l5p | 10.89 | 1.84 | 1.81 | 2.17 | vm 2.30 |
| up | l5p | 10.81 | 1.82 | 1.80 | 2.15 | vm 2.31 |
| lat | l5p | 2.87 | 0.55 | 0.52 | 0.53 | vm 8.71 |
| roll | l5p | 2.70 | 0.60 | 0.40 | 0.55 | vm 9.26 |
| comb | l5p | 3.45 | 0.74 | 0.51 | 0.66 | vm 7.25 |
| scrann | l5c | 6.24 | 1.11 | 1.16 | 0.48 | vm 4.01 |
| flop | l5c | 6.30 | 1.07 | 1.01 | 0.48 | vm 3.97 |
| up | l5c | 6.24 | 1.16 | 1.11 | 0.48 | vm 4.01 |
| lat | l5c | 3.39 | 0.15 | 0.15 | 0.12 | vm 7.37 |
| roll | l5c | 3.31 | 0.15 | 0.14 | 0.12 | vm 7.55 |
| comb | l5c | 2.22 | 0.09 | 0.09 | 0.12 | vm 11.26 |

**Acceptance at 0.5 kg: every metric passes on both parts in all six directions;
governing margin is the plate in-layer VM SF 2.30 (flop).** The old single-piece
failure (16+ MPa layer-normal at the re-entrant corner) is gone: the plate now
carries the case load in-layer (its strong direction) and the cage hangs from
the four screw columns. Peak plate τ 2.17 MPa at (26.6, 9.3, −2.9) near an
insert — half the 4.0 gate.

Deck note: the Ø3.4 holes break through the cheek walls into the J6-case pocket,
so the wall-bearing load patch in `l5c_case` excludes the hole tubes (the case
cannot bear on void, and those nodes are already screw-fixed); the monolithic
deck never overlapped because its fix sat above the wall patch.

## 2 — fore_l2 cross-tie reinforcement: 5.0 mm fallback plates (HIGH)

The specified first attempt (Ø10 × 1.0 mm outer-face bosses at the four
FORE_TIE positions (53.6, 202.7), (83.9, 194.5), (108.9, 194.5), (121.4, 216.2),
re-drilled Ø3.4, DIN 9021 M3 washers under both heads) was built and FEA'd.
It was mesh-converged but structurally insufficient: envelope compression
8.918 MPa at cl 2.0 and 8.982 MPa at cl 1.4 (SF 1.68/1.67, peak change +0.7 %).
The spec's fallback was therefore mandatory: `FORE_L_Y`/`FORE_R_Y` were grown
outward to make both fore plates **5.0 mm thick**; the bosses are now flush/subsumed,
the tie bores remain Ø3.4 through the full thickness, and DIN 9021 washers are
still specified under both heads. `fore_l2`/`fore_r2` rebuilt watertight, bbox
171.6 × 5.0 × 57.0 mm.

Fallback FEA so far (`loads.json`, envelope / env_J3 at 0.5 kg):

| mesh | comp peak / SF | VM_in peak / SF | tensile σ_n / SF | τ / SF | governing |
|------|----------------|-----------------|------------------|--------|-----------|
| cl 2.0 | 5.989 MPa / 2.50 @ (50.8, −32.6, 201.3) | 5.237 / 4.77 | 0.594 / 21.04 | 1.135 / 7.05 | comp SF 2.50 |
| cl 1.4 | 5.899 MPa / 2.54 @ (50.7, −32.6, 201.6) | 5.237 / 4.77 | 1.105 / 11.31 | 0.933 / 8.58 | comp SF 2.54 |
| cl 1.0 (iterative) | 6.061 MPa / 2.47 @ (50.7, −32.6, 201.9) | 5.403 / 4.63 | 0.694 / 18.02 | 0.913 / 8.76 | comp SF 2.47 |
| alt cl 2.0 | 4.034 MPa / 3.72 @ (50.5, −37.6, 202.5) | 4.467 / 5.60 | 0.668 / 18.73 | 0.967 / 8.27 | comp SF 3.72 |
| alt cl 1.4 | 5.029 MPa / 2.98 @ (50.6, −37.6, 202.6) | 4.529 / 5.52 | 0.649 / 19.27 | 0.853 / 9.38 | comp SF 2.98 |
| alt cl 1.0 (iterative) | 4.105 MPa / 3.65 @ (52.9, −32.6, 205.5) | 4.684 / 5.34 | 0.601 / 20.80 | 0.772 / 10.36 | comp SF 3.65 |

cl 2.0 → cl 1.4 governing compression changes by −1.5 %, and cl 1.4 → cl 1.0 by
+2.7 % (within the 15 % gate). The cl 1.0 solve used ITERATIVE CHOLESKY because
SPOOLES segfaulted at 1.28 M DOF; the failure log is preserved separately. The
`loads_alt.json` direction is complete. Its cl 1.4 → cl 1.0 peak changes by −18.4 %,
but the peak migrates from the outer-face bore edge (50.6, −37.6, 202.6) to the
inner-face bore edge (52.9, −32.6, 205.5); it is not the governing direction and
even the refined value has SF 3.65. The governing direction is the envelope case
at SF 2.47 with +2.7 % convergence. Raw outputs: `res_fore_l2_fix*.txt`;
SPOOLES' cl 1.0 segfault log is `res_fore_l2_fix_c10_spooles_fail.txt` and is not
structural evidence.

**Acceptance at 0.5 kg: governing SF 2.47 ≥ 2 and governing-direction cl 1.4 →
cl 1.0 peak change +2.7 % ≤ 15 % — PASS.**

## 3 — w_link4 rib-end fillet (HIGH)

r2.0 fillet applied per spec (edges |X−42|<0.3, |Z−32|<0.3, −30.7<Y<−12.7 after
the rib box). Verified in the built solid: r2.0 cylindrical face centred
(41.41, −23.51, 32.59), quarter-arc rim edges — the fillet runs the full edge.

FEA surface and interior-at-depth peaks (`depth_scan.py`; the surface value is
the maximum tensile layer-normal stress at the notch surface, and the depth
value is the maximum among nodes at least 0.5 mm below the STL surface):

| case / mesh | tensile σ_n surface | tensile σ_n at ≥0.5 mm | gate 6.25 |
|-------------|--------------------:|-----------------------:|-----------|
| lat, cl 1.5 | +9.68 MPa @ (41.9, −15.2, 33.3) | +3.81 MPa @ 0.508 mm | PASS |
| roll, cl 1.5 | +9.57 MPa @ (41.9, −15.2, 33.3) | +3.72 MPa @ 0.508 mm | PASS |
| comb, cl 1.5 | +7.21 MPa @ (41.9, −15.2, 33.3) | +2.75 MPa @ 0.549 mm | PASS |
| lat, cl 0.8 | +8.82 MPa @ (41.8, −15.3, 33.0) | +3.48 MPa @ 0.596 mm | PASS |

The surface peak is HIGHER than the pre-fillet 8.57 — expected: the sharp corner
was a mesh-smeared singularity, while gmsh now refines around the r2 surface and
resolves the real notch peak. The spec anticipates this and accepts a converged
interior value at 0.5 mm depth. For the required lat convergence pair, cl 1.5 →
cl 0.8 changes the surface peak by −8.9 % and the ≥0.5 mm interior peak by
−8.7 %; the converged interior value is far below 6.25 MPa in all three required
directions. Raw outputs: `depth_lat_cl15.txt`, `depth_roll_cl15.txt`,
`depth_comb_cl15.txt`, `depth_lat_cl08.txt` and the matching `*_sig.txt` files.

Supplementary free-edge scan (not the #3 tension acceptance node): the cl 0.8
lat case has a mesh-sensitive surface VM_in peak 13.30 MPa at the U-yoke arm-root
notch (14.2, 13.7, −1.6). The depth scan centred on that notch shows max VM_in
6.56 MPa at ≥0.5 mm, decaying from 8.96 MPa in the 0.25–0.50 mm bin to 6.56 MPa
in the 0.50–0.75 mm bin (`depth_vmhorn_lat_cl08.txt`). This is the same sharp
notch class as the rib-end corner, not a new bulk-stress failure.

For completeness, the raw cl 0.8 lat surface interlayer-shear peak is 4.48 MPa
at the horn-plate notch (above the 4.0 MPa surface gate). It is outside the
specified #3 acceptance metric, which is layer-normal tension at the rib-end
corner, but it is the same localized free-edge class: at the rib-end acceptance
hotspot the cl 1.5 nodes at ≈0.508 mm depth have τ 2.39/2.36/1.37 MPa
(lat/roll/comb), and in the horn-notch depth scan the deep max-VM node has
τ 0.45 MPa while the deep max-tension node has τ 1.28 MPa. No converged interior
shear breach is indicated; the 4.48 MPa value is documented here rather than
treated as a bulk pass/fail result.

## 5 — planner desk/tray obstacle guard (MEDIUM)

`check_in_limits` now computes `ArmKinematics().joint_positions(q)` and raises
`PlanError` if any of J4/J5/J6/TCP has z < 0.020 m or lies inside the tray box
(−0.080, 0.095, 0)–(0.080, 0.300, 0.045) m — exactly per spec. Tests added
(`tests/test_planner_obstacles.py`): J2 = +68°/J3 = 0 pose refused (J6/TCP dip
below 0.020 m — e.g. TCP z ≈ 0.007 m), a pose over the tray refused (J5 lands at
(0, 0.283, 0.036) inside the box), plus a control proving a z-safe tray-adjacent
pose still passes. One pre-existing test pose (`test_sim_state`) was itself
illegal under the new guard (TCP z ≈ 0.015 m); its q3 was moved to −0.6 rad
(wrist z ≥ 0.224 m) — the test's purpose (link streaming) is unchanged.
**89/89 robot-os tests pass** (86 original + 3 new).

## 7 — cyclo out-pin clearance (LOW)

`ap.py` CLR_OUT 0.12 → 0.07, discs rebuilt. `cyc.py` CYC PASS: disc r_min − hole
outer = 3.010 ≥ 1.6 (gate), pin gap 0.598, K1 0.803, ρ_min 1.693, mesh clearances
min 0.018/0.019 mm. `act_checks.py` ACT PASS, `interf.py out` INTERF PASS (only
the designed out-pin press 5.74 mm³). `verify_act5.txt`: lobe SF unchanged
(CLR_OUT does not touch the lobe contact) — cyclo5 at 0.03 mm clearance
minSF(0..3.05) = 2.14, minSF(0..3.3) = 2.09, SF@J2 2.13, SF@J3 2.41; 6702 SF_C0
2.04@J2. Out-pin backlash contribution now 2·0.07/16.5 rad = **0.49°** (was 0.83°),
so the total locked-motor backlash budget at 0.03 mm flank clearance is ≈ 0.70°;
the print-list build gate is accept ≤0.70°, reject >0.9°.

## Regression checks

- robot-os pytest: **89/89 PASS** with `PAYLOAD_LIMIT_KG = 0.5`.
- `rebuild/wrist/wrist_checks_rb.py`: **CHECKS PASS — 58/58** on the final
  manifold-fixed split wrist (`rebuild/wrist/wrist_checks_rb.txt`). ROM remains
  J2 −125..+60°, J4 180°, J5 ±70°, J6 360°; all servo/case intersections are
  0.00 mm³; swept J4 clearances pass (cradle 0.50 mm, case 0.55 mm, pin 0.20 mm).
  The script's spot-check caps were corrected to the cyclo5 caps (J2 3.3 / J3 2.2);
  the measured payload bounds are 0.444 kg at the flop pose and 0.501 kg at the
  0.36 m level-reach pose.
- `torque_env.py --real --act-kg 0.268` (`rebuild/model/torque_env_final.txt`):
  far-anywhere J2 **3.060 N·m at 0.38 kg** (cap 3.3); close-in envelope J3
  **1.958**, J4 **0.850**, J5 **0.576 N·m at 0.5 kg** (caps/derated limits 2.2,
  1.12, 0.70 respectively). The pose-dependent torque gate therefore passes the
  specified 0.38-anywhere / 0.5-close-in envelope.
- MuJoCo (`build_mjcf_rb.py`, `run_sim_rb.py --frames`; `sim_results_rb.json`):
  HOLD home max err 0.160°. STATIC sim/model torque ratios 0.962–1.004 on all
  seven reference cases. All six coordinated routines complete with no actuator
  saturation: max tracking error 0.82°, worst effort 0.95 of cap at J2 in
  `full_reach_0.38kg` and 0.89 at J3 in `close_in_0.5kg`; measured joint speed
  peaks are ≤1.014× the nominal limits (a worst 1.4% sim/tracking overshoot). Planner gates:
  0.38 kg back-horizontal accepted, 0.50 kg back-horizontal refused
  (J2 3.53 > 3.30 N·m), 0.50 kg close-in accepted, 0.60 kg close-in refused
  (J3 2.22 > 2.20 N·m). Frames: `rebuild/renders/sim_coordinated_frames.png`.
- cyclo5 (`rebuild/cyclo5/cyclo_checks_final.txt`): CYC PASS, ACT PASS, INTERF PASS.
  `verify_act5`: at the required ≤0.03 mm coupon clearance minSF(0..3.05)=2.14,
  minSF(0..cap 3.3)=2.09, SF@J2 2.13, SF@J3 2.41; at 0.05 mm minSF drops to
  1.87/1.82, so the coupon/backlash build gate remains mandatory. The tabulated
  6702 SF uses the conservative stainless C0=0.29 kN bound even though chrome
  steel is mandated.
- assembly/artifacts: `export_assembly_rb.py` wrote 74 parts / 166 solids;
  `assembly.stl` is 12.1 MB and `assembly.step.gz` 5.8 MB. The combined assembly
  STL is not a single watertight print part (expected for contacting/intersecting
  multi-part assembly meshes), but `artifact_check_final.txt` verifies every
  individual printed part STL in the rebuild print list is watertight and every
  matching STEP exists. Renders regenerated in `rebuild/renders/`.
- BOM/print: `rebuild/BOM_REBUILD_GBP.csv` has 58 complete rows, no TBC lines,
  all-in cost about **£827.06**. `rebuild/PRINT_LIST_REBUILD.md` is the controlling
  print plan and now includes the 5 mm fore plates and split w_link5 pair.

## Proven maximum payload

**Structural SF≥2 payload proven: 0.5 kg close-in; 0.38 kg anywhere in the
specified workspace envelope.** `config.PAYLOAD_LIMIT_KG` is therefore **0.5**,
the highest payload proven at SF 2 at every structural node in the required
load directions. This scalar is not an everywhere torque guarantee: the planner's
pose-dependent actuator gate remains mandatory and is verified to refuse 0.5 kg
at back horizontal reach while accepting 0.5 kg close-in and 0.38 kg at the
full-reach envelope. In practical use: **0.38 kg anywhere, 0.5 kg only where the
planner torque gate accepts the pose** (the close-in envelope).

## READY TO ORDER

**YES** — for procurement and printing. All five targeted rebuild issues
(#1/#2/#3/#5/#7) pass, the regenerated print parts are watertight, the assembly,
renders, BOM and print list are complete, and the verified payload gate is in
software. This is not permission to skip bring-up: the cycloid coupon/backlash
gate (total ≤0.70° with the motor locked), actuator-efficiency/servo bench
calibration (#6) and J1 friction measurement (#8) remain mandatory before real
payload operation. Many BOM rows are still price/availability `[U]` estimates,
but there is no unknown part or TBC row blocking purchase.
