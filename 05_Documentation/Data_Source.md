# Reference data

Source: Nasim435, *Spa-Francorchamps Lap Data*, Hugging Face.
https://huggingface.co/datasets/Nasim435/spa-francorchamps-lap-data

Original file: telemetry.parquet. Dataset card metadata identifies the licence as MIT. The supplied reference files are transformed subsets of the source; attribution is retained here. The simulator session metadata identifies the car as ks_corvette_c7r and track as spa.

The source has 51,554 rows, 84 channels and irregular timestamps. Although the dataset describes 100 Hz telemetry, measured median sample rates are about 64.26–64.29 Hz for the extracted laps. The recorded lap_progress channel is zero throughout. A geometric gate was therefore defined at the track position closest to session time 30 s, with heading determined from nearby position samples and a 25 m half-width. Crossing it in the forward direction gives five crossings and four complete gate-to-gate laps. The first and last partial segments are excluded. These laps start at this virtual gate, not necessarily the official timing line.

Lap_Metadata.csv includes source row indices, duration, estimated distance and sampling checks. Distance is accumulated horizontal simulator position, normalized independently for each lap; racing lines differ, so comparing percentage distance is approximate. The default laps 02/03 are simply two runs from the same session. There is no evidence that they represent distinct drivers, setup states, real vehicle measurements or official timed laps.

## Canonical import schema

Required: time_s (strictly increasing time in seconds) and at least one common channel from the table below. Optional distance_m (monotonically non-decreasing), pos_x_m and pos_z_m (horizontal position), and speed_kmh. An uploaded file must contain a single continuous run. Columns are case-sensitive. Samples must be finite. Source channels for the reference data are listed with conversions.

| Canonical field | Unit | Source / definition |
|---|---|---|
| time_s | s | timestamp relative to gate |
| distance_m | m | cumulative horizontal position distance |
| pos_x_m, pos_z_m | m | pos_x, pos_z |
| speed_kmh | km/h | speed_kmh |
| vertical_accel_ms2 | m/s² | g_vert × 9.80665 |
| roll_deg, pitch_deg | deg | roll, pitch × 180/π |
| roll_rate_deg_s, pitch_rate_deg_s | deg/s | roll_rate, pitch_rate × 180/π |
| ride_height_front_mm, ride_height_rear_mm | mm | ride_height_f, ride_height_r × 1000 |
| heave_proxy_mm | mm | mean of front and rear ride heights |
| susp_fl_mm, susp_fr_mm, susp_rl_mm, susp_rr_mm | mm | susp_fl, susp_fr, susp_rl, susp_rr × 1000 |
| load_fl_N, load_fr_N, load_rl_N, load_rr_N | N | load_fl, load_fr, load_rl, load_rr |
| total_wheel_load_N | N | sum of four wheel loads |

Conversions interpret the source fields using typical Assetto Corsa shared-memory conventions (angles in radians, distances in metres, acceleration in g, loads in N); they are not independently calibrated or verified against physical sensors. Wheel-load channels are ground-normal wheel loads, not suspension pushrod loads; heave is a ride-height proxy, not measured chassis displacement. Body roll/pitch may include circuit banking and grade.
