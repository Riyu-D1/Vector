#!/bin/sh
# rebuild/mainfea/run_lt.sh <part> <cl> <tag> [loads.json] [partdir|-]
# [UPGRADE stage C] ONE ccx job, then delete its mesh/deck/scratch at once.
# partdir "-" = the original part (no RB_PARTDIR).  Result -> res_up_<part>_<tag>.txt
cd "$(dirname "$0")" || exit 1
PY=~/opt/anaconda3/bin/python
part=$1; cl=$2; tag=$3; loads=${4:-loads.json}; pd=${5:-$HOME/Vector-audit/rebuild/lighten/out}
out=res_up_${part}_${tag}.txt
if [ "$pd" = "-" ]; then
  RB_LOADS=$loads RB_TAG=_$tag OMP_NUM_THREADS=4 "$PY" run_fcfea.py "$part" "$cl" 0 > "$out" 2>&1
else
  RB_PARTDIR=$pd RB_LOADS=$loads RB_TAG=_$tag OMP_NUM_THREADS=4 "$PY" run_fcfea.py "$part" "$cl" 0 > "$out" 2>&1
fi
rc=$?
t=${part}_$tag
rm -f "$t".msh "$t".inp "$t".frd "$t".dat "$t".cvg "$t".sta "$t".12d "$t".geo spooles.out
grep -E "nodes|peak|BINDING|FAILED" "$out" | tail -7
exit $rc
