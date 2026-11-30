# FIX STATE — arm-fixes-swe working memory (delete before final commit if undesired)

Task: implement REPORT_REBUILD.md §11 issues #1,#2,#3,#5,#7 EXACTLY. Then final
verification + REPORT_FIXES.md + commit/push to arm-fixes-swe ONLY. Never invent results.
Delete scratch FEA/mesh. Set PAYLOAD_LIMIT_KG to highest SF2-proven payload at every node.

## DONE
- #1 geometry: p_wrist_rb.py w_link5_plate() (w_link5 ∩ box(14,66,-17.5,17.5,-6.15,-2.15)
  + 4x Ø4.6x5.7 insert pockets at (28.5/40,±14) from underside h-6.15) and w_link5_cage()
  (w_link5 - box, 4x Ø3.4 holes drilled h -14.6..-5.9, coaxial h). _drop_bool_dust keeps
  largest solid (tangent-plane micro debris <1mm3 would singular-mesh). Builds clean:
  plate 1.73 cm3, cage 12.03 cm3, both 1 solid. Step3 cheek tops: automatic from box cut
  (R9 cheek/gusset tops -3.0 over a28-46 all above -6.15) — verified, documented.
- build_wrist_rb.py exports fix_w_link5_plate/cage. run_r9fea.py PARTS l5p(z)/l5c(y),
  cases() skip, EXTRA entries. msh2_r9.py l5p_case (scrann fix, wrench at 4 insert faces,
  capture r2.3±0.35 h -6.3..-0.3), l5c_case (fix screw-hole bands r1.7±0.35 h -14.6..-5.9,
  same wrench at case pocket; hole tubes r2.2 excluded from load patch — overlap assert).
- #3 fillet: w_link4() after rib box, sel edges X42±0.3 Z32±0.3 -30.7<Y<-12.7, fillet 2.0.
  Verified r2 face at (41.41,-23.51,32.59). fix_w_link4 vol 18.40 cm3.
- #5 planner.py check_in_limits: ArmKinematics().joint_positions(q) idx 3,4,5,6;
  z<0.020 → PlanError "desk plane"; box x±0.080 y0.095..0.300 z0..0.045 → "carrier-tray".
  tests/test_planner_obstacles.py 3 pass. test_link.py pose q3 -0.6 (was +0.6, violated).
  Tray test pose (-90,-120,-100,35,0,0)deg → J5 at (0,0.283,0.036).
- #7 cyclo5/ap.py CLR_OUT 0.12→0.07. cyc.py CYC PASS, gate disc r_min-hole outer = 3.010 ≥ 1.6.
  Discs rebuilt (build_act.py all parts). verify_act5.py running bg shell verifyact5.
- #2 geometry: p_arm2b.py fore2() — FORE_TIE_XZ mirror of fc_deck FORE_TIE, bosses
  Ø10x1.0 (L y-37.6..-36.6, R 36.6..37.6), re-drilled Ø3.4 through (y0-2..y1+2).

## RUNNING (bg shells)
- fixfea: sh rebuild/wrist/fea/run_fix_fea.sh — stage1 l5p/l5c x6 dir cl1.5, stage2
  l4 lat/roll/comb cl1.5, stage3 l4_scrann_lat cl0.8. Log /tmp/fix_fea.log. Cleans scratch itself.
- verifyact5: verify_act5.py log /tmp/verify_act5_fix7.log (+ verify_act5.txt/json)
- forebuild: build_arm2b.py fore_l2 fore_r2 log /tmp/build_fore.log

## TODO next (in order)
1. When fixfea done: summarize_fea.py fea _rb → check #1 acceptance (0.5kg: VM_in≤12.5,
   ten≤6.25, comp≤7.5, τ≤4.0 on l5p+l5c all 6 dirs) and #3 (l4 tension ≤6.25 raw or
   converged interior ≤6.25 at 0.5mm depth — report both).
2. fore_l2 FEA: cd rebuild/mainfea: run_fcfea.py fore_l2 2.0 1.4 (writes res in terminal —
   use: OMP_NUM_THREADS=4 PY run_fcfea.py fore_l2 2.0 1.4 > res_fore_l2.txt) then
   run_fcfea.py fore_l2 1.0 0 (fine-only, check how — run_fcfea arg2=cl arg3=fine;
   spec "run fore_l2 2.0 1.4 and ... 1.0") hmm — likely `fore_l2 1.0 0` hmm verify.
   Then RB_LOADS=loads_alt.json RB_TAG=_alt same runs. Acceptance: governing SF ≥2 with
   cl1.4→1.0 peak change ≤15%; else fallback 5.0mm plate (FORE_L_Y/FORE_R_Y outward 1mm).
   PY=~/opt/anaconda3/bin/python per run_batch.sh. Clean scratch after.
