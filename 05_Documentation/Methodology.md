# Methodology

## Sampling and windowing

Calculate the median time interval of each lap and choose the lower median sampling rate. Interpolate the near-uniform reference samples onto this common grid. Reject large timestamp gaps, invalid values, or mismatched sampling rates rather than silently applying inappropriate interpolation. For a substantially faster source, apply proper anti-alias filtering before resampling. The dashboard restricts analysis to 80% of Nyquist (and 25 Hz maximum). Original acquisition filtering is unknown.

Default: 4 s Hann windows, 50% overlap, constant detrending, one-sided Welch density. Each window contains approximately 257 samples; the frequency spacing is roughly 0.25 Hz. Welch averaging reduces variance but trades frequency resolution for statistical averaging. Shorter regions allow localized analysis but provide fewer windows.

## PSD and band metrics

Welch PSD estimates signal power per unit frequency. For a channel measured in mm, the PSD is in mm²/Hz. The square root of the integrated PSD in a frequency band is the estimated band RMS in the original channel unit. Default band: 1–15 Hz. The peak frequency is the largest PSD value inside the selected band, including band boundaries; a peak at a band edge is not an identified natural frequency. A 1 Hz lower limit is not a universal mode boundary.

The percentage change is 100 × (RMS_B / RMS_A − 1). The nominal roll, pitch and ride-height offsets are removed during window detrending. Different speeds, braking, kerb use, trajectory and other excitation can alter results independently of suspension setup.

## Track vibration

Apply a fourth-order Butterworth bandpass in second-order-section form with forward/backward zero-phase filtering. Calculate moving RMS in a centred time window (2 s default). Exclude the edges to reduce boundary effects. Plot against normalized lap distance, or elapsed-time percentage if position/distance is absent. The colour maps use the same scale for both runs. Rolling RMS and integrated Welch PSD are complementary estimates, not numerically identical owing to finite windows and filter response.

## Verification and limitations

Synthetic signal tests check expected frequency, amplitude and PSD gain, constant detrending, matching signals, band-limited RMS, timestamp integrity and reference-lap consistency. These verify the analysis implementation, not the physical model or the source sensor fidelity. No modal identification, setup attribution, causal diagnosis, true suspension load measurement or physical vehicle validation is claimed.

Next step: import lap-matched real test-rig or on-car telemetry, compare speed-matched or equivalent sections, and correlate PSD changes with suspension settings and independent ride measurements.
