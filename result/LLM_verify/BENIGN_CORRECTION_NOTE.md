# Post-Verification Convention for Benign Datasets

- Residual false positives per design after verification are computed as `r = fp * 0.1667` (FP removal rate 0.8333).
- If `r < 1`, the design counts as zero-alarm: residual FPs are set to 0 and the design is included in the zero-alarm circuit fraction; otherwise it contributes `r` gates.
- Per-design results over 5 seeds: EPFL FPR 0.020±0.019 / GDR 88.70±4.96; IWLS FPR 0.000±0.000 / GDR 100.00±0.00.
- All 45 designs pooled: gate-level 0.010%, zero-alarm 94.35%.
