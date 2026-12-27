from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ride_analysis import CHANNELS, quality, select_range, uniform, welch_psd, band_metrics, band_rms_trace

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"04_Results"
OUT.mkdir(exist_ok=True)
names = ["Spa_Lap_02","Spa_Lap_03"]
d = [pd.read_parquet(ROOT/"01_Inputs"/"Reference"/f"{n}.parquet") for n in names]
q = [quality(x) for x in d]
fs = min(x["median_fs_hz"] for x in q)
band = (1,15)
colors = ["#922b39","#147e89"]
channels = ["heave_proxy_mm","roll_deg","pitch_deg","vertical_accel_ms2",
            "susp_fl_mm","susp_fr_mm","load_fl_N","load_fr_N"]
u = [uniform(select_range(x,(0,100)),channels+["progress_pct","pos_x_m","pos_z_m"],fs) for x in d]
plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False})
fig,axes = plt.subplots(4,2,figsize=(11,11),layout="constrained")
rows=[]
for ax,c in zip(axes.flat,channels):
    rms=[]; peaks=[]
    for i,x in enumerate(u):
        f,p,_ = welch_psd(x[c],fs)
        r,peak = band_metrics(f,p,band)
        rms.append(r); peaks.append(peak)
        ax.plot(f,p,color=colors[i],label=names[i],lw=1.2)
    rows.append({"Channel":CHANNELS[c][0],"Unit":CHANNELS[c][1],"A_RMS":rms[0],"B_RMS":rms[1],
                 "Change_pct":100*(rms[1]/rms[0]-1),"A_peak_Hz":peaks[0],"B_peak_Hz":peaks[1]})
    ax.set(xlim=(0,20),xlabel="Frequency [Hz]",ylabel=f"PSD [{CHANNELS[c][1]}²/Hz]",title=CHANNELS[c][0])
    ax.grid(alpha=.16); ax.axvspan(*band,color="#922b39",alpha=.05)
axes.flat[0].legend(frameon=False,fontsize=9)
fig.suptitle("Spa-Francorchamps | Ride PSD comparison\nCorvette C7.R • simulator telemetry • 4 s Hann, 50% overlap",fontsize=15)
fig.savefig(OUT/"PSD_01_Comparison.png",dpi=220); plt.close(fig)
c="vertical_accel_ms2"
r=[band_rms_trace(x[c],fs,band,2) for x in u]
fig,axs=plt.subplots(2,2,figsize=(11,7),layout="constrained")
top=axs[0,0]; axs[0,1].remove()
top.remove(); top=fig.add_subplot(2,1,1)
for i,x in enumerate(u):
    top.plot(x.progress_pct,r[i],color=colors[i],lw=1.2,label=names[i])
top.set(xlabel="Normalized lap distance [%]",ylabel="RMS [m/s²]",xlim=(0,100))
top.legend(frameon=False); top.grid(alpha=.2)
vmax=max(np.nanmax(v) for v in r)
for i,ax in enumerate(axs[1]):
    good=np.isfinite(r[i])
    scatter=ax.scatter(u[i].pos_x_m[good],u[i].pos_z_m[good],c=r[i][good],s=3,cmap="viridis",vmin=0,vmax=vmax)
    ax.set_aspect("equal"); ax.set_title(names[i]); ax.axis("off")
fig.colorbar(scatter,ax=list(axs[1]),label="RMS [m/s²]",shrink=.7)
fig.suptitle("Vertical acceleration | 1–15 Hz moving RMS (2 s)",fontsize=15)
fig.savefig(OUT/"PSD_02_Track_RMS.png",dpi=220); plt.close(fig)
pd.DataFrame(rows).to_csv(OUT/"PSD_03_RMS_Summary.csv",index=False)
pd.DataFrame(q,index=names).to_csv(OUT/"PSD_04_Data_Quality.csv",index_label="Lap")
print(pd.DataFrame(rows).round(3).to_string(index=False))