3. wrist_checks_rb.py all PASS (uses .venv python, after build_arm2b fore rebuild!)
4. software/robot-os python -m pytest -q (was 86, now expect 89 = 86+3 new -0)
5. verify_act5.txt numbers record; act_checks.py + interf.py out re-run for #7.
6. Set config.PAYLOAD_LIMIT_KG to proven value (0.5 if all pass; else lower per scaling).
7. torque_env.py --real --act-kg 0.268 re-check. MuJoCo: rebuild/sim build_mjcf_rb.py
   (anaconda) then run_sim_rb.py (~/Vector-sim/.venv/bin/python) + --before? no — after only.
8. Regenerate: rebuild/assembly (assembly.stl/step.gz), renders, BOM_REBUILD_GBP.csv
   (add M3x8 ISO7380 x4 + M3 heat-set inserts x4 + DIN 9021 M3 washers x8 for fore ties),
   PRINT_LIST_REBUILD.md (plate up=h, cage up=b, fore bosses, washers note).
9. REPORT_FIXES.md: before/after table per issue, new proven max payload, any failed
   acceptance with real numbers, READY TO ORDER yes/no.
10. Delete scratch (*.frd *.msh *.inp *.dat etc — gitignored anyway), rm this file? NO — decide.
11. git add/commit (Devin trailer) + push origin arm-fixes-swe. NEVER main.

## Key facts
- Host: 12 cores/16GB — ccx ONE at a time. venv=.venv/bin/python (build123d 0.13).
  ccx/gmsh in /Applications/FreeCAD.app/Contents/Resources/bin/. Disk was 4.7GB free!
- Allowables R7: VM_in 25, ten 12.5, comp 15, τ 8 (6.1 lb); SF2 gates 12.5/6.25/7.5/4.0.
- Before numbers: l5 comp16.36/ten16.52/τ5.34 @0.5 (SF .76-.98); 0.12kg proven before.
  l4 cheek ten 8.57 @ (42,-15.4,32.5) lat. fore_l2 comp 8.58 SF1.75 cl1.4 / 6.77 SF2.21 cl2.0.
- summarize_fea.py usage: python summarize_fea.py <dir> <suffix> e.g. fea _rb

