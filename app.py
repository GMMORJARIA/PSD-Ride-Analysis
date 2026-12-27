from pathlib import Path
import sys
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "02_Analysis"))
from ride_analysis import CHANNELS, quality, progress, select_range, uniform, welch_psd, band_metrics, band_rms_trace

st.set_page_config(page_title="PSD Ride Analysis", layout="wide", initial_sidebar_state="expanded")
COLOURS = ["#922b39", "#147e89"]
DASHES = ["solid", "dash"]

@st.cache_data
def read_lap(path):
    return pd.read_parquet(path)

def uploaded_lap(file):
    return pd.read_parquet(file) if file.name.lower().endswith(".parquet") else pd.read_csv(file)

def line_figure(x, y, labels, xlabel, ylabel, log=False):
    fig = go.Figure()
    for i in range(2):
        v = np.where(np.asarray(y[i]) > 0, y[i], np.nan) if log else y[i]
        fig.add_trace(go.Scatter(x=x[i], y=v, name=labels[i], mode="lines",
                                 line=dict(color=COLOURS[i], width=2, dash=DASHES[i]),
                                 hovertemplate="%{x:.2f}<br>%{y:.4g}<extra>%{fullData.name}</extra>"))
    fig.update_layout(template="plotly_white", height=340, margin=dict(l=15,r=15,t=48,b=12),
                      legend=dict(orientation="h", y=1.01, yanchor="bottom", x=0), xaxis_title=xlabel,
                      yaxis_title=ylabel, yaxis_type="log" if log else "linear")
    return fig

st.title("PSD Ride Analysis")
st.caption("Compare ride response, quantify vibration and locate high-energy regions.")
prefs = st.session_state.setdefault("analysis_preferences", {})
def prior(key, default):
    return prefs.get(key,default)

def remember(*keys):
    for key in keys:
        if key in st.session_state:
            prefs[key] = st.session_state[key]

view = st.segmented_control("Analysis workspace", ["Frequency Response", "Track Vibration"],
                            default="Frequency Response", key="workspace", width="stretch") or "Frequency Response"
is_psd = view == "Frequency Response"
st.divider()
st.subheader("Lap comparison")
source_col, ref_col, comp_col = st.columns([1.15,1,1])
with source_col:
    source = st.radio("Data source", ["Spa reference laps", "Upload two datasets"])
if source == "Spa reference laps":
    paths = sorted((ROOT / "01_Inputs" / "Reference").glob("Spa_Lap_*.parquet"))
    with ref_col:
        a = st.selectbox("A · Reference lap", paths, index=1, format_func=lambda p:p.stem.replace("_"," "))
    with comp_col:
        b = st.selectbox("B · Comparison lap", paths, index=2, format_func=lambda p:p.stem.replace("_"," "))
    frames = [read_lap(a), read_lap(b)]
    labels = [f"A · {a.stem.replace('_',' ')}", f"B · {b.stem.replace('_',' ')}"]
    if a == b:
        st.warning("Both selections are the same lap. Use this to check repeatability, or select a different comparison.")
else:
    with ref_col:
        fa = st.file_uploader("A · Reference data", type=["csv","parquet"], key="a")
    with comp_col:
        fb = st.file_uploader("B · Comparison data", type=["csv","parquet"], key="b")
    st.caption("Required: time_s and one common supported ride channel. See Data_Source.md.")
    if not fa or not fb:
        st.info("Upload two files to start.")
        st.stop()
    try:
        frames = [uploaded_lap(fa), uploaded_lap(fb)]
    except Exception as exc:
        st.error(str(exc)); st.stop()

    labels = [f"A · {fa.name}", f"B · {fb.name}"]
try:
    q = [quality(d) for d in frames]
    modes = [progress(d)[1] for d in frames]
except (ValueError, KeyError, TypeError) as exc:
    st.error(str(exc)); st.stop()
if modes[0] != modes[1]:
    st.error("Both files must use the same progress basis (distance or elapsed time)."); st.stop()
common = [c for c in CHANNELS if all(c in d for d in frames)]
if not common:
    st.error("No common supported ride channels."); st.stop()
fs = min(v["median_fs_hz"] for v in q)
if max(v["median_fs_hz"] for v in q) > 1.05 * fs:
    st.error("Sampling rates differ by more than 5%. Anti-alias and resample the faster input before importing."); st.stop()

