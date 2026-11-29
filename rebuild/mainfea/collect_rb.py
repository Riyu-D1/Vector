"""rebuild/mainfea/collect_rb.py - before/after main-link SF table.
Before = fullcheck/fea/results.txt (arm-fullfix, 0.25 kg, fc poses; the
'_g'/'_h' fine-mesh rows where present).  After = rebuild runs: loads.json
(envelope max-|M| pose) and loads_alt.json (FULLCHECK pose direction with
the envelope payload); the governing (lowest) SF of coarse/fine is used."""
import glob, os, re
H = os.path.dirname(os.path.abspath(__file__))
before = {}
cur = None
for line in open(os.path.join(H, "..", "..", "fullcheck", "fea", "results.txt")):
    m = re.match(r"^(\S+)\s+\d+ nodes", line)
    if m:
        cur = m.group(1)
    m = re.search(r"BINDING (\w+) SF\s+([\d.]+)", line)
    if m and cur:
        base = re.sub(r"_(g|h|d)$", "", cur)
        sf = float(m.group(2))
        before[base] = min(before.get(base, (9e9, ""))[0], sf), m.group(1)
def after(fn):
    if not os.path.exists(fn):
        return None
    vals = [(float(s), mode) for mode, s in re.findall(r"BINDING: (\w+) \(SF ([\d.]+)\)", open(fn).read())]
    return min(vals) if vals else None
rows = []
for f in sorted(glob.glob(os.path.join(H, "res_*.txt"))):
    p = os.path.basename(f)[4:-4]
    if p.endswith("_alt"):
        continue
    a = after(f); b = after(os.path.join(H, "res_%s_alt.txt" % p))
    gov = min([x for x in (a, b) if x], default=None)
    rows.append((p, before.get(p), a, b, gov))
import json
import numpy as np
LA = json.load(open(os.path.join(H, "loads.json"))); LB = json.load(open(os.path.join(H, "loads_before.json")))
LT = json.load(open(os.path.join(H, "loads_alt.json")))
done = {r[0] for r in rows}
for p in sorted(before):
    if p in done or p not in LA:
        continue
    ratio = max(max(np.linalg.norm(L[p]["M"]) / np.linalg.norm(LB[p]["M"]), np.linalg.norm(L[p]["F"]) / np.linalg.norm(LB[p]["F"])) for L in (LA, LT))
    rows.append((p + " (scaled)", before[p], None, None, (before[p][0] / ratio, before[p][1] + ", x1/%.2f" % ratio)))
print("| Part | Before SF @0.25 kg (FULLCHECK) | After SF, envelope max-|M| pose | After SF, FULLCHECK pose dir. @ envelope payload | Governing after | SF2 |")
print("|---|---|---|---|---|---|")
for p, b, a, alt, g in rows:
    f = lambda x: "%.2f (%s)" % x if x else "-"
    print("| %s | %s | %s | %s | **%s** | %s |" % (p, f(b), f(a), f(alt), f(g), "PASS" if g and g[0] >= 2.0 else ("FAIL" if g else "-")))