## UPDATE 2
- #7 DONE pending report: act_checks.py ACT PASS, interf.py out INTERF PASS (only designed
  out-pin press 5.74 mm3). verify_act5.txt: cyclo5 clr0.03 minSF(0..3.05)=2.14, minSF(0..3.3)=2.09,
  SF@J2 2.13 SF@J3 2.41 — unchanged from report (CLR_OUT doesn't touch lobe contact);
  backlash flank share 0.21deg@0.03 — out-pin share now 2*0.07/16.5=0.49deg (was 0.83 at 0.12)
  → total ~0.70 vs 1.05 acceptance. hole_d now 4.06, r_min-hole outer margin 3.010.
- fore build DONE: fore_l2/fore_r2 bbox y 5.0 (bosses), vol 24.1/24.0 cm3, watertight True.
- BOM existing lines: 40 "M3 fastener kit ISO7380+ISO10642 10/8/6/5/4+14/16mm ~300pcs £8";
  41 "Heat-set inserts M3 M3x5.7 OD4.6 brass 10+20 £4" — need qty check + DIN9021 washers x8.
- test_link now 10/10. Full suite earlier: 88 pass 1 fail(pre-fix) — re-run at end.
- FEA campaign still decking l5c cases. FEA acceptance specs in §11: #1 at 0.5kg both parts
  VM_in≤12.5 ten≤6.25 comp≤7.5 τ≤4.0. #3: tension≤6.25 raw OR converged interior≤6.25 at 0.5mm
  depth (report both) — cl1.5 lat/roll/comb + lat cl0.8.
- IMPORTANT: mass_rb.py / gen_mass_rb.py and torque_env use wrist volumes — w_link5 mass
  unchanged (union identical minus tiny screw hardware). Check mass_rb reads mono w_link5.
- Assembly: rebuild/assembly/out/assembly.stl + assembly.step.gz regen script — find it (rebuild/assembly/).
- Renders: rebuild/renders/ script unknown — find render script.
- sim: cd rebuild/sim: build_mjcf_rb.py with ANACONDA python then run_sim_rb.py with
  ~/Vector-sim/.venv/bin/python.

## UPDATE 3 — ISSUE #1 FEA COMPLETE: PASS
All 12 split-part cases @ cl1.5, 0.5kg payload (gates VM_in≤12.5 ten≤6.25 comp≤7.5 τ≤4.0):
l5p worst=flop: VMin 10.89 ten 1.84 comp 1.81 τ 2.17 → SFvm 2.30 (governing, vm@surface n/a — in-layer)
l5p scrann/up ~same (10.81). comb/lat/roll much lower. Peak τ@(26.6,9.3,-2.9) near insert.
l5c worst=flop: VMin 6.30 ten 1.07 comp 1.01 τ 0.48 → SFvm 3.97. lat/roll/comb tiny.
→ Plate+cage PASS SF2 at 0.5 kg all six directions. Payload scaling: plate SFvm 2.30 →
  payload ceiling ≈ 0.5×2.30/2 ≈ 0.57 kg at this node (before stack-mass subtract — exact
  number: solve later like run_focus sweep did).
pytest: 89/89 PASS. wrist_checks needed _chk dir = refine/out vendor_*.step + out/*.step overlay.
Stage2 l4 FEA running. BOM/print list updated. fixfea log /tmp/fix_fea.log.

## UPDATE 4 — issue #3 status (IMPORTANT)
l4 cl1.5 post-fillet surface peaks (sigscan, all at n479 (41.7,-14.9,32.9) — same node):
  lat: tensile sig_n +10.17 (VMin 10.20 τ 4.36)   roll: +10.04   comb: +7.49
  BEFORE was +8.57 @ (42,-15.4,32.5). Surface peak ROSE — gmsh refines around r2 fillet,
  resolving what cl1.5 smeared at the sharp corner. Fillet VERIFIED present (cyl r2.0 face
  at (41.41,-23.51,32.59), quarter-arc edges). Acceptance path: "converged interior value
  ≤6.25 at 0.5mm depth (report both)". cl0.8 lat solve running in fixfea stage3 NOW.
  depth_scan.py written — needs .frd files which campaign DELETES: meshes saved to
  /tmp/l4mesh_save/ (fix_w_link4.msh cl1.5 + fix_w_link4_cl0.8.msh). After campaign:
  copy meshes back, re-deck l4_scrann_lat both cls, re-solve, sigscan+depth_scan each.
  l4 mesh reuse: mesh() reuses existing .msh — copying back avoids re-meshing.
  NOTE: vtu files + l5 meshes/inps deleted for disk space (309-359Mi free — APFS container
  nearly full, not repo). fea dir now 106MB.
- parts() in p_wrist_rb now emits w_link5_plate/cage (monolithic only for FEA reference);
  build_wrist_rb exports posed pair; export_assembly_rb WR_RB/WR_PARTS updated to pair.
  STILL NEEDS: rerun build_wrist_rb.py to regenerate posed pair + wrist_rb_asm.step.
- run_fix2_fea.sh written in rebuild/mainfea (fore cl2.0/1.4 + 1.0 x envelope+alt).
- wrist_checks_rb.py RUNNING (wc4): torque section passing so far (24 PASS/FAIL lines).

## UPDATE 5
- wrist FEA campaign DONE rc=0. l4 cl0.8 lat: 342959 nodes; tensile sig_n surface +8.82 MPa
  @ (41.8,-15.3,33.0) vs cl1.5 +10.17 @ (41.7,-14.9,32.9). Both > 6.25 gate → acceptance
  path = interior value at 0.5mm depth. frd/msh deleted by campaign; meshes saved in
  /tmp/l4mesh_save (both cls). run_fix3_depth.sh WRITTEN (re-solve lat cl1.5+cl0.8 keeping
  frd, sigscan+depth_scan each) — RUN after fix2 FEA (sequential ccx).
  ALSO NOTE: cl0.8 in-layer VM hit 12.97 raw @ (14,13.5,-1.6) horn plate edge (cl1.5: 11.34)
  — investigate whether R9 baseline showed same; not part of #3 acceptance but relevant
  for overall verdict honesty.
- wrist_checks check patched: YOKE journal bore order-independent (fillet reordered faces;
  bore verified present at (0,13.7,0) — geometry correct).
- build_wrist_rb re-exported: posed w_link5_plate/cage in assembly (15 parts), monolithic
  posed w_link5 kept for sweeps (exact external envelope). wc5 running.
- build_mjcf_rb updated to plate/cage pair. export_assembly_rb updated + running (asmexport).
- fix2 FEA running: fore_l2 192k nodes at cl2.0 — 6 solves total (~30-45min). log /tmp/fix2_fea.log
- torque_env --real --act-kg 0.268 re-run: envelope unchanged (J2 3.042@0.38 far, J3 1.951,
  J4 0.850, J5 0.576 @0.5 close-in) — matches report baseline.
- REPORT_FIXES.md skeleton written with #1/#5/#7 complete + #3 partial.
- Renders: no dedicated script in rebuild — arm_*.png probably pyvista offscreen from
  assembly.stl; wrist_*.png from wrist asm; sim_coordinated_frames.png from run_sim_rb --frames.
  Regenerate after assembly export done. Check pyvista in venv.
- PAYLOAD math notes: l5p VM scaling (9.81p+1.965)/6.87·10.89 = 12.5 → p≈0.60kg for plate
  alone. True gate needs direct solves at candidate payload like R9 sweep if close.

## UPDATE 6
- Insert pocket interference RESOLVED: no cage material above plate top at insert columns
  (void channel) — 5.7mm pocket in 4mm plate protrudes into open void, no clash. Walls
  supported at r2.3-3.0. Document in report as design note.
- build_mjcf_rb fixed (mesh enumeration union WR|WRB) — mjcf rc=0, arm_rb.xml written.
  run_sim_rb --frames running (simrun).
- export_assembly_rb enumeration fixed (plate/cage silently DROPPED before — assembly
  was missing the J6 housing!). Re-export DONE: 166 solids (was 165+1split), step+stl+gz.
- wrist_checks wc5: YOKE journal bore now PASS with patched check. In sweep section.
- Assembly render note: renders/*.png are pyvista offscreen shots; pyvista being installed
  into .venv (uvinstall). No committed render script — write small one at the end.
- Payload plan: if all pass at 0.5 → PAYLOAD_LIMIT_KG=0.5 per spec. Planner torque gate
  already handles pose-dependence (0.38 full-reach / 0.5 close-in both pass torque gate).
# UPDATE 7: wrist_checks_rb.py CHECKS PASS — 58/58 PASS, 0 FAIL (wc5 run, incl ROM/clearance/mass/printability with bosses+split+fillet)
UPDATE 7b: test_torque_caps.py:66 payload refusal test uses fixed 0.38 — must become dynamic (config.PAYLOAD_LIMIT_KG + margin) when limit raised to 0.5; check plan() check order

## UPDATE 8 — regression suite state
- wrist_checks_rb.py: CHECKS PASS 58/58 (wc5). txt committed-ready.
- sim DONE: HOLD err 0.159deg; STATIC sim/model 0.956-0.994 all cases; 6 routines clean
  (worst effort 0.94 J2 full_reach, err ≤0.82deg); gates fire correctly; frames rendered.
  sim_results_rb.json + arm_rb.xml updated. sim_coordinated_frames.png recomposed 4x3 grid.
- renders: render_rb.py written, pyvista installed in .venv, all 5 png regenerated.
- assembly: 166 solids verified, plate/cage labels present, monolith absent from asm.
- REPORT_FIXES.md regression section updated.
- fore cl2.0 RESULT: comp 8.918 MPa SF 1.68 @ (50.8,-32.6,201.3) INNER face, r~3.1 from
  bore (53.6,202.7) inside boss shadow; vm 7.87 SF3.18, norm 1.04, shear 1.27.
  BASELINE cl2.0 was comp 6.77 SF2.21 @ OUTER face (54.2,-36.6,205.7) — outer conc now
  relieved by boss, inner-face governs. Baseline cl1.4 inner was 8.58 SF1.75.
  comp metric = -min principal stress. Acceptance: cl1.4 vs cl1.0 peak change ≤15% AND SF≥2.
- cl1.4 solve RUNNING (~25min in). Then cl1.0, alt cl2.0/1.4/1.0 (6 solves total, hours).
- fallback if needed: FORE_L_Y=(-36.6,-32.6)/FORE_R_Y=(32.6,36.6) in cad/arm2/ap2.py —
  grow outward 1mm → (-37.6,-32.6)/(32.6,37.6); rebuild arm2b fore_l2/r2, rerun FEA +
  wrist_checks. Bosses get subsumed (same outer plane).
- PAYLOAD endgame: config.py lines 83-90 comment+value; planner msg line ~105; test_torque_caps
  line 66-74 — make refusal payload dynamic; rerun pytest+sim after.
- OPTIONAL: cad/arm2b/arm2b_checks.py run (needs no rebuild — out/ populated).
- depth_scan auto-detects hot node; run_fix3_depth.sh covers lat/roll/comb cl1.5 + lat cl0.8.
- disk: watch free space (was ~350-450Mi); cleanup scratch aggressively.

## UPDATE 9 — issue #2: boss version FAILS acceptance, fallback triggered
- arm2b_checks.py CHECKS PASS rc=0 with bosses.
- fore_l2 envelope: cl2.0 comp 8.918 SF1.68 → cl1.4 comp 8.982 SF1.67 — CONVERGED (+0.7%)
  but SF < 2 (need comp ≤ 7.5). Peak @ inner face (50.8,-32.6,201.3) r~3.1 from bore.
  Boss stabilized the peak (baseline diverged 6.77→8.58) but at a converged value > gate.
  Acceptance mathematically impossible: cl1.0 either stays ~9 (SF1.67 FAIL) or drops >15%
  (convergence FAIL). → FALLBACK certain per spec: 5.0mm plate.
- FORE_L_Y = (-36.6,-32.6), FORE_R_Y = (32.6,36.6) in cad/arm2/ap2.py line 47.
  Fallback: grow outward 1mm → FORE_L_Y=(-37.6,-32.6), FORE_R_Y=(32.6,37.6).
  Bosses subsumed (same outer plane ±37.6) — keep boss code (harmless, merged).
- cl1.0 envelope solve still running (for the record). After it: implement fallback,
  rebuild fore_l2/r2, rerun run_fix2_fea.sh variant for 5mm, rerun wrist_checks ROM.
- alt load-case runs (loads_alt) still queued in fix2 script for boss version — hmm —
  decide: let boss alt finish for the record or kill when cl1.0 env done.

## UPDATE 10 — fallback implementation started
- ap2.py line 47 edited: FORE_L_Y=(-37.6,-32.6), FORE_R_Y=(32.6,37.6) — 5.0mm plate.
- Boss pipeline killed (boss cl1.0 never solved — irrelevant since acceptance impossible).
- Mass impact: +25% plate volume ≈ +15g total — MUST re-run torque_env + wrist_checks ROM.
- arm2b_checks already PASSed with bosses at same ±37.6 outer plane.
- QUEUE: (1) run_fix3_depth.sh l4 re-solves ~25min (lat/roll/comb cl1.5 + lat cl0.8),
  then depth_scan.py; (2) rebuild fore_l2/r2 5mm; (3) relaunch fix2 FEA on 5mm (6 solves, hours).

## UPDATE 11 — 5mm fallback in progress
- fore_l2/r2 REBUILT at 5.0mm: bbox 171.6x5.0x57.0, vol 29.8cm3 (was 24.1), wt True.
  cad/arm2b/out/fore_l2.step fresh. step_norm auto-regenerates (mtime check).
- Boss-version scratch DELETED from rebuild/mainfea (stale msh/frd/inp). Results of boss
  version preserved in res_fore_l2_fix.txt (cl2.0+cl1.4 analyzed) — c10 was killed mid-mesh.
- run_fix3_depth.sh PATCHED (abs python path, re-meshes cl1.5 fresh via run_r9fea mesh(),
  reuses /tmp/l4mesh_save cl0.8 mesh) and LAUNCHED — log /tmp/fix3depth.log.
  Produces depth_lat_cl15.txt depth_roll_cl15.txt depth_comb_cl15.txt depth_lat_cl08.txt.
- wrist_checks relaunched as wc6 (log /tmp/wc6.log) with 5mm plates — MUST verify J5 ROM
  stop contact still ±70 and no clearance regressions BEFORE fore FEA.
- CL=1.5 in run_r9fea. run_focus.py mesh flow verified.
- NEXT when fix3depth done: run depth_scan verdict, launch run_fix2_fea.sh (6 solves),
  re-run torque_env (plate mass +15g affects envelope), then payload endgame.
- disk ~4.2GB free — keep cleaning.

## UPDATE 12 — issue #3 depth scan first results
- depth_lat_cl15.txt: surface max tensile sig_n +9.68 MPa (re-mesh; campaign had 10.17 —
  mesh-sensitive singularity confirmed), INTERIOR at depth>=0.5mm: max +3.81 MPa
  @n87221 (40.5,-15.2,32.6) — PASSES 6.25 gate. Decay: 9.68→5.46→3.81→2.92→2.18→0.66.
- Convergence evidence pending: cl0.8 lat solve in queue after roll/comb cl1.5.
- RED FLAG unresolved: in-layer VM at horn plate (14.0,13.5,-1.6): 11.34 @cl1.5,
  12.97-13.19 @cl0.8 vs gate 12.5 — if real, caps payload. Need vm-at-depth scan
  centered there (separate from tension scan).depth_scan columns include VMin per node
  but scan window is around tension hot spot only — write vm variant when cl0.8 frd exists.
  Check R9 baseline for same location to see if pre-existing.
- Print-list backlash fixed to <=0.70 total. fore_l2/r2 rows updated to 5mm/38g.
  arm2b/BOM.md updated. BOM csv verified complete (screws/inserts/washers).

## UPDATE 13 — depth scans complete cl1.5; mass model updated
- depth results cl1.5 (surface -> interior@0.5mm, gate 6.25): lat 9.68->3.81,
  roll 9.57->3.72, comb 7.21->2.75. All interior PASS if converged. cl0.8 lat solving NOW.
- VM-centered scan horn plate (14,13.5,-1.6) cl1.5 lat: surface VMin 11.34, interior
  @0.5mm 7.25 decaying to 3.25 @1.5mm — benign free-edge artifact, real interior ~5-7 MPa.
  n204 in NEITHER NFIX nor NLOAD. R9 accepted arm-root VM_in 11.03-11.94 at cl1.5 — my 11.34
  matches (REPORT_REBUILD line 141). depth_scan.py PATCHED: also prints max VMin at depth
  + VMin depth profile; accepts hot-spot override coords as args 5-7.
- Mass model: gravity_up1.py fore plate rows scaled 24.1->29.8cc (L 0.02254) 24.0->29.7
  (R 0.02242) — verified rows match plate volumes. wrist5 split: plastic -0.4g but metal
  inserts+screws +4.6g vs HW_ALLOW 4g — net +0.2g negligible, monolith model kept (documented).
- torque_env re-running with new masses (/tmp/torque_new.log). MUST also re-run
  export_gravity_parts.py at the end so the planner gate matches.
- wc6 wrist_checks in progress — may be slow in ROM sweeps; verify J5 ±70 with 5mm plates.
- test_link.py diff verified clean. fore print rows updated to 5mm both L and R.

## UPDATE 14 — ROM verified with 5mm plates; mass/gravity updated
- wc6 IN PROGRESS but ROM lines already in: J4 -95..+85 (180) PASS, J5 -70..+70 (140)
  stops w_link5 x fore_r2/fore_l2 PASS — spec requirement "J3/J5 ROM must stay PASS" met.
- torque_env with new masses: J2 3.060 Nm @0.38 (cap 3.3), J3 1.958 @0.5 (cap 2.2),
  J4 0.850, J5 0.576 — all still pass.
- gravity.py REGENERATED via export_gravity_parts.py (38 parts, 1.1252 kg) — planner
  torque gate now uses 5mm plate masses.
- Assembly re-export launched (asm2, /tmp/asm2.log) — picks up 5mm plates automatically
  (reads cad/arm2b/out). Renders need re-run after (render_rb.py).
- Verified: planner torque gate passes test pose at 0.5kg (allow_unverified) — endgame
  test edit will work. config edit target lines confirmed.
- Issue #1 spec re-verified exact (split box, insert positions, deck spec, acceptance).
- backlash gate logic: accept <=0.70 (0.21+0.49), reject >0.9 (~0.05mm flank).
- STILL WAITING: cl0.8 lat solve (~15min in), wc6 completion, then FORE FEA marathon
  (run_fix2_fea.sh as-is — reads fresh step automatically), then payload endgame.

## UPDATE 15 — issue #3 depth acceptance complete: PASS
- cl0.8 lat solve completed cleanly (ccx Job finished; one job only). sigscan:
  surface tensile sig_n +8.82 MPa @n31148 (41.8,-15.3,33.0), in-layer VM surface
  13.30 @ (14.2,13.7,-1.6), interlayer tau surface max 4.48 @ horn-plate notch.
- depth_scan results against the 6.25 MPa gate (surface -> max tensile sig_n at
  depth >=0.5 mm): lat cl1.5 9.68 -> 3.81 PASS; roll cl1.5 9.57 -> 3.72 PASS;
  comb cl1.5 7.21 -> 2.75 PASS; lat cl0.8 8.82 -> 3.48 PASS.
- Lat convergence cl1.5 -> cl0.8: surface -8.9%, interior@0.5mm -8.7%. Interior
  value is converged and below gate -> issue #3 PASS. REPORT_FIXES.md updated.
- Horn-notch VM red flag checked with the cl0.8 frd before deletion: surface max
  VMin 13.30 but max VMin at depth >=0.5mm only 6.56 MPa (8.96 in 0.25-0.50 bin),
  output depth_vmhorn_lat_cl08.txt. Sharp free-edge peak, not bulk failure.
- cl0.8 mesh/deck/frd/scratch deleted immediately after the scans; cl1.5 scratch
  had already been deleted. run_fix3_depth.sh made reproducible without /tmp.
- run_fix2_fea.sh rewritten for strictly one ccx job at a time and immediate
  scratch cleanup after each captured result. READY to launch 5mm fallback FEA.

## UPDATE 16 — issue #2 fallback FEA in progress
- 5mm fallback envelope cl2.0 solve finished and scratch cleaned: vm 5.237 SF4.77,
  norm 0.594 SF21.04, comp 5.989 SF2.50 @ (50.8,-32.6,201.3), shear 1.135 SF7.05;
  binding comp SF2.50. Raw output appended in rebuild/mainfea/res_fore_l2_fix.txt.
- envelope cl1.4 is solving now (326358 nodes/211121 tets), strictly one ccx job.
  Do not rerun cl2.0 if resuming; inspect result-file sections and continue missing jobs.
- envelope cl1.4 finished and scratch cleaned: vm 5.237 SF4.77, norm 1.105 SF11.31,
  comp 5.899 SF2.54 @ (50.7,-32.6,201.6), shear 0.933 SF8.58; binding comp SF2.54.
  cl2.0 -> cl1.4 governing compression change -1.5%. envelope cl1.0 meshing/solving next.
- envelope cl1.0 SPOOLES solve SEGFAULTED (ccx rc=-11) at 426258 nodes/1.28M DOF;
  scratch was cleaned and the failure log preserved as res_fore_l2_fix_c10_spooles_fail.txt.
  fc_deck.py now supports RB_SOLVER on *STATIC; remaining cl1.0 jobs will use
  ITERATIVE CHOLESKY (syntax established in verify/STATUS-ver.md). Do not count
  the failed cl1.0 run as structural evidence.
- resume_fix2_fea.sh launched: envelope cl1.0 ITERATIVE CHOLESKY is running now.
  If interrupted, completed envelope cl2.0/cl1.4 are in res_fore_l2_fix.txt;
  missing jobs are env cl1.0 plus alt cl2.0/cl1.4/cl1.0. Resume script skips
  completed coarse/medium envelope jobs. Never rerun the script from scratch
  without checking result sections first.
- envelope cl1.0 ITERATIVE CHOLESKY converged after 2600+ PCG iterations (~30 min):
  vm 5.403 SF4.63, norm 0.694 SF18.02, comp 6.061 SF2.47 @ (50.7,-32.6,201.9),
  shear 0.913 SF8.76; binding comp SF2.47. cl1.4 -> cl1.0 comp change +2.74%
  (5.899 -> 6.061), within 15%; scratch cleaned. Alt cl2.0 is meshing/solving now.
  A conda-forge ccx 2.23 wheel was downloaded to /tmp/ccxpkg as a backup solver
  but was NOT needed or used for the successful result.
- alt cl2.0 finished and scratch cleaned: vm 4.467 SF5.60, norm 0.668 SF18.73,
  comp 4.034 SF3.72 @ (50.5,-37.6,202.5), shear 0.967 SF8.27; binding comp SF3.72.
  alt cl1.4 is meshing/solving now; alt cl1.0 iterative remains after it.
- alt cl1.4 finished and scratch cleaned: vm 4.529 SF5.52, norm 0.649 SF19.27,
  comp 5.029 SF2.98 @ (50.6,-37.6,202.6), shear 0.853 SF9.38; binding comp SF2.98.
  alt cl2.0 -> cl1.4 comp change +24.7%, but acceptance is specifically cl1.4 -> cl1.0.
  alt cl1.0 ITERATIVE CHOLESKY meshing/solving now.
- alt cl1.0 PCG is active (iteration >100, error oscillating ~1e-3; envelope cl1.0
  took ~2600 iterations/~30min). If interrupted, do not treat partial PCG output as
  a result; rerun alt cl1.0 only after checking whether fc_analyze metrics exist.
- alt cl1.0 ITERATIVE CHOLESKY converged and scratch cleaned: vm 4.684 SF5.34,
  norm 0.601 SF20.80, comp 4.105 SF3.65 @ (52.9,-32.6,205.5), shear 0.772 SF10.36;
  binding comp SF3.65. cl1.4 -> cl1.0 alt comp change -18.4%, but the alt peak
  migrated from (50.6,-37.6,202.6) to (52.9,-32.6,205.5); the overall governing
  direction remains envelope compression SF2.47, whose cl1.4 -> cl1.0 change is
  +2.7% and satisfies the 15% convergence gate. Issue #2 evidence complete.

UPDATE endgame-1:
- robot-os pytest with PAYLOAD_LIMIT_KG=0.5: 89/89 PASS.
- torque_env --real --act-kg 0.268 saved to rebuild/model/torque_env_final.txt:
  far_anywhere J2 3.060 Nm @0.38kg (cap 3.3), envelope J3 1.958/J4 0.850/J5 0.576
  @0.5kg close-in (caps 2.2/1.12/0.70 respectively). Structural scalar rating set
  to 0.5kg; planner torque gate still enforces pose-dependent 0.38-anywhere/0.5-close-in.
- w_link5 cage STL non-manifold root cause found: Ø3.4 holes at exactly b=±14.0 are
  tangent to gusset inner face |b|=12.3 (two zero-width 4-use mesh edges). STEP solid
  valid but STL non-printable. Insert/screw centres nudged 0.01mm outboard to ±14.01;
  rebuilt plate/cage both watertight, volumes unchanged 1.733/12.028 cm3. FEA mesh
  1.5mm, so this is below mesh/print tolerance and does not change the evidence.
- wrist_checks_rb.py stale cyclo caps corrected in its authoritative J2/J3 bound
  spot check (3.0/2.0 -> 3.3/2.2). Re-run in progress on final manifold-fixed parts;
  44/44 PASS so far, final sweep/cable/overhang lines pending.
- cyclo checks re-run: cyc CYC PASS, act ACT PASS, interf INTERF PASS; verify_act5
  still running. static_ref.json updated to the current mass model.

UPDATE endgame-final:
- wrist_checks_rb.py final manifold-fixed run: CHECKS PASS, 58 PASS / 0 FAIL
  (rebuild/wrist/wrist_checks_rb.txt). Scratch from this fix campaign is cleaned; three ignored legacy files remain outside the active decks (rebuild/wrist/fea_r9/fix_w_link5.msh plus two empty spooles.out files). Disk ~87Gi free.
- cyclo final verification complete: CYC PASS / ACT PASS / INTERF PASS; verify_act5
  cyclo5 @0.03mm minSF(0..3.05)=2.14, minSF(0..cap3.3)=2.09, SF@J2=2.13, SF@J3=2.41.
- MuJoCo rebuilt and run with --frames: static sim/model ratios 0.962-1.004;
  routines all complete, worst effort 0.95 cap (J2 full_reach_0.38kg), 0.89 cap
  (J3 close_in_0.5kg), no saturation; gates accept 0.38kg back-horizontal and
  0.5kg close-in, refuse 0.5kg back-horizontal and 0.6kg close-in.
- Assembly regenerated: 74 parts / 166 solids; assembly.stl 12.1MB,
  assembly.step.gz 5.8MB. artifact_check_final.txt: every individual printed-part
  STL in the rebuild print plan is watertight and matching STEP exists. Renders
  regenerated incl. sim_coordinated_frames.png. BOM 58 rows, no empty fields/TBC,
  all-in £827.06. PRINT_LIST_REBUILD is controlling print plan.
- REPORT_FIXES.md completed: proven structural payload 0.5kg close-in /
  0.38kg anywhere (planner torque-gated), PAYLOAD_LIMIT_KG=0.5,
  READY TO ORDER = YES with mandatory coupon/backlash and bench bring-up gates.