with st.sidebar:
    st.header("Analysis settings")
    region = st.slider(f"Lap region (% {modes[0]})", 0, 100, (0,100))
    usable = round(min(fs/2 * 0.8, 25), 2)
    if usable <= .5:
        st.error("Sampling frequency too low for this analysis."); st.stop()
    band = st.slider("Analysis band (Hz)", .1, usable, (min(1.,usable/2),min(15.,usable)), .1)
    if is_psd:
        max_freq = st.slider("Display up to (Hz)", .1, usable, min(25.,usable), .1)
        log = st.checkbox("Logarithmic PSD axis", value=prior("psd_log",False), key="psd_log")
        with st.expander("Welch PSD settings"):
            segment = st.selectbox("Window duration (s)", [1,2,4,8,16], index=[1,2,4,8,16].index(prior("psd_duration",4)), key="psd_duration")
            window = st.selectbox("Window", ["hann","hamming","blackman"], index=["hann","hamming","blackman"].index(prior("psd_window","hann")), format_func=str.title, key="psd_window")
            overlap = st.slider("Overlap (%)", 0, 75, prior("psd_overlap",50), 5, key="psd_overlap") / 100
            detrend = st.selectbox("Detrend", ["constant","linear"], index=["constant","linear"].index(prior("psd_detrend","constant")), format_func=lambda x: {"constant":"Remove mean","linear":"Remove linear trend"}[x], key="psd_detrend")
        with st.expander("Frequency-region guides", expanded=True):
            show_guides = st.checkbox("Show bounce / wheel-hop guides", value=prior("show_guides",True), key="show_guides")
            guides = []
            if show_guides and usable >= 4:
                bounce = st.slider("Body bounce investigation band (Hz)", .1, usable, (1.,4.), .1)
                guides.append(("Bounce guide", bounce, "#668aa4"))
            if show_guides and usable >= 9:
                hop = st.slider("Wheel-hop investigation band (Hz)", .1, usable, (8.,min(22.,usable)), .1)
                guides.append(("Wheel-hop guide", hop, "#b59251"))
            st.caption("Editable search regions only; these are not measured Corvette mode frequencies.")

        remember("psd_log","psd_duration","psd_window","psd_overlap","psd_detrend","show_guides")
    else:
        rms_window = st.slider("Moving RMS window (s)",1,8,prior("track_window",2),key="track_window")
        remember("track_window")
    with st.expander("Input quality checks", expanded=False):
        st.caption("Timestamp and sampling diagnostics for the selected datasets. Gaps and invalid channels are checked during analysis.")
        quality_table = pd.DataFrame(q,index=["A","B"]).rename(columns={
            "samples":"Samples","duration_s":"Duration [s]","median_fs_hz":"Native rate [Hz]",
            "max_gap_s":"Max gap [s]","jitter_p95_pct":"Timing jitter P95 [%]"})
        st.dataframe(quality_table.T.round(4),width="stretch")
        st.download_button("Export input diagnostics",quality_table.to_csv(),"PSD_Data_Quality.csv","text/csv")

if source == "Spa reference laps":
    st.caption("Assetto Corsa · Corvette C7.R · Spa-Francorchamps · Simulator telemetry from one session; not verified setup changes.")
else:
    st.caption("Uploaded telemetry · Compare like-for-like channels, units, track and acquisition conditions.")
cols = st.columns(4)
cols[0].metric("Reference duration", f"{q[0]['duration_s']:.2f} s")
cols[1].metric("Comparison duration", f"{q[1]['duration_s']:.2f} s")
cols[2].metric("Common sample rate", f"{fs:.2f} Hz")
if is_psd:
    cols[3].metric("Frequency resolution", f"{fs/round(segment*fs):.2f} Hz")
else:
    cols[3].metric("Analysis band", f"{band[0]:g}–{band[1]:g} Hz")
