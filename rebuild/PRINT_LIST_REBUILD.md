# rebuild/PRINT_LIST_REBUILD.md — print plan delta over `final/PRINT_LIST.md`

Printer **Bambu A1 (256³), PETG-CF only, hardened 0.4 nozzle**, filament dried.
This list supersedes `final/PRINT_LIST.md` wherever they conflict — in
particular the final list's cyclo4 actuator table and monolithic R9 `w_link5`
row are historical; use the cyclo5 rows and the split `w_link5` pair below.
Every part not listed here prints exactly as in `final/PRINT_LIST.md`
(arm2b/cad3 structure otherwise unchanged). Largest printed part dimension in
the whole arm is still ≤ 200 mm (fore plates 171.6 mm); every rebuild part is
watertight (trimesh) and ≤ 82 mm.

## Changed parts

| Part | STL/STEP | Vol cc | Solid g | Bbox mm | Orientation (layer axis) | Supports | Walls / infill |
|---|---|---|---|---|---|---|---|
| housing ×2 | rebuild/cyclo5/out | 52.40 | 68.6 | 57×57×54.4 | back face on bed (up = module +Z) | No — flutes are vertical slots | 6 / 40 % gyroid |
| disc1, disc2 ×2 each | rebuild/cyclo5/out | 5.42 | 7.1 | 44.7×44.7×5.0 | flat (lobe loads in-layer) | No | 100 %, 0.12 mm layers, profile offset per coupon |
| hub ×2 | rebuild/cyclo5/out | 4.35 | 5.7 | 20×44×18.5 | rotor flange down | No | 100 % |
| carrier ×2 | rebuild/cyclo5/out | 11.32 | 14.8 | 43×43×9.5 | plate down (2.5 mm plate now) | No | 100 % |
| out_flange, pin_ring, front_ring, mag_puck ×2 | rebuild/cyclo5/out | 3.77 / 0.73 / 0.92 / 0.49 | — | — | flat | No | 100 % |
| fore_l2 / fore_r2 | cad/arm2b/out | 29.83 / 29.64 | 39.1 / 38.8 | 171.6×5.0×57.0 | flat plate down (up = y) | No | 6 / 40 % |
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

## Actuator build actions (cyclo5)

1. Print `final/out/coupon.stl` first; set the disc profile offset so the
   coupon station reads 0.00–0.03 mm (cyclo5 is verified to lobe SF ≥ 2.09
   over 0…3.3 N·m only at ≤ 0.03 mm effective flank clearance — 1.82 at
   0.05, 1.67 at 0.08; `rebuild/cyclo5/verify_act5.txt`).
2. Ring pins are now **ISO 8734 Ø3×12** (82 + spares), output pins
   **Ø3×14** (12 + spares), pressed 4.1 mm into the carrier; 6702 must be
   **chrome-steel 52100** (C0 ≥ 0.58 kN) — not the stainless W61702 (C0 0.29).
3. Selective pin fit + 200-rev greased run-in, then measure output
   backlash with the motor locked: flank share must be ≤ 0.21° (= 0.03 mm
   effective clearance from the load model); the out-pin holes add up to
   2·CLR_OUT/16.5 mm ≈ 0.49° on top ([FIX7] CLR_OUT 0.12 → 0.07), so
   **accept total ≤ 0.70°** (0.21 + 0.49), reject
   > 0.9° (≈ 0.05 mm flank clearance).
4. Hub rotor flange is 3.0 mm (was 4.0): M3×5 ISO 7380 + Loctite 243,
   1.3 mm under-head; do not over-tighten (≤ 0.5 N·m).
