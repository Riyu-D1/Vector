# AGENTS.md — SOMA arm repo working notes

## Toolchain on this host
- CAD: `.venv/bin/python` (build123d 0.13, trimesh, manifold3d; gitignored, create with
  `uv venv .venv && uv pip install --python .venv/bin/python build123d==0.13.0 trimesh manifold3d scipy numpy rtree`).
  The anaconda python (`~/opt/anaconda3/bin/python`, build123d 0.8) cannot build the wrist parts.
- FEA: gmsh + CalculiX from `/Applications/FreeCAD.app/Contents/Resources/bin/` (scripts find them).
- MuJoCo: `~/Vector-sim/.venv/bin/python` (mujoco 3.10).
- Firmware: `uv tool run --no-cache --from platformio==6.1.18 pio run` in `firmware/base-node` and
  `firmware/joint-driver` (uses the cached ~/.platformio packages); delete `.pio/` afterwards.
- Disk is tight: delete `*.frd *.msh *.inp *.dat` after FEA runs (gitignored); run ccx sequentially
  (RAM/swap) — never run cad/knuckle/gate.py on large sets (min-wall pass exhausted RAM).

## Verification (rebuild branch)
- `cd software/robot-os && python -m pytest -q` (86 tests).
- `rebuild/cyclo5`: `python cyc.py && python act_checks.py && python interf.py out && python verify_act5.py`.
- `rebuild/model/torque_env.py --real --act-kg 0.268` (payload envelope torques).
- `rebuild/wrist`: `.venv` `build_wrist_rb.py`, `wrist_checks_rb.py`; FEA `run_focus.py <dir>` + `summarize_fea.py`.
- `rebuild/sim`: `build_mjcf_rb.py` (anaconda) then `run_sim_rb.py [--before] [--frames]` (Vector-sim venv).
- Report: `REPORT_REBUILD.md` is the current verdict document.

## Upgrade branch (arm-upgrade-max) notes
- `.venv` also needs `shapely==2.0.6` (rebuild/lighten pocket generator).
- Actuator: `rebuild/cyclo6` (current). Checks: `python cyc.py && .venv act_checks.py && .venv interf.py out &&
  .venv arm_interf.py && python verify_act6.py --ntheta 49` (~2 min, 11 procs). Use the ALL-PIN lobe SF
  (cyclo6/load_model.py `p0_all`); cyclo5's verify_act5 metric (max-force pin only) is unconservative.
- Stage C: `rebuild/lighten/lighten.py` -> `lighten_checks.py` -> `gen_mass_lt.py` (anaconda);
  FEA one job at a time: `rebuild/mainfea/run_lt.sh <part> <cl> <tag> <loads> <partdir|->` (cleans scratch).
  Loads: `rb_loads.py --up [--alt]` (never overwrites loads.json / loads_alt.json).
- torque_env.load_model mutates gravity_up1.PARTS: call it once per process.
- Bring-up: `cd software/robot-os && PYTHONPATH=. python -m bringup.<backlash|efficiency|servo_load|j1_friction> --sim`.
- The shared host is heavily loaded by other sessions; exec auto-backgrounds silent commands — wait with
  `for i in $(seq 1 11); do sleep 10; printf .; done`.
