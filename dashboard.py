import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ============================================================
# CONFIG
# ============================================================
st.set_page_config(page_title="OpenBiomechanics Efficiency Report Card", layout="wide")

DATA_PATH = "pitcher_full_profile.csv"

SEGMENT_COLS = [
    "rear_hip_transfer_pkh_fp_pct",
    "rear_knee_transfer_pkh_fp_pct",
    "lead_hip_transfer_fp_br_pct",
    "lead_knee_transfer_fp_br_pct",
    "pelvis_lumbar_transfer_fp_br_pct",
    "thorax_distal_transfer_fp_br_pct",
    "shoulder_transfer_fp_br_pct",
    "elbow_transfer_fp_br_pct",
]

# Friendlier labels for chart display
SEGMENT_LABELS = {
    "rear_hip_transfer_pkh_fp_pct": "Rear Hip",
    "rear_knee_transfer_pkh_fp_pct": "Rear Knee",
    "lead_hip_transfer_fp_br_pct": "Lead Hip",
    "lead_knee_transfer_fp_br_pct": "Lead Knee",
    "pelvis_lumbar_transfer_fp_br_pct": "Pelvis-Lumbar",
    "thorax_distal_transfer_fp_br_pct": "Thorax-Distal",
    "shoulder_transfer_fp_br_pct": "Shoulder",
    "elbow_transfer_fp_br_pct": "Elbow",
}


# ============================================================
# LOAD DATA
# ============================================================
@st.cache_data
def load_data():
    df = pd.read_csv(DATA_PATH)
    # Score A rank, 1 = most efficient (lowest/most negative residual)
    df["score_A_rank"] = df["score_A_residual"].rank(ascending=True, method="min").astype(int)
    return df


df = load_data()

# ============================================================
# SIDEBAR — pitcher selector
# ============================================================
st.sidebar.title("Select a Pitcher")
pitcher_ids_sorted = sorted(df["user"].tolist())
pitcher_labels = {uid: f"Pitcher {i + 1}" for i, uid in enumerate(pitcher_ids_sorted)}
selected_user = st.sidebar.selectbox(
    "Pitcher", pitcher_ids_sorted, format_func=lambda uid: pitcher_labels[uid]
)

pitcher = df[df["user"] == selected_user].iloc[0]

# ============================================================
# MAIN — header / Score A headline
# ============================================================
st.title("OpenBiomechanics Efficiency Report Card")
st.caption("Score A = elbow stress relative to what's expected for this pitcher's velocity. "
           "Score B = where along the kinetic chain energy transfer is strong or leaking.")

col1, col2, col3 = st.columns(3)
col1.metric("Mean Pitch Speed (mph)", f"{pitcher['pitch_speed_mph']:.1f}")
col2.metric("Elbow Varus Moment (Nm)", f"{pitcher['elbow_varus_moment']:.1f}")

residual = pitcher["score_A_residual"]
label = "Efficient" if residual < 0 else "Inefficient"
color = "#2ca02c" if residual < 0 else "#d62728"
col3.markdown(
    f"""
    <div style="font-size:0.875rem; color:rgba(33,33,33,0.6);">Score A (Residual)</div>
    <div style="font-size:2.25rem; font-weight:600; line-height:1.2; color:{color};">
        {residual:.1f} Nm
    </div>
    <div style="font-size:0.875rem; color:{color};">{label}</div>
    """,
    unsafe_allow_html=True,
)

st.metric("Score A Rank", f"{int(pitcher['score_A_rank'])} out of {len(df)}")
st.caption(f"Based on {int(pitcher['n_pitches'])} pitches.")

st.divider()

# ============================================================
# RADAR CHART — Score B segment breakdown
# ============================================================
st.subheader("Kinetic Chain Transfer Profile (Score B)")

values = [pitcher[col] for col in SEGMENT_COLS]
labels = [SEGMENT_LABELS[col] for col in SEGMENT_COLS]

# close the loop for the radar chart
values_closed = values + [values[0]]
labels_closed = labels + [labels[0]]

fig = go.Figure()
fig.add_trace(go.Scatterpolar(
    r=values_closed,
    theta=labels_closed,
    fill='toself',
    fillcolor='rgba(255, 163, 0, 0.35)',
    line=dict(color='#FFA300'),
    name=pitcher_labels[selected_user],
    hovertemplate='Percentile: %{r}<br>%{theta}<extra></extra>',
))
fig.update_layout(
    polar=dict(
        bgcolor='#FFFFFF',
        radialaxis=dict(
            visible=True,
            range=[0, 100],
            tickfont=dict(color='#212121'),
            gridcolor='#AB8C52',
        ),
        angularaxis=dict(
            tickfont=dict(color='#212121'),
            gridcolor='#AB8C52',
        ),
    ),
    paper_bgcolor='rgba(0,0,0,0)',
    showlegend=False,
    height=500,
)
st.plotly_chart(fig, use_container_width=True)

