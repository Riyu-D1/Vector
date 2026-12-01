"""rebuild/cyclo6/motor_bound.py - lobe SF (all-pin metric, both discs,
n_theta 49) at the motor-driven J2 bound I_cap*Kt*40 = 4.71 N.m (fault case:
eta -> 1, stall into an obstacle), cyclo5 vs cyclo6."""
from multiprocessing import Pool
import verify_act6 as V
if __name__ == "__main__":
    jobs = [(g, c, 4.71, 49) for g in ("cyclo5", "cyclo6") for c in (0.01, 0.03, 0.05, 0.08)]
    with Pool(8) as p:
        res = p.map(V.sf_job, jobs)
    lines = ["%s clr %.2f  SF @4.71 N.m %.2f (legacy max-F pin %.2f)" % (g, c, sf, lg) for g, c, T, sf, lg, *_ in res]
    open("motor_bound.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
