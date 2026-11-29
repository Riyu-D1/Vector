#!/bin/sh
# rebuild/mainfea/run_fix2_fea.sh - [FIX2] fore_l2 boss FEA per REPORT_REBUILD §11 #2:
# envelope loads: cl 2.0 + 1.4, then cl 1.0; FULLCHECK (loads_alt) same pair.
# Acceptance: governing SF >= 2 AND cl1.4 -> cl1.0 peak change <= 15%.
# Sequential ccx (RAM-bounded host). Scratch cleaned at the end.
PY=~/opt/anaconda3/bin/python
cd "$(dirname "$0")"

echo "== fore_l2 envelope cl2.0+1.4 =="
OMP_NUM_THREADS=4 $PY run_fcfea.py fore_l2 2.0 1.4 > res_fore_l2_fix.txt 2>&1 || exit 1
echo "== fore_l2 envelope cl1.0 =="
OMP_NUM_THREADS=4 $PY run_fcfea.py fore_l2 1.0 0 > res_fore_l2_fix_c10.txt 2>&1 || exit 1
echo "== fore_l2 alt(FULLCHECK) cl2.0+1.4 =="
RB_LOADS=loads_alt.json RB_TAG=_alt OMP_NUM_THREADS=4 $PY run_fcfea.py fore_l2 2.0 1.4 > res_fore_l2_fix_alt.txt 2>&1 || exit 1
echo "== fore_l2 alt(FULLCHECK) cl1.0 =="
RB_LOADS=loads_alt.json RB_TAG=_alt OMP_NUM_THREADS=4 $PY run_fcfea.py fore_l2 1.0 0 > res_fore_l2_fix_alt_c10.txt 2>&1 || exit 1

rm -f fore_l2*.frd fore_l2*.msh fore_l2*.inp fore_l2*.dat fore_l2*.cvg fore_l2*.sta fore_l2*.12d fore_l2*_norm.step spooles.out
echo "FIX2 FEA DONE"
