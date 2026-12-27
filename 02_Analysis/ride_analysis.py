import numpy as np
import pandas as pd
from scipy import signal

CHANNELS = {
    "heave_proxy_mm": ("Mean axle ride height (heave proxy)", "mm"),
    "roll_deg": ("Body roll angle", "deg"),
    "pitch_deg": ("Body pitch angle", "deg"),
    "vertical_accel_ms2": ("Vertical acceleration", "m/s²"),
    "roll_rate_deg_s": ("Roll rate", "deg/s"),
    "pitch_rate_deg_s": ("Pitch rate", "deg/s"),
    "ride_height_front_mm": ("Front ride height", "mm"),
    "ride_height_rear_mm": ("Rear ride height", "mm"),
    **{f"susp_{c}_mm": (f"{c.upper()} suspension travel", "mm") for c in ("fl","fr","rl","rr")},
    **{f"load_{c}_N": (f"{c.upper()} vertical wheel load", "N") for c in ("fl","fr","rl","rr")},
    "total_wheel_load_N": ("Total vertical wheel load", "N"),
}

def quality(df):
    t = df["time_s"].to_numpy(dtype=float)
    if len(t) < 20 or not np.isfinite(t).all() or np.any(np.diff(t) <= 0):
        raise ValueError("time_s must be finite, strictly increasing, and contain at least 20 samples.")
    dt = np.diff(t)
    return {"samples":len(t),"duration_s":t[-1]-t[0],"median_fs_hz":1/np.median(dt),
            "max_gap_s":dt.max(),"jitter_p95_pct":100*np.percentile(np.abs(dt/np.median(dt)-1),95)}

def progress(df):
    if "distance_m" in df:
        d = df["distance_m"].to_numpy(dtype=float)
        if np.isfinite(d).all() and np.all(np.diff(d) >= 0) and d[-1] > d[0]:
            return 100*(d-d[0])/(d[-1]-d[0]), "distance"
    if {"pos_x_m","pos_z_m"}.issubset(df):
        xy = df[["pos_x_m","pos_z_m"]].to_numpy(dtype=float)
        if np.isfinite(xy).all():
            d = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
            if d[-1]>0:
                return 100*d/d[-1], "distance"
    t = df["time_s"].to_numpy(dtype=float)
    return 100*(t-t[0])/(t[-1]-t[0]), "elapsed time"

def select_range(df, limits):
    p, mode = progress(df)
    part = df.loc[(p>=limits[0]) & (p<=limits[1])].copy()
    part["progress_pct"] = p[(p>=limits[0]) & (p<=limits[1])]
    return part.reset_index(drop=True)

def uniform(df, channels, fs):
    q = quality(df)
    if q["max_gap_s"] > 3 * (1/q["median_fs_hz"]):
        raise ValueError("A timestamp gap exceeds three median intervals; choose a continuous region or repair the source.")
    if fs > q["median_fs_hz"] * 1.001:
        raise ValueError("Analysis rate exceeds measured median rate.")
    t = df.time_s.to_numpy(dtype=float)
    n = int(np.floor((t[-1]-t[0])*fs)) + 1
    tu = t[0] + np.arange(n) / fs
    out = {"time_s":tu}
    # Native timestamps are close to uniform; interpolate to a common rate near the native rate.
    for c in channels:
        x = df[c].to_numpy(dtype=float)
        if not np.isfinite(x).all():
            raise ValueError(f"Non-finite values in {c}. Clean the source first.")
        out[c] = np.interp(tu,t,x)
    return pd.DataFrame(out)

def welch_psd(x, fs, segment_s=4, overlap=0.5, window="hann", detrend="constant"):
    n = int(round(segment_s * fs))
    if n < 16 or n > len(x):
        raise ValueError("Select a shorter PSD segment or a longer analysis region.")
    noverlap = int(round(n * overlap))
    f,p = signal.welch(np.asarray(x), fs=fs, window=window, nperseg=n,
                       noverlap=noverlap, detrend=detrend, scaling="density", average="mean")
    return f,p,1+(len(x)-n)//(n-noverlap)

def band_metrics(f,p,band):
    lo,hi=band
    if lo<0 or hi>f[-1]+1e-9 or hi<=lo:
        raise ValueError("Frequency band is outside the usable spectrum.")
    mask=(f>lo)&(f<hi)
    fb=np.r_[lo,f[mask],hi]
    pb=np.interp(fb,f,p)
    rms=np.sqrt(max(0,np.trapezoid(pb,fb)))
    return float(rms),float(fb[np.argmax(pb)])

def band_rms_trace(x, fs, band, window_s):
    lo,hi=band
    if not 0<lo<hi<fs/2:
        raise ValueError("Bandpass limits must be within (0, Nyquist).")
    sos=signal.butter(4,[lo,hi],btype="bandpass",fs=fs,output="sos")
    y=signal.sosfiltfilt(sos,np.asarray(x)-np.mean(x))
    n=max(2,int(round(window_s*fs)))
    if n>=len(y):
        raise ValueError("RMS window is longer than the selected region.")
    result=np.sqrt(np.maximum(0,np.convolve(y*y,np.ones(n)/n,mode="same")))
    # Exclude moving-window and filter boundary transients.
    edge=max(n//2,int(np.ceil(2*fs/lo)))
    if 2*edge>=len(y):
        raise ValueError("Region is too short for the requested low-frequency band.")
    result[:edge]=np.nan
    result[-edge:]=np.nan
    return result
