# Research Methodology

## Research Questions
- **RQ1:** How much do neighbouring-cell observations improve position estimates over serving-cell-only estimates?
- **RQ2:** Can physics-informed ML residual correction + crowd-calibrated path loss outperform mathematical positioning baselines?
- **RQ3:** How does geographical environment (urban vs suburban) affect positioning accuracy?
- **RQ4:** Does combining GNSS and cellular estimates improve robustness under degraded GNSS conditions?
- **RQ5:** Can Split Conformal Prediction reliably calibrate uncertainty radii and trigger abstention on unreliable inputs?

## Anti-Leakage Protocol
- Never randomly split time-adjacent drive-test observations.
- Always report **Spatial Holdout**, **Temporal Holdout**, and **Device Holdout** separately.
- Exclude all device/subscriber identifiers from feature matrices.
