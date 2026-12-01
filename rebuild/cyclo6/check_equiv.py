"""rebuild/cyclo6/check_equiv.py - the vectorised cyclo6 load_model must
reproduce the cyclo5 load_model (same ap/cyc geometry = cyclo5) per pin.
Prints the max relative force deviation over a test grid; PASS < 1e-4."""
import importlib.util, math, os, sys, time
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "cyclo5"))          # cyclo5 ap/cyc
import ap, cyc
def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
L5 = load("lm5", os.path.join(H, "..", "cyclo5", "load_model.py"))
L6 = load("lm6", os.path.join(H, "load_model.py"))
mat = L5.MATS["PETG-CF"]; worst = 0.0
for clr in (0.01, 0.05, 0.08):
    ap.CLR_TOOTH = clr
    for T in (0.5, 2.0, 3.3):
        for th in (0.0, 1.1, 4.0):
            t0 = time.time(); a = L5.ring_pass(T, th, False, 5.0, mat); t1 = time.time()
            b = L6.ring_pass(T, th, False, 5.0, mat); t2 = time.time()
            d = np.abs(a["F"] - b["F"]).max() / max(a["F"].max(), 1e-9)
            dg = np.abs(a["st"]["g"] - b["st"]["g"]).max()
            worst = max(worst, d)
            print(f"clr {clr} T {T} th {th}: max|dF|/Fmax {d:.2e}  max|dg| {dg:.1e} mm  t5 {t1-t0:.2f}s t6 {t2-t1:.3f}s")
for (RP, E, sec, h) in ((1.25, 0.40, True, 0.10), (1.5, 0.47, True, 0.0), (1.5, 0.38, False, 0.2)):
    ap.GEAR[999] = dict(N=40, R=23.5, RP=RP, E=E); ap.TIP_RELIEF = (h, 0.55); ap.CLR_TOOTH = 0.06
    for T, th in ((1.0, 0.7), (3.3, 2.9)):
        a = L5.ring_pass(T, th, sec, 6.0, mat, ratio=999); b = L6.ring_pass(T, th, sec, 6.0, mat, ratio=999)
        d = np.abs(a["F"] - b["F"]).max() / max(a["F"].max(), 1e-9); worst = max(worst, d)
        print(f"RP {RP} E {E} disc2 {sec} relief {h} T {T}: max|dF|/Fmax {d:.2e}")
print("(geometries must pass the cyc.py undercut gate; self-intersecting outlines are out of scope)")
print("EQUIV PASS" if worst < 1e-4 else "EQUIV FAIL", f"worst {worst:.2e}")
