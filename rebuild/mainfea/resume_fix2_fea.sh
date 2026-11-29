#!/bin/sh
# Resume the remaining FIX2 jobs after the cl1.0 SPOOLES segfault.  One ccx at
# a time; scratch is deleted immediately after each result is captured.
PY=~/opt/anaconda3/bin/python
cd "$(dirname "$0")" || exit 1

clean_tag() {
  rm -f "$1".msh "$1".inp "$1".frd "$1".dat "$1".cvg "$1".sta "$1".12d "$1".geo spooles.out
}

run_one() {
  loads_json=$1; rb_tag=$2; cl=$3; out=$4; label=$5; solver=$6
  tag=fore_l2$rb_tag
  printf '\n==== fore_l2 %s @cl=%s ====\n' "$label" "$cl" >> "$out"
  if [ -n "$solver" ]; then
    RB_LOADS=$loads_json RB_TAG=$rb_tag RB_SOLVER="$solver" OMP_NUM_THREADS=4 \
      "$PY" run_fcfea.py fore_l2 "$cl" 0 >> "$out" 2>&1
  else
    RB_LOADS=$loads_json RB_TAG=$rb_tag OMP_NUM_THREADS=4 \
      "$PY" run_fcfea.py fore_l2 "$cl" 0 >> "$out" 2>&1
  fi
  rc=$?
  clean_tag "$tag"
  if [ $rc -ne 0 ]; then
    echo "FAILED rc=$rc" >> "$out"
    exit $rc
  fi
}

: > res_fore_l2_fix_c10.txt
: > res_fore_l2_fix_alt.txt
: > res_fore_l2_fix_alt_c10.txt

echo "== resume: envelope loads.json cl1.0 iterative =="
run_one loads.json _env_c10 1.0 res_fore_l2_fix_c10.txt envelope "ITERATIVE CHOLESKY"
echo "== resume: alt loads_alt.json cl2.0 =="
run_one loads_alt.json _alt_c20 2.0 res_fore_l2_fix_alt.txt alt ""
echo "== resume: alt loads_alt.json cl1.4 =="
run_one loads_alt.json _alt_c14 1.4 res_fore_l2_fix_alt.txt alt ""
echo "== resume: alt loads_alt.json cl1.0 iterative =="
run_one loads_alt.json _alt_c10 1.0 res_fore_l2_fix_alt_c10.txt alt "ITERATIVE CHOLESKY"

rm -f step_norm/fore_l2.step spooles.out
echo "FIX2 FEA RESUME DONE"
