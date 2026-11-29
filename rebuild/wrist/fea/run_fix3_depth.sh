#!/bin/sh
# rebuild/wrist/fea/run_fix3_depth.sh - [FIX3] re-solve l4_scrann_lat at cl 1.5
# and cl 0.8 KEEPING the .frd files, then sigscan + depth_scan each, for the
# REPORT_REBUILD 11.3 acceptance: "converged interior value <= 6.25 MPa at
# 0.5 mm depth (report both)".  Reuses the meshes saved in /tmp/l4mesh_save.
PY=/Users/deepakdiwan/Vector-audit/.venv/bin/python
cd "$(dirname "$0")"
cp /tmp/l4mesh_save/fix_w_link4_cl0.8.msh . || exit 1
if [ ! -f fix_w_link4.msh ]; then
  echo "== re-meshing l4 @ cl1.5 (fresh filleted STEP) =="
  $PY - <<'PYEOF' || exit 1
import importlib.util, os, sys
D = os.path.abspath(".")
spec = importlib.util.spec_from_file_location("R", os.path.join(D, "run_r9fea.py"))
R = importlib.util.module_from_spec(spec); sys.path.insert(0, D); spec.loader.exec_module(R)
R.mesh(R.PARTS["l4"][0], 1.5)
PYEOF
fi

echo "== re-deck + solve lat/roll/comb cl1.5 =="
for CASE in lat roll comb; do
  $PY msh2_r9.py fix_w_link4.msh l4_scrann_$CASE.inp l4_scrann_$CASE || exit 1
  OMP_NUM_THREADS=4 /Applications/FreeCAD.app/Contents/Resources/bin/ccx -i l4_scrann_$CASE || exit 1
  $PY sigscan_r3.py l4_scrann_$CASE.frd l4_scrann_$CASE.inp y | tee depth_${CASE}_cl15_sig.txt
  echo "== depth scan $CASE cl1.5 =="
  $PY depth_scan.py l4_scrann_$CASE.frd l4_scrann_$CASE.inp y ../out/fix_w_link4.stl | tee depth_${CASE}_cl15.txt
done

echo "== re-deck + solve lat cl0.8 =="
$PY msh2_r9.py fix_w_link4_cl0.8.msh l4_scrann_lat_c0.8.inp l4_scrann_lat || exit 1
OMP_NUM_THREADS=4 /Applications/FreeCAD.app/Contents/Resources/bin/ccx -i l4_scrann_lat_c0.8 || exit 1
$PY sigscan_r3.py l4_scrann_lat_c0.8.frd l4_scrann_lat_c0.8.inp y | tee depth_lat_cl08_sig.txt
echo "== depth scan cl0.8 =="
$PY depth_scan.py l4_scrann_lat_c0.8.frd l4_scrann_lat_c0.8.inp y ../out/fix_w_link4.stl | tee depth_lat_cl08.txt

rm -f l4_scrann_*.frd l4_scrann_*.dat l4_scrann_*.cvg l4_scrann_*.sta l4_scrann_*.12d spooles.out
echo "FIX3 DEPTH DONE"
