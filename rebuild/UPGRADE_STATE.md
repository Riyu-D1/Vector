# UPGRADE STATE — arm-upgrade-max working memory (resume from here after a crash)

Branch `arm-upgrade-max` (from arm-fixes-swe @83217bc). NEVER push main.
Rules: SF2 real worst static torque; 0.5 kg close-in / 0.38 anywhere; J1 ±150°;
ONE FEA (ccx) job at a time, delete *.msh/*.frd/*.inp/*.dat after reading each result.
Commit+push after every finished stage. Every number from a script run on this branch.

## Stage status
- [ ] A cyclo6 (rebuild/cyclo6, copy of cyclo5 — cyclo5 untouched)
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
