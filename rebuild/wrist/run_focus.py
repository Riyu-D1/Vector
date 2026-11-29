"""rebuild/wrist/run_focus.py - governing-case FEA set for the wrist
(subset of the R9 campaign: the cases that set the R9 acceptance table).
Usage: python run_focus.py <fea_dir> [case,case,...] [nworkers]"""
import os, sys, importlib.util
from concurrent.futures import ThreadPoolExecutor
D = os.path.abspath(sys.argv[1])
spec = importlib.util.spec_from_file_location("R", os.path.join(D, "run_r9fea.py"))
R = importlib.util.module_from_spec(spec); sys.path.insert(0, D); spec.loader.exec_module(R)
FOCUS = ["l4_scrann", "l4_scrann_flop", "l4_scrann_lat", "l4_scrann_roll", "l4_scrann_up", "l4_scrann_comb",
         "l5_scrann", "l5_scrann_flop", "l5_scrann_up", "l5_scrann_lat", "l5_scrann_roll", "l5_scrann_comb",
         "gf_scrann", "gf_scrann_lat", "gf_scrann_roll", "gf_scrann_comb", "gf_scrann_up",
         "cr_boltface", "cr_boltface_roll", "cr_boltface_lat"]
cases = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else FOCUS
nw = int(sys.argv[3]) if len(sys.argv) > 3 else 3
parts = sorted({c.split("_")[0] for c in cases})
for p in parts:                       # meshes first (sequential, gmsh is multi-threaded)
    R.mesh(R.PARTS[p][0], R.CL)
for c in cases:
    if not os.path.exists(os.path.join(D, c + ".inp")):
        R.deck(c.split("_")[0], c)
with ThreadPoolExecutor(max_workers=nw) as ex:
    list(ex.map(lambda c: R.solve(c.split("_")[0], c), cases))
print("FOCUS DONE")
