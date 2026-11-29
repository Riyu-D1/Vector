#!/bin/sh
# rebuild/mainfea/run_batch_alt.sh - binding parts re-run with the FULLCHECK pose directions
# (loads_alt.json: fc_loads pose per part, envelope payload at that pose)
PY=~/opt/anaconda3/bin/python
cd "$(dirname "$0")"
while ! grep -q "BATCH DONE" batch.log 2>/dev/null; do sleep 30; done
for spec in "dogleg_r 2.0 1.4" "dogleg_l 2.0 1.4" "fore_l2 2.0 0" "fore_r2 2.0 0" "upper_out 2.0 0" "upper_back 2.0 0" "front_spacer_j3 2.0 0"; do
  set -- $spec
  RB_LOADS=loads_alt.json RB_TAG=_alt OMP_NUM_THREADS=4 $PY run_fcfea.py $1 $2 $3 > res_$1_alt.txt 2>&1
  rm -f $1_alt.frd $1_alt_f.frd $1_alt.msh $1_alt_f.msh $1_alt*.dat $1_alt*.12d $1_alt*.cvg $1_alt*.sta spooles.out
  echo "done $1_alt" >> batch.log
done
echo ALT DONE >> batch.log