st.divider()
parts = [select_range(d,region) for d in frames]
if is_psd:
    st.subheader("Ride channels")
    groups = {
        "Chassis motion": ["heave_proxy_mm","roll_deg","pitch_deg","vertical_accel_ms2"],
        "Suspension travel": [f"susp_{c}_mm" for c in ("fl","fr","rl","rr")],
        "Wheel loads": [f"load_{c}_N" for c in ("fl","fr","rl","rr")] + ["total_wheel_load_N"],
        "Ride height & rates": ["ride_height_front_mm","ride_height_rear_mm","roll_rate_deg_s","pitch_rate_deg_s"],
    }
    available = {name:[c for c in cols if c in common] for name,cols in groups.items()}
    available = {name:cols for name,cols in available.items() if cols}
    group_options = [*available, "Custom"]
    group_default = prior("channel_group",group_options[0])
    if group_default not in group_options:
        group_default = group_options[0]
    preset = st.radio("Channel group", group_options, index=group_options.index(group_default), horizontal=True, label_visibility="collapsed", key="channel_group")
    remember("channel_group")
    if preset == "Custom":
        channels = st.multiselect("Choose channels", common, default=[c for c in prior("custom_channels",common[:min(4,len(common))]) if c in common],
                                  format_func=lambda c: CHANNELS[c][0], key="custom_channels")
        remember("custom_channels")
    else:
        channels = available[preset]
    if not channels:
        st.info("Select at least one ride channel."); st.stop()
    st.markdown(f":red[**A — {labels[0][4:]}**] · solid maroon &nbsp; | &nbsp; :blue[**B — {labels[1][4:]}**] · dashed teal")
    st.caption("Each plot overlays the same ride channel from both laps. The second trace is the comparison, not a second sensor.")

    try:
        u = [uniform(d, channels+["progress_pct"], fs) for d in parts]
        spectra = {}
        rows = []
        for c in channels:
            results = [welch_psd(d[c],fs,segment,overlap,window,detrend) for d in u]
            metrics = [band_metrics(f,p,band) for f,p,_ in results]
            (ra,pa),(rb,pb) = metrics
            spectra[c] = results
            rows.append({"Channel":CHANNELS[c][0],"Unit":CHANNELS[c][1],"A RMS":ra,"B RMS":rb,
                         "Change B vs A (%)":100*(rb/ra-1) if ra>0 else np.nan,
                         "A peak (Hz)":pa,"B peak (Hz)":pb})
    except (ValueError, KeyError, TypeError) as exc:
        st.error(str(exc)); st.stop()

    st.subheader("Power spectral density")
    n = len(channels)
    layout = st.columns(2 if n>=2 else 1)
    for i,c in enumerate(channels):
        r = spectra[c]
        with layout[i%len(layout)]:
            st.markdown(f"**{CHANNELS[c][0]}**")
            fig = line_figure([v[0] for v in r],[v[1] for v in r],labels,
                              "Frequency [Hz]",f"{CHANNELS[c][1]}²/Hz",log)
            fig.update_xaxes(range=[0,max_freq])
            for name,limits,color in guides:
                if limits[0] < max_freq:
                    fig.add_vrect(x0=limits[0],x1=min(limits[1],max_freq),fillcolor=color,opacity=.15,line_width=0,
                                  layer="below",annotation_text=name,annotation_position="top left",
                                  annotation_font_size=10,annotation_font_color="#364656")
            fig.update_layout(margin=dict(l=15,r=15,t=48,b=12))
            st.plotly_chart(fig, width="stretch", key=f"psd_{c}")
    st.caption(f"Welch averages: A = {spectra[channels[0]][0][2]}, B = {spectra[channels[0]][1][2]} windows. Shaded guides are exploratory search bands, not identified modal frequencies.")
    if guides:
        with st.expander("Bounce and wheel-hop band comparison", expanded=True):
            st.caption("Compare energy and strongest frequency within each guide. A maximum at the boundary or a response peak alone does not establish a natural mode.")
            mode_rows = []
            for c,r in spectra.items():
                for name,limits,_ in guides:
                    if limits[1] > min(v[0][-1] for v in r):
                        continue
                    (ra,pa),(rb,pb) = [band_metrics(f,p,limits) for f,p,_ in r]
                    mode_rows.append({"Channel":CHANNELS[c][0],"Guide":name,"Band [Hz]":f"{limits[0]:g}–{limits[1]:g}",
                                      "Unit":CHANNELS[c][1],"A RMS":ra,"B RMS":rb,
                                      "Change [%]":100*(rb/ra-1) if ra>0 else np.nan,
                                      "A strongest [Hz]":pa,"B strongest [Hz]":pb})
            mode_summary = pd.DataFrame(mode_rows)
            st.dataframe(mode_summary.round(3),hide_index=True,width="stretch")
            st.download_button("Export frequency-region comparison",mode_summary.to_csv(index=False),"PSD_Mode_Guides.csv","text/csv")
            st.caption("Guide rationale: low-frequency sprung-mass motion and higher-frequency unsprung-mass motion; racing-car frequencies may be substantially higher than passenger-car values. [Vehicle dynamics course reference](https://publications.lib.chalmers.se/records/fulltext/225751/local_225751.pdf).")
    st.subheader(f"Band comparison · {band[0]:.1f}–{band[1]:.1f} Hz")
    summary = pd.DataFrame(rows)
    st.dataframe(summary.round(3), hide_index=True, width="stretch")
    st.download_button("Export PSD summary CSV", summary.to_csv(index=False), "PSD_Summary.csv", "text/csv")
    long = []
    for c,r in spectra.items():
        for i,(f,p,_) in enumerate(r):
            long.append(pd.DataFrame({"lap":labels[i],"channel":c,"frequency_hz":f,"PSD":p,"unit":CHANNELS[c][1]+"²/Hz"}))
    st.download_button("Export spectra CSV",pd.concat(long).to_csv(index=False),"PSD_Spectra.csv","text/csv")
