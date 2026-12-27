# PSD Ride Analysis

Python motorsport ride analysis tool for two comparable laps. The supplied example uses public Assetto Corsa telemetry from a Corvette C7.R at Spa-Francorchamps. It is a software proof of concept, not physical validation or evidence of a setup change.

## Run

Python 3.10 or newer is recommended. From the repository root on macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows activate with `.venv\Scripts\activate`. Open the local URL printed by Streamlit (normally http://localhost:8501). No internet connection is needed after installation.

## Use

1. Select reference and comparison laps (02 / 03 by default).
2. Select ride channels and the normalized lap region.
3. Set the Welch window, duration, overlap, detrend and frequency band.
4. Inspect PSD overlays, band RMS, and the frequency of the largest PSD value inside the selected band.
5. Open Track vibration for the moving band-limited RMS and shared-scale track maps.
6. Export the comparison, spectra or track RMS as CSV. Use the Plotly camera icon for chart images.

To supply other data, choose Upload two datasets and import CSV or Parquet files with the canonical channel names listed in 05_Documentation/Data_Source.md. The files must have consistent units, time in seconds, matched progress basis and similar sampling rates. For a time-only file, progress is normalized elapsed time, not track position.

## Repository

- 01_Inputs — four reference laps and lap metadata
- 02_Analysis — data preparation, analysis functions and batch result export
- 03_Tests — numerical checks and reference data checks
- 04_Results — generated comparison plots and numerical CSVs
- 05_Documentation — data provenance, channel schema and methodology
- app.py — interactive Streamlit interface

## Repeat the results

```bash
python -m unittest discover -s 03_Tests -v
python 02_Analysis/export_results.py
```

The original source is not needed to start. To regenerate the input files, download telemetry.parquet from the dataset link in Data_Source.md and run:

```bash
python 02_Analysis/prepare_spa.py /path/to/telemetry.parquet
```

Review the data-source limitations before publishing conclusions.
