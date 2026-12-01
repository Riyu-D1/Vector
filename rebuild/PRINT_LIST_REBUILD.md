# rebuild/PRINT_LIST_REBUILD.md — print plan delta over `final/PRINT_LIST.md`

Printer **Bambu A1 (256³), PETG-CF only, hardened 0.4 nozzle**, filament dried.
This list supersedes `final/PRINT_LIST.md` wherever they conflict — in
particular the final list's cyclo4 actuator table and monolithic R9 `w_link5`
row are historical; use the **cyclo6** rows [CYC6] and the Stage C lightened
links [LT] (`rebuild/lighten/out`, REPORT_UPGRADE stage C; same holes, bosses
and print orientation, `lighten_checks.txt`) (REPORT_UPGRADE stage A —
they replace the cyclo5 rows) and the split `w_link5` pair below.
Every part not listed here prints exactly as in `final/PRINT_LIST.md`
(arm2b/cad3 structure otherwise unchanged). Largest printed part dimension in
the whole arm is still ≤ 200 mm (fore plates 171.6 mm); every rebuild part is
watertight (trimesh) and ≤ 82 mm.

## Changed parts

| Part | STL/STEP | Vol cc | Solid g | Bbox mm | Orientation (layer axis) | Supports | Walls / infill |
|---|---|---|---|---|---|---|---|
| housing ×2 [CYC6] | rebuild/cyclo6/out | 50.7 | 53.0 (0.8 fill) | 57×57×54.4 | back face on bed (up = module +Z) | No — flutes are vertical slots | 6 / 40 % gyroid |
| disc1, disc2 ×2 each [CYC6] | rebuild/cyclo6/out | 6.8 | 9.0 | 46.7×46.7×5.6 | flat (lobe loads in-layer) | No | 100 %, 0.12 mm layers, profile offset per coupon |
| hub ×2 [CYC6] | rebuild/cyclo6/out | 4.5 | 5.9 | 20×44×19.5 | rotor flange down | No | 100 % |
| carrier ×2 [CYC6] | rebuild/cyclo6/out | 9.9 | 12.9 | 43×43×8.5 | plate down (1.5 mm plate now) | No | 100 % |
| out_flange, pin_ring, front_ring, mag_puck ×2 | rebuild/cyclo6/out | 3.8 / 0.7 / 0.9 / 0.5 | — | — | flat | No | 100 % |
| fore_l2 | cad/arm2b/out | 29.83 | 39.1 | 171.6×5.0×57.0 | flat plate down (up = y) | No | 6 / 40 % |
| fore_r2 [LT] | rebuild/lighten/out | 18.72 | 24.5 | 171.6×5.0×57.0 | flat plate down (up = y) | No — through-pockets, vertical walls | 6 / 40 % |
| dogleg_l [LT] | rebuild/lighten/out | 17.90 | 23.4 | 76.1×5.0×99.0 | flat cheek down (up = y) | No — one through-pocket | 6 / 40 % |
| w_link4 | rebuild/wrist/out | 18.41 | 24.1 | 81.7×51.3×53.2 | horn plate down (up = b) | as R9 | 6 / 40 % |
| w_grip_frame | rebuild/wrist/out | 21.48 | 28.1 | 62.4×64.0×59.8 | keel bottom on bed (up = h) | as R9 | 6 / 40 % |
| w_link5_plate [FIX1] | rebuild/wrist/out | 1.73 | 2.3 | 25.9×32.8×4.0 + rib slivers | plate top on bed (up = h) | No | 6 / 40 % |
| w_link5_cage [FIX1] | rebuild/wrist/out | 12.03 | 15.8 | 50.2×36.2×48.2 | on its side, mating faces up (up = b) | Yes — window tops | 6 / 40 % |
| w_j4_cradle | rebuild/wrist/out (= R9) | 15.54 | 20.4 | 49.6×52.5×29.0 | bolt plate on bed (up = b) | as R9 | 6 / 40 % |

**Orientation correction (audit finding):** `final/PRINT_LIST.md` says
w_link5 prints "−a end on bed" (layers ⊥ a). Every R5–R9 FEA verdict for
that part was evaluated with the layer axis = h (refine/REFINE-LOG.md §14:
up=a puts the horn-ring plate bending σ_aa across layers, SF ≈ 1.5).
[FIX1] the monolith is replaced by the split pair: **w_link5_plate prints
plate-face down (up = h)** — matching this correction — and
**w_link5_cage prints on its side (up = b)**; the FEA layer axes are
l5p = z (h), l5c = y (b) exactly as printed.

## Actuator build actions (cyclo6, REPORT_UPGRADE stage A)

1. Print `final/out/coupon.stl` first; set the disc profile offset so the
   coupon station reads 0.00–0.05 mm. cyclo6 is verified to lobe SF ≥ 2.05
   over 0…3.3 N·m at every effective flank clearance 0.01–0.05 mm (all
   loaded pins counted, both discs; 1.55 at 0.08, 1.35 at 0.10 —
   `rebuild/cyclo6/verify_act6.txt`).
2. Ring pins **ISO 8734 Ø3×12** (82 + spares, unchanged, now on a Ø49 pin
   circle), output pins **Ø3×16** (12 + spares), pressed 4.5 mm into the
   carrier; 6702 must be **chrome-steel 52100** (C0 ≥ 0.58 kN; SF 3.56 at
   J2 worst) — not the stainless W61702 (SF 1.78).
3. Out-pin holes: print undersize and **ream all 6 per disc to Ø4.05**
   (= 3 + 2·E 0.49 + 2·CLR_OUT 0.035). Check with a Ø3 pin offset by the
   eccentricity: free orbit, no binding.
4. Selective pin fit + 200-rev greased run-in, then measure output
   backlash with the motor locked (`python -m bringup.backlash`): flank
   share 0.42° at 0.05 mm + out-pin 2·0.035/17 rad = 0.24°, so
   **accept total ≤ 0.65°**, reject > 0.87° (= 0.08 mm flank
   clearance: 0.63 + 0.24); between the two = rework (lobe SF < 2 above
   0.05 mm).
5. Hub rotor flange is 3.0 mm: M3×5 ISO 7380 + Loctite 243,
   1.3 mm under-head; do not over-tighten (≤ 0.5 N·m).