else:
    st.subheader("Locate elevated vibration")
    st.caption("Compare A and B along the selected lap region. Circuit maps, where position is available, share a common RMS colour scale.")
    track_default = prior("track_channel","vertical_accel_ms2")
    c = st.selectbox("Location channel",common,index=common.index(track_default) if track_default in common else 0,format_func=lambda c:CHANNELS[c][0],key="track_channel")
    remember("track_channel")
    try:
        track_u = [uniform(d,[c,"progress_pct"],fs) for d in parts]
        traces = [band_rms_trace(d[c],fs,band,rms_window) for d in track_u]
        fig = line_figure([d.progress_pct for d in track_u],traces,labels,
                          f"Lap {modes[0]} [%]",f"Band-limited RMS [{CHANNELS[c][1]}]")
        fig.update_layout(height=380)
        st.plotly_chart(fig,width="stretch",key="track_trace")
        peaks = st.columns(2)
        for i,trace in enumerate(traces):
            k = np.nanargmax(trace)
            peaks[i].metric(f"{labels[i]} · highest RMS",f"{trace[k]:.3g} {CHANNELS[c][1]}",
                            f"at {track_u[i].progress_pct.iloc[k]:.1f}%")
        if all({"pos_x_m","pos_z_m"}.issubset(d) for d in parts):
            xy = [uniform(d,["pos_x_m","pos_z_m"],fs) for d in parts]
            vmax = max(np.nanmax(v) for v in traces)
            mapfig = make_subplots(rows=1,cols=2,subplot_titles=labels)
            for i in range(2):
                good = np.isfinite(traces[i])
                mapfig.add_trace(go.Scattergl(x=xy[i].pos_x_m[good],y=xy[i].pos_z_m[good],mode="markers",
                                             marker=dict(size=4,color=traces[i][good],coloraxis="coloraxis"),
                                             customdata=np.column_stack([track_u[i].progress_pct[good], traces[i][good]]),
                                             hovertemplate="Lap %{customdata[0]:.1f}%<br>RMS %{customdata[1]:.3g}<extra></extra>",
                                             showlegend=False),row=1,col=i+1)
            mapfig.update_layout(template="plotly_white",height=460,margin=dict(l=15,r=15,t=40,b=15),
                                 coloraxis=dict(colorscale="Viridis",cmin=0,cmax=max(vmax,1e-12),colorbar=dict(title=f"RMS [{CHANNELS[c][1]}]")))
            xmin = min(d.pos_x_m.min() for d in xy); xmax = max(d.pos_x_m.max() for d in xy)
            ymin = min(d.pos_z_m.min() for d in xy); ymax = max(d.pos_z_m.max() for d in xy)
            xpad = max(1,(xmax-xmin)*.04); ypad = max(1,(ymax-ymin)*.04)
            for i in range(2):
                mapfig.update_xaxes(range=[xmin-xpad,xmax+xpad],showgrid=False,showticklabels=False,row=1,col=i+1)
                mapfig.update_yaxes(range=[ymin-ypad,ymax+ypad],scaleanchor="x" if i==0 else "x2",scaleratio=1,
                                    showgrid=False,showticklabels=False,row=1,col=i+1)
            st.plotly_chart(mapfig,width="stretch",key="track_map")
        st.caption("Zero-phase bandpass and moving RMS; edge intervals omitted. Distance is normalized per lap, not official timing sectors. High vibration may reflect speed, kerbs, road surface or setup, and is not by itself evidence of poor control.")
        trace_csv = pd.concat([pd.DataFrame({"lap":labels[i],"progress_pct":track_u[i].progress_pct,
                                             "band_rms":traces[i]}) for i in range(2)])
        st.download_button("Export track RMS CSV",trace_csv.to_csv(index=False),"Track_RMS.csv","text/csv")
    except (ValueError, KeyError, TypeError) as exc:
        st.warning(str(exc))
    st.caption("Input diagnostics are available under Analysis settings; source assumptions and channel definitions are documented in Data_Source.md.")
