from pathlib import Path
import argparse
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://huggingface.co/datasets/Nasim435/spa-francorchamps-lap-data/resolve/main/telemetry.parquet"

def prepare(source):
    raw = pd.read_parquet(source)
    t = raw["timestamp"].to_numpy() - raw["timestamp"].iloc[0]
    xy = raw[["pos_x", "pos_z"]].to_numpy()
    if not np.all(np.diff(t) > 0):
        raise ValueError("Source timestamps must be strictly increasing.")

    # A repeatable geometric gate replaces the unused lap-progress channel.
    i = np.argmin(np.abs(t - 30.0))
    centre = xy[i]
    forward = xy[i + 15] - xy[i - 15]
    forward /= np.linalg.norm(forward)
    normal = np.array([-forward[1], forward[0]])
    along = (xy - centre) @ forward
    across = (xy - centre) @ normal
    gates = np.where((along[:-1] < 0) & (along[1:] >= 0) &
                     (np.abs(across[1:]) < 25))[0] + 1
    if len(gates) < 3 or np.any(np.diff(t[gates]) < 90):
        raise ValueError("Unexpected geometric gate crossings.")

    out = ROOT / "01_Inputs" / "Reference"
    out.mkdir(parents=True, exist_ok=True)
    metadata = []
    for lap, (a, b) in enumerate(zip(gates[:-1], gates[1:]), 1):
        r = raw.iloc[a:b+1]
        dist = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(xy[a:b+1], axis=0), axis=1))]
        d = pd.DataFrame({
            "time_s": t[a:b+1] - t[a],
            "distance_m": dist,
            "pos_x_m": r["pos_x"].to_numpy(),
            "pos_z_m": r["pos_z"].to_numpy(),
            "speed_kmh": r["speed_kmh"].to_numpy(),
            "vertical_accel_ms2": 9.80665 * r["g_vert"].to_numpy(),
            "roll_deg": np.rad2deg(r["roll"].to_numpy()),
            "pitch_deg": np.rad2deg(r["pitch"].to_numpy()),
            "roll_rate_deg_s": np.rad2deg(r["roll_rate"].to_numpy()),
            "pitch_rate_deg_s": np.rad2deg(r["pitch_rate"].to_numpy()),
            "ride_height_front_mm": 1000 * r["ride_height_f"].to_numpy(),
            "ride_height_rear_mm": 1000 * r["ride_height_r"].to_numpy(),
        })
        d["heave_proxy_mm"] = (d["ride_height_front_mm"] + d["ride_height_rear_mm"]) / 2
        for corner in ("fl", "fr", "rl", "rr"):
            d[f"susp_{corner}_mm"] = 1000 * r[f"susp_{corner}"].to_numpy()
            d[f"load_{corner}_N"] = r[f"load_{corner}"].to_numpy()
        d["total_wheel_load_N"] = d[[f"load_{c}_N" for c in ("fl","fr","rl","rr")]].sum(axis=1)
        name = f"Spa_Lap_{lap:02d}"
        d.to_parquet(out / f"{name}.parquet", index=False)
        metadata.append({"lap":name,"samples":len(d),"duration_s":d.time_s.iloc[-1],
                         "distance_m":dist[-1],"gate_start_row":int(a),"gate_end_row":int(b),
                         "median_sample_hz":1/np.median(np.diff(d.time_s)),
                         "max_gap_s":np.max(np.diff(d.time_s))})
    pd.DataFrame(metadata).to_csv(out / "Lap_Metadata.csv", index=False)
    print(pd.DataFrame(metadata).to_string(index=False))
    print("Gate centre:", centre, "forward:", forward)
    return metadata

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="Downloaded source telemetry.parquet")
    prepare(parser.parse_args().source)