transfer_rank = int(df["composite_transfer_zscore"].rank(ascending=False, method="min")[df["user"] == selected_user].iloc[0])
st.metric("Composite Transfer Rank", f"{transfer_rank} out of {len(df)}")
st.caption("Average of the 8 segment z-scores.")

st.divider()

# ============================================================
# QUADRANT CHART — how Score A and Score B relate
# ============================================================
st.subheader("Descriptive View of Scores")
st.caption(
    "Every pitcher plotted by Composite Transfer Score (x-axis) against Score A residual (y-axis), "
    "split at the 50th percentile for transfer, 0 Nm for the residual. "
    "This is a descriptive view: no correlation, regression, or combined "
    "score is being computed between Score A and Score B."
)

other_pitchers = df[df["user"] != selected_user]
y_min, y_max = df["score_A_residual"].min(), df["score_A_residual"].max()
y_pad = (y_max - y_min) * 0.08

quad_fig = go.Figure()

# quadrant heat map: red = needs the most attention, green = ideal profile,
# amber = mixed (one dimension is fine, the other isn't)
quad_fig.add_shape(type="rect", x0=0, x1=50, y0=0, y1=y_max + y_pad,
                    fillcolor="rgba(214,39,40,0.15)", line=dict(width=0), layer="below")
quad_fig.add_shape(type="rect", x0=50, x1=100, y0=0, y1=y_max + y_pad,
                    fillcolor="rgba(255,193,7,0.20)", line=dict(width=0), layer="below")
quad_fig.add_shape(type="rect", x0=0, x1=50, y0=y_min - y_pad, y1=0,
                    fillcolor="rgba(255,193,7,0.20)", line=dict(width=0), layer="below")
quad_fig.add_shape(type="rect", x0=50, x1=100, y0=y_min - y_pad, y1=0,
                    fillcolor="rgba(44,160,44,0.18)", line=dict(width=0), layer="below")

quad_fig.add_trace(go.Scatter(
    x=other_pitchers["composite_transfer_score"],
    y=other_pitchers["score_A_residual"],
    mode="markers",
    marker=dict(color="#AB8C52", size=8, opacity=0.6),
    name="Other pitchers",
    text=other_pitchers["user"].map(pitcher_labels),
    hovertemplate="%{text}<br>Transfer: %{x:.0f}th pct<br>Score A: %{y:.1f} Nm<extra></extra>",
))
quad_fig.add_trace(go.Scatter(
    x=[pitcher["composite_transfer_score"]],
    y=[pitcher["score_A_residual"]],
    mode="markers",
    marker=dict(color="#FFA300", size=16, line=dict(color="#212121", width=1.5), symbol="star"),
    name=pitcher_labels[selected_user],
    text=[pitcher_labels[selected_user]],
    hovertemplate="%{text}<br>Transfer: %{x:.0f}th pct<br>Score A: %{y:.1f} Nm<extra></extra>",
))

quad_fig.add_vline(x=50, line_dash="dash", line_color="#806430")
quad_fig.add_hline(y=0, line_dash="dash", line_color="#806430")

quad_label_style = dict(showarrow=False, font=dict(color="#212121", size=11), align="center")
quad_fig.add_annotation(x=25, y=0.95, xref="x", yref="paper",
                         text="Low transfer + inefficient<br>needs the most attention", **quad_label_style)
quad_fig.add_annotation(x=75, y=0.95, xref="x", yref="paper",
                         text="High transfer + inefficient<br>chain isn't the problem", **quad_label_style)
quad_fig.add_annotation(x=25, y=0.05, xref="x", yref="paper",
                         text="Low transfer + efficient<br>getting away with it (watch fatigue)", **quad_label_style)
quad_fig.add_annotation(x=75, y=0.05, xref="x", yref="paper",
                         text="High transfer + efficient<br>the ideal profile", **quad_label_style)

quad_fig.update_layout(
    xaxis=dict(title="Composite Transfer Score (percentile)", range=[0, 100],
               gridcolor="#E8D4AE", zeroline=False, color="#212121"),
    yaxis=dict(title="Score A Residual (Nm)", range=[y_min - y_pad, y_max + y_pad],
               gridcolor="#E8D4AE", zeroline=False, color="#212121"),
    plot_bgcolor="#FFFFFF",
    paper_bgcolor="rgba(0,0,0,0)",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    height=550,
    margin=dict(t=60),
)
st.plotly_chart(quad_fig, use_container_width=True)

st.markdown(
    "- **High transfer + efficient** — clean mover, chain works, low stress. The ideal profile.\n"
    "- **Low transfer + efficient** — getting away with it despite a leaky chain. Worth watching.\n"
    "- **High transfer + inefficient** — good chain mechanics, but still generating excess elbow "
    "stress. The chain isn't the problem, something else is.\n"
    "- **Low transfer + inefficient** — leaky chain and high stress. The pitcher who needs the "
    "most attention."
)

st.divider()

with st.expander("View full data table"):
    df_display = df.copy()
    df_display.insert(0, "Pitcher", df_display["user"].map(pitcher_labels))
    st.dataframe(df_display)
