# UPGRADE STATE — arm-upgrade-max working memory (resume from here after a crash)

Branch `arm-upgrade-max` (from arm-fixes-swe @83217bc). NEVER push main.
Rules: SF2 real worst static torque; 0.5 kg close-in / 0.38 anywhere; J1 ±150°;
ONE FEA (ccx) job at a time, delete *.msh/*.frd/*.inp/*.dat after reading each result.
Commit+push after every finished stage. Every number from a script run on this branch.

## Stage status
- [x] A cyclo6 — DONE, committed. c* = 0.05 mm (SF>=2.05 0..3.3 at .01-.05), 0.08 NOT reached (1.55).
      verify_act6.txt table; backlash 0.87 deg @0.08 (gate 0.90); mass 269.0 g; arm_interf PASS; gate 0.65/0.87.
- [x] B bring-up tools — DONE, committed (108/108 robot-os tests; no firmware change needed: every frame the
      tools use already exists in base-node/joint-driver: SET_TORQUE, SET_CURRENT_LIM, READ_PARAM SDO IQ_MEAS_A, servo regs)
- [ ] C link mass reduction
- [ ] FINAL

## Log
- step 0: branch created, cyclo6/ copied from cyclo5 (all .py + NOTICE.md), out/ empty.
- step 1 (Stage A): FINDING — cyclo5's load_model SF used only the max-FORCE pin. Counting every loaded
  pin (lightly loaded pins on the sharp convex lobe zone, rho 0.1-1 mm) cyclo5 = SF 1.24 @0.03 / 0.96 @0.08 at
  3.3 N.m (legacy metric 2.08 / 1.66). cyclo6/load_model.py = same physics vectorised (check_equiv.py: per-pin F
  identical to 3e-11) + all-pin p0 in sweep rows. ev6.py = evaluator (gates, sf_point, backlash).
- step 2: sweepA1 (576 designs, t=6.0, nθ13): best min(SF.03,SF.08)=1.63 (E0.46 h0.06 fr0.45 p2); best
  SF.03 1.95 (fr0.35). Nothing passes. -> sweepA2: R 23.5-24.5, K1 grid, finer relief, t=6.5.
- Stage B code written early (bringup/ common, mock_hw, backlash, efficiency, servo_load, j1_friction +
  tests/test_bringup.py 19 pass) while sweeps ran; NOT committed yet (commit after Stage A).
- step 3: sweepA2 (t=6.5, R/K1/relief, 864 designs): best min(SF.03,.08) = 1.89 (R24.5 E0.478 h.08 fr.30 p2).
  max SF.08 alone 2.13 (SF.03 1.78), max SF.03 alone 2.16 (SF.08 1.77). Diagnosis (/tmp diag): relief tuned
  for one clearance concentrates load on one low-flank pin at the other -> fundamental trade-off.
  Axial budget: discs 5.6 max at L 55.0 (carrier plate 2.5->1.5, gaps .25/.15/.10). 6.5 needs plate removal.
- step 4: sweepA3 running (t=5.6, clearances .01/.03/.05/.08, c* metric). Bring-up docs/bringup.md Stage 5 written.
- step 5 (prep while sweepA3 runs): Stage C rebuild/lighten/lighten.py (+plot_pockets.py, lighten_checks.py PASS):
  upper_out -6.40cc, upper_back -6.40cc (slot widened, 8 mm rails), dogleg_l -4.92cc, fore_r2 -10.95cc.
  run_fcfea.py: RB_PARTDIR env (+ "_pd" step_norm cache). export_assembly_rb.py refactored: build_parts()/main(),
  RB_CYC (default cyclo6/out), lighten overrides (RB_LIGHT=0 off). cyclo6/arm_interf.py (cyclo5 baseline 0 hits).
  cyclo6/module_mass.py reads pin lengths from ap. verify_act6.py written (not run yet). shapely 2.0.6 in .venv.
- step 6: sweepA3 DONE (t5.6): c* (SF>=2 at every clr <= c*) max = 0.03 (24 designs), best SF.08 = 1.73,
  nothing >= 2 at 0.05 for all of .01-.05 (best 1.96/2.06/2.05). cyclo6/ap.py Z-stack restacked for t 5.6
  (plate 1.5, out pins 3x16 32.4-48.4, 685 43.9-48.9). sweepA4 running (R24.5 local refine, t 5.0 & 5.6).
- step 7: verifyA4 (n_theta 37, both discs): chosen c1 = R24.5 E0.49 t5.6 relief(0.08,0.20,2.5):
  minSF .01 2.256 .02 2.168 .03 2.135 .04 2.118 .05 2.047 .08 1.566 .10 1.353 -> c* = 0.05. t5.0 variant c* 0.04.
  ap.py set (R/E/relief, CLR_OUT .035, OUT_PIN_PCD 34, BORE_PIN 49.4, DISC_M 3600 equal-arc resample in p_act —
  uniform-param outline cut 0.88 mm3 into pins at K1 .82). built out/: CYC PASS (edge 3.485), ACT PASS, INTERF PASS.
  Stage C early FEA (loads.json = cyclo5-mass loads): upper_out pockets FAIL (rails 8/14/16.5mm: SF .95/1.72/1.97,
  orig cl1.4 3.25) -> upper plates NOT lightened. dogleg_l v2 (edge10 boss7 bore8, -2.24cc) cl1.4 2.81 / cl1.0 2.85.
  fore_r2 (-10.95cc) cl1.4 3.30. Results res_up_*.txt in rebuild/mainfea.
- step 8: verify_act6 (n_theta 49, both discs) cyclo5 corrected minSF(0..3.3) .01 1.59 .03 1.23 .05 1.13 .08 0.95
  .10 0.87 (legacy 2.93/2.06/1.78/1.66/1.54); cyclo6 2.26/2.14/2.05/1.55/1.35. backlash cyclo6 @.08 0.87 (cons 1.20).
  6702 chrome SF 3.56 @J2. motor bound 4.71: cyclo6 SF 1.69-1.95 (<=.05). carrier (1.5 plate) SF 39.3/34.4 (cl2/1.4),
  housing 456.6. ACT_KG 0.2690 (gen_mass_rb.py -> cyclo6). torque_env J2 3.062 (cap 3.3). print list + config gate
  0.65/0.87 + config.h/config.py comments updated. 108 tests pass.
