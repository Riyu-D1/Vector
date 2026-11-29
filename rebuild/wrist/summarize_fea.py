"""rebuild/wrist/summarize_fea.py - per-case governing values from the
analyze_r3/sigscan_r3 text outputs + SF vs the R7 mode allowables
(in-layer VM 25, layer-normal tension 12.5, compression 15, interlayer
shear 8 [6.1 lower bound]).  SF2 gates: 12.5 / 6.25 / 7.5 / 4.0.
Usage: python summarize_fea.py <dir> <suffix>   (e.g. fea _rb)"""
import glob, os, re, sys
D, SUF = sys.argv[1], sys.argv[2]
AL = dict(vm=25.0, ten=12.5, comp=15.0, tau=8.0)
rows = []
for f in sorted(glob.glob(os.path.join(D, "*%s.txt" % SUF))):
    case = os.path.basename(f)[:-len(SUF) - 4]
    t = open(f).read()
    vm = max([float(x) for x in re.findall(r"VM_in-layer ([\d.]+)", t)] or [0])
    ten = re.search(r"tensile sig_n ([+-][\d.]+) / [\d.]+ / [\d.]+ MPa @n\d+ \(([^)]*)\)", t)
    comp = re.search(r"compress sig_n ([+-][\d.]+) / [\d.]+ / [\d.]+ MPa @n\d+ \(([^)]*)\)", t)
    tau = re.search(r"interlayer tau [+-][\d.]+ / [\d.]+ / ([\d.]+) MPa @n\d+ \(([^)]*)\)", t)
    umax = re.search(r"max\|U\| ([\d.]+) mm", t)
    r = dict(case=case, vm=vm, ten=max(0.0, float(ten.group(1))) if ten else 0.0, ten_at=ten.group(2) if ten else "",
             comp=-min(0.0, float(comp.group(1))) if comp else 0.0, comp_at=comp.group(2) if comp else "",
             tau=float(tau.group(1)) if tau else 0.0, tau_at=tau.group(2) if tau else "", u=float(umax.group(1)) if umax else 0)
    r["sf"] = dict(vm=AL["vm"] / max(r["vm"], 1e-9), ten=AL["ten"] / max(r["ten"], 1e-9), comp=AL["comp"] / max(r["comp"], 1e-9), tau=AL["tau"] / max(r["tau"], 1e-9))
    r["bind"] = min(r["sf"], key=r["sf"].get)
    rows.append(r)
print("%-20s %6s %6s %6s %6s | %5s %5s %5s %5s | bind  (tau vs 6.1)  |U|" % ("case", "VMin", "ten", "comp", "tau", "SFvm", "SFten", "SFcmp", "SFtau"))
for r in rows:
    s = r["sf"]
    print("%-20s %6.2f %6.2f %6.2f %6.2f | %5.2f %5.2f %5.2f %5.2f | %-4s %5.2f  %.3f   ten@(%s) comp@(%s) tau@(%s)" % (
        r["case"], r["vm"], r["ten"], r["comp"], r["tau"], s["vm"], s["ten"], s["comp"], s["tau"], r["bind"], 6.1 / max(r["tau"], 1e-9), r["u"], r["ten_at"], r["comp_at"], r["tau_at"]))
