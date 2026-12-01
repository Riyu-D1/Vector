#!/bin/sh
# rebuild/mainfea/run_up_batch.sh - [UPGRADE stage C] final FEA set, STRICTLY sequential
# (run_lt.sh = one ccx job + immediate scratch delete). loads_up*.json = rb_loads.py --up [--alt].
cd "$(dirname "$0")" || exit 1
L=$HOME/Vector-audit/rebuild/lighten/out
: > up_batch.log
run() { echo "== $*" >> up_batch.log; ./run_lt.sh "$@" >> up_batch.log 2>&1; }
run dogleg_l 1.4 orig_up_c14 loads_up.json -
run dogleg_l 1.4 lt_up_c14 loads_up.json $L
run dogleg_l 1.0 lt_up_c10 loads_up.json $L
run dogleg_l 1.4 lt_upalt_c14 loads_up_alt.json $L
run fore_r2 1.4 orig_up_c14 loads_up.json -
run fore_r2 1.4 lt_up_c14 loads_up.json $L
run fore_r2 1.4 lt_upalt_c14 loads_up_alt.json $L
export RB_SOLVER="ITERATIVE CHOLESKY"
run fore_r2 1.0 lt_up_c10 loads_up.json $L
echo "UP BATCH DONE" >> up_batch.log
