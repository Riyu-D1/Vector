#!/bin/sh
# rebuild/mainfea/run_up_batch2.sh - [UPGRADE stage C] dogleg_l FULLCHECK-direction baseline; sequential.
cd "$(dirname "$0")" || exit 1
while ! grep -q "UP BATCH DONE" up_batch.log 2>/dev/null; do sleep 20; done
: > up_batch2.log
run() { echo "== $*" >> up_batch2.log; ./run_lt.sh "$@" >> up_batch2.log 2>&1; }
run dogleg_l 1.4 orig_upalt_c14 loads_up_alt.json -
run dogleg_l 1.0 lt_upalt_c10 loads_up_alt.json $HOME/Vector-audit/rebuild/lighten/out
echo "UP BATCH2 DONE" >> up_batch2.log
