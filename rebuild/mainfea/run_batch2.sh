#!/bin/sh
# rebuild/mainfea/run_batch2.sh - reduced continuation (host time budget): the parts whose
# FULLCHECK SF was < 10 or whose geometry changed (cyclo5 carrier/out_flange/housing),
# then the FULLCHECK-pose-direction re-runs of the binding parts.
PY=~/opt/anaconda3/bin/python
cd "$(dirname "$0")"
while pgrep -f "run_fcfea.py link1" > /dev/null; do sleep 15; done
rm -f link1.frd link1.msh link1.dat link1.12d link1.cvg link1.sta spooles.out; echo "done link1" >> batch.log
for spec in "upper_out 2.0 0" "upper_back 2.0 0" "front_spacer_j2 2.0 0" "front_spacer_j3 2.0 0" "cy2_carrier 2.0 0" "cy2_out_flange 2.0 0" "cy2_housing 2.0 0"; do
  set -- $spec
  OMP_NUM_THREADS=6 $PY run_fcfea.py $1 $2 $3 > res_$1.txt 2>&1
  rm -f $1.frd $1.msh $1.dat $1.12d $1.cvg $1.sta spooles.out
  echo "done $1" >> batch.log
done
for spec in "dogleg_r 2.0 0" "fore_l2 2.0 1.4" "upper_out 2.0 0"; do
  set -- $spec
  RB_LOADS=loads_alt.json RB_TAG=_alt OMP_NUM_THREADS=6 $PY run_fcfea.py $1 $2 $3 > res_$1_alt.txt 2>&1
  rm -f $1_alt*.frd $1_alt*.msh $1_alt*.dat $1_alt*.12d $1_alt*.cvg $1_alt*.sta spooles.out
  echo "done $1_alt" >> batch.log
done
echo BATCH2 DONE >> batch.log
