#!/bin/sh
# rebuild/wrist/fea/run_fix_fea.sh - [FIX1/FIX3] sequential FEA campaign
# (RAM-bounded host: ONE ccx at a time).  Solves the split-part acceptance
# set (l5p/l5c x 6 directions, issue #1) and the l4 fillet re-check
# (lat/roll/comb @ cl 1.5 + lat @ cl 0.8 convergence, issue #3).
# Scratch (.frd/.dat/.cvg/.sta/.12d) is deleted after each solve; .msh/.inp
# are kept until the very end, then deleted too (gitignored scratch).
PY=../../../.venv/bin/python
cd "$(dirname "$0")"

C1="l5p_scrann,l5p_scrann_flop,l5p_scrann_up,l5p_scrann_lat,l5p_scrann_roll,l5p_scrann_comb,l5c_scrann,l5c_scrann_flop,l5c_scrann_up,l5c_scrann_lat,l5c_scrann_roll,l5c_scrann_comb"
echo "== stage 1: l5p/l5c six directions @ cl 1.5 =="
OMP_NUM_THREADS=4 $PY ../run_focus.py . "$C1" 1 || exit 1
rm -f l5p_*.frd l5c_*.frd l5p_*.dat l5c_*.dat l5p_*.cvg l5c_*.cvg l5p_*.sta l5c_*.sta l5p_*.12d l5c_*.12d spooles.out
echo "stage1 done"

echo "== stage 2: l4 scrann lat/roll/comb @ cl 1.5 (post-fillet) =="
OMP_NUM_THREADS=4 $PY ../run_focus.py . "l4_scrann_lat,l4_scrann_roll,l4_scrann_comb" 1 || exit 1
rm -f l4_scrann_*.frd l4_scrann_*.dat l4_scrann_*.cvg l4_scrann_*.sta l4_scrann_*.12d spooles.out
echo "stage2 done"

echo "== stage 3: l4 scrann lat @ cl 0.8 (convergence) =="
$PY - <<'EOF' || exit 1
import importlib.util, os, sys
D = os.path.abspath(".")
spec = importlib.util.spec_from_file_location("R", os.path.join(D, "run_r9fea.py"))
R = importlib.util.module_from_spec(spec); sys.path.insert(0, D); spec.loader.exec_module(R)
R.mesh(R.PARTS["l4"][0], 0.8)
R.deck("l4", "l4_scrann_lat", 0.8)
R.solve("l4", "l4_scrann_lat", 0.8)
EOF
rm -f l4_scrann_lat_c0.8.frd l4_scrann_lat_c0.8.dat l4_scrann_lat_c0.8.cvg l4_scrann_lat_c0.8.sta l4_scrann_lat_c0.8.12d spooles.out
echo "stage3 done"

echo "== cleanup meshes/decks (scratch) =="
rm -f fix_w_link5_plate*.msh fix_w_link5_cage*.msh fix_w_link4*.msh fix_w_link4_cl*.msh
rm -f l5p_*.inp l5c_*.inp l4_scrann_lat*.inp l4_scrann_roll*.inp l4_scrann_comb*.inp
echo "FIX FEA DONE"
