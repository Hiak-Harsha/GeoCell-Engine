# Known Limitations

1. **No Arbitrary Phone-Number Lookup:** A phone number is an identifier, not a location signal. MNGRE only positions enrolled, consenting test devices or authorised records.
2. **Crowdsourced Cell Coordinates:** Public datasets (OpenCelliD) contain estimated cell centroids with coverage gaps and missing sector azimuths.
3. **Android Modem Variance:** Timing Advance and neighbouring-cell RSRP availability vary by Android version, chipset, and carrier.
4. **Regional Generalisation:** Models calibrated in one city/environment must be re-validated via spatial holdout before use elsewhere.
