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
