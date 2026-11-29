#!/bin/sh
# rebuild/mainfea/run_fix2_fea.sh - [FIX2] fore_l2 FEA per REPORT_REBUILD §11 #2.
# Load order: envelope loads.json cl 2.0/1.4 then cl 1.0, followed by
# FULLCHECK-direction loads_alt.json in the same mesh order.  Every ccx job is
# sequential; each job's mesh/deck/scratch files are deleted immediately after
# its fc_analyze result has been written.
# Acceptance: governing SF >= 2 AND cl1.4 -> cl1.0 peak change <= 15%.
PY=~/opt/anaconda3/bin/python
cd "$(dirname "$0")" || exit 1

clean_tag() {
  rm -f "$1".msh "$1".inp "$1".frd "$1".dat "$1".cvg "$1".sta "$1".12d "$1".geo spooles.out
}

run_one() {
  loads_json=$1
  rb_tag=$2
  cl=$3
  out=$4
  label=$5
  solver=$6
  tag=fore_l2$rb_tag
  printf '\n==== fore_l2 %s @cl=%s ====\n' "$label" "$cl" >> "$out"
  RB_LOADS=$loads_json RB_TAG=$rb_tag RB_SOLVER="$solver" OMP_NUM_THREADS=4 \
    "$PY" run_fcfea.py fore_l2 "$cl" 0 >> "$out" 2>&1
  rc=$?
  clean_tag "$tag"
  if [ $rc -ne 0 ]; then
    echo "FAILED rc=$rc" >> "$out"
    exit $rc
  fi
}

: > res_fore_l2_fix.txt
: > res_fore_l2_fix_c10.txt
: > res_fore_l2_fix_alt.txt
: > res_fore_l2_fix_alt_c10.txt

echo "== fore_l2 envelope loads.json cl2.0 =="
run_one loads.json _env_c20 2.0 res_fore_l2_fix.txt envelope ""
echo "== fore_l2 envelope loads.json cl1.4 =="
run_one loads.json _env_c14 1.4 res_fore_l2_fix.txt envelope ""
echo "== fore_l2 envelope loads.json cl1.0 =="
run_one loads.json _env_c10 1.0 res_fore_l2_fix_c10.txt envelope "ITERATIVE CHOLESKY"
echo "== fore_l2 alt loads_alt.json cl2.0 =="
run_one loads_alt.json _alt_c20 2.0 res_fore_l2_fix_alt.txt alt ""
echo "== fore_l2 alt loads_alt.json cl1.4 =="
run_one loads_alt.json _alt_c14 1.4 res_fore_l2_fix_alt.txt alt ""
echo "== fore_l2 alt loads_alt.json cl1.0 =="
run_one loads_alt.json _alt_c10 1.0 res_fore_l2_fix_alt_c10.txt alt "ITERATIVE CHOLESKY"

rm -f step_norm/fore_l2.step spooles.out
echo "FIX2 FEA DONE"
