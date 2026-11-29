#!/bin/sh
# rebuild/mainfea/run_batch.sh - REBUILD main-link FEA batch (sequential; RAM-bounded host)
PY=~/opt/anaconda3/bin/python
cd "$(dirname "$0")"
for spec in "dogleg_r 2.0 1.4" "dogleg_l 2.0 1.4" "fore_l2 2.0 1.4" "fore_r2 2.0 0" "link1 2.0 0" "upper_out 2.0 0" "upper_back 2.0 0" \
            "front_spacer_j2 2.0 0" "front_spacer_j3 2.0 0" "flange_j2 2.0 0" "flange_j3 2.0 0" "back_spacer_j2 2.0 0" \
            "cy2_carrier 2.0 0" "cy3_carrier 2.0 0" "cy2_out_flange 2.0 0" "cy3_out_flange 2.0 0" "cy2_housing 2.0 0" "cy3_housing 2.0 0" "base_reinf 2.0 0"; do
  set -- $spec
  OMP_NUM_THREADS=4 $PY run_fcfea.py $1 $2 $3 > res_$1.txt 2>&1
  rm -f $1.frd $1_f.frd $1.msh $1_f.msh $1.dat $1_f.dat $1.12d $1_f.12d $1.cvg $1_f.cvg $1.sta $1_f.sta spooles.out
  echo "done $1" >> batch.log
done
echo BATCH DONE >> batch.log
