import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import date

st.set_page_config(
    page_title="HIV Notification Rate – Waiver Impact Analysis",
    page_icon="🏥",
    layout="wide",
)

st.markdown(
    """
<style>
  .main { background: #f5f7fa; }
  .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
  .metric-card {
    background: white; border-radius: 10px; padding: 18px 22px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08); text-align: center;
  }
  .metric-label { font-size: 0.78rem; color: #6b7280; text-transform: uppercase;
                  letter-spacing: 0.05em; margin-bottom: 4px; }
  .metric-value { font-size: 2rem; font-weight: 700; }
  .before-col { color: #534AB7; }
  .after-col  { color: #1D9E75; }
  .delta-pos  { color: #1D9E75; font-size: 0.9rem; }
  .delta-neg  { color: #534AB7; font-size: 0.9rem; }
  .section-header {
    font-size: 1.05rem; font-weight: 700; color: #1e3a5f;
    border-bottom: 2px solid #2563eb; padding-bottom: 6px; margin: 1.4rem 0 0.8rem 0;
  }
  .badge-before {
    display:inline-block; background:#EEEDFE; color:#3C3489;
    border-radius:6px; padding:2px 10px; font-size:0.82rem; font-weight:600;
  }
  .badge-after {
    display:inline-block; background:#E1F5EE; color:#085041;
    border-radius:6px; padding:2px 10px; font-size:0.82rem; font-weight:600;
  }
  .badge-warning {
    display:inline-block; background:#FEF3C7; color:#92400E;
    border-radius:6px; padding:2px 10px; font-size:0.82rem; font-weight:600;
  }
  .incomplete-note {
    background:#FEF3C7; border-left:4px solid #F59E0B; border-radius:6px;
    padding:12px 16px; margin:10px 0; font-size:0.88rem; color:#78350F;
  }
  .toggle-label {
    font-size:0.85rem; font-weight:600; color:#1e3a5f;
  }
</style>
""",
    unsafe_allow_html=True,
)

PROVINCES = ["Mat South", "Bulawayo", "Midlands", "Masvingo", "Manicaland"]
BEFORE_CLR = "#534AB7"
AFTER_CLR = "#1D9E75"
INCOMPLETE_CLR = "#94a3b8"
PROV_CLRS = px.colors.qualitative.Bold

PROVINCE_MAP = {
    "ms Matabeleland South Province": "Mat South",
    "bu Bulawayo Province": "Bulawayo",
    "mi Midlands Province": "Midlands",
    "mv Masvingo Province": "Masvingo",
    "ma Manicaland Province": "Manicaland",
}


def get_complete_quarter_cutoff():
    today = date.today()
    y, m = today.year, today.month
    q = (m - 1) // 3 + 1
    return f"{y-1}Q4" if q == 1 else f"{y}Q{q-1}"


COMPLETE_CUTOFF = get_complete_quarter_cutoff()


@st.cache_data
def load_data(file_bytes):
    df = pd.read_excel(file_bytes)
    df["Event date"] = pd.to_datetime(df["Event date"], errors="coerce")
    df = df.dropna(subset=["Event date"])
    df["Year"] = df["Event date"].dt.year
    df["Quarter"] = df["Event date"].dt.to_period("Q").astype(str)
    df["Province Short"] = df["Province"].map(PROVINCE_MAP)
    df = df[df["Province Short"].notna()]
    df["Period"] = df["Year"].apply(
        lambda y: (
            "Before Waiver (2022-2024)" if y <= 2024 else "After Waiver (2025-2026)"
        )
    )
    df["Complete"] = df["Quarter"] <= COMPLETE_CUTOFF
    return df


# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("## 🏥 HIV Notification Rate – Waiver Impact Analysis")
st.markdown(
    "<span class='badge-before'>Before Waiver: 2022–2024</span> &nbsp;&nbsp;"
    "<span class='badge-after'>After Waiver: 2025–2026</span> &nbsp;&nbsp;"
    "<span class='badge-warning'>⚠ Incomplete quarters excluded from averages</span>",
    unsafe_allow_html=True,
)
st.markdown("---")

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    try:
        st.image(
            "https://www.zim-ttech.org/wp-content/uploads/2020/04/Logo-ZIMTTECH.png",
            width=160,
            use_container_width=False,
        )
    except Exception:
        st.markdown("**Zim-TTECH**")

    st.markdown("### 📂 Data")
    uploaded = st.file_uploader("Upload Excel file (.xlsx)", type=["xlsx", "xls"])
    st.markdown("### 🔽 Filters")

if uploaded is None:
    st.info("👈 Upload your Excel file from the sidebar to get started.")
    st.markdown("""
    **Expected columns:** `Province`, `Event date`, `Already Positive`
    """)
    st.stop()

df = load_data(uploaded)

with st.sidebar:
    sel_provinces = st.multiselect("Provinces", PROVINCES, default=PROVINCES)

    st.markdown("**View mode**")
    view_mode = st.radio(
        "Trend chart display",
        ["Individual lines per province", "Aggregated (combined total)"],
        index=0,
    )

    rate_basis = st.selectbox(
        "Notification count basis",
        ["All visits", "New diagnoses only (Already Positive = NO)"],
    )
    st.markdown("---")
    st.markdown(f"**Last complete quarter:** `{COMPLETE_CUTOFF}`")
    st.markdown("**Waiver cut-off:** 2025 Q1")
    st.caption("Data: Impilo EHR | Zim-TTECH")

if not sel_provinces:
    st.warning("Select at least one province.")
    st.stop()

filtered = df[df["Province Short"].isin(sel_provinces)].copy()
if "New diagnoses" in rate_basis:
    filtered = filtered[filtered["Already Positive"] == "NO"]

# ── Quarterly counts ───────────────────────────────────────────────────────────
qtr_df = (
    filtered.groupby(["Province Short", "Quarter", "Period", "Complete"])
    .size()
    .reset_index(name="Notifications")
)
qtr_df["Q_Sort"] = pd.PeriodIndex(qtr_df["Quarter"], freq="Q")
qtr_df = qtr_df.sort_values("Q_Sort")

# Aggregated quarterly (sum across selected provinces)
agg_qtr = (
    qtr_df.groupby(["Quarter", "Period", "Complete", "Q_Sort"])["Notifications"]
    .sum()
    .reset_index()
).sort_values("Q_Sort")

incomplete_qtrs = sorted(qtr_df[~qtr_df["Complete"]]["Quarter"].unique().tolist())
all_quarters = sorted(qtr_df["Quarter"].unique().tolist())


# ── Average helpers ────────────────────────────────────────────────────────────
def get_avgs(prov):
    b_df = qtr_df[
        (qtr_df["Province Short"] == prov) & qtr_df["Period"].str.startswith("Before")
    ]
    a_comp = qtr_df[
        (qtr_df["Province Short"] == prov)
        & qtr_df["Period"].str.startswith("After")
        & qtr_df["Complete"]
    ]
    a_all = qtr_df[
        (qtr_df["Province Short"] == prov) & qtr_df["Period"].str.startswith("After")
    ]
    return (
        round(b_df["Notifications"].mean(), 1) if not b_df.empty else 0,
        round(a_comp["Notifications"].mean(), 1) if not a_comp.empty else 0,
        round(a_all["Notifications"].mean(), 1) if not a_all.empty else 0,
    )


def get_agg_avgs():
    b_df = agg_qtr[agg_qtr["Period"].str.startswith("Before")]
    a_comp = agg_qtr[agg_qtr["Period"].str.startswith("After") & agg_qtr["Complete"]]
    a_all = agg_qtr[agg_qtr["Period"].str.startswith("After")]
    return (
        round(b_df["Notifications"].mean(), 1) if not b_df.empty else 0,
        round(a_comp["Notifications"].mean(), 1) if not a_comp.empty else 0,
        round(a_all["Notifications"].mean(), 1) if not a_all.empty else 0,
    )


# ── Completeness warning ───────────────────────────────────────────────────────
if incomplete_qtrs:
    st.markdown(
        f"<div class='incomplete-note'>"
        f"<strong>Data completeness notice:</strong> Quarters "
        f"<strong>{', '.join(incomplete_qtrs)}</strong> are incomplete — data was still being "
        f"captured when this file was extracted. They appear as grey markers in the chart but are "
        f"<strong>excluded from all averages</strong>. "
        f"Draw conclusions from complete quarters only (up to <strong>{COMPLETE_CUTOFF}</strong>)."
        f"</div>",
        unsafe_allow_html=True,
    )

# ── KPI cards ──────────────────────────────────────────────────────────────────
st.markdown(
    "<div class='section-header'>📊 Average Quarterly Notifications by Province</div>",
    unsafe_allow_html=True,
)
st.caption(
    "After Waiver = complete quarters only. Grey sub-figure = what the average would be if incomplete quarters were included."
)


def kpi_card(label, b, a, a_all):
    delta = a - b
    pct = (delta / b * 100) if b else 0
    arrow = "▲" if delta >= 0 else "▼"
    d_cls = "delta-pos" if delta >= 0 else "delta-neg"
    return f"""
    <div class='metric-card'>
      <div class='metric-label'>{label}</div>
      <div style='display:flex;justify-content:center;gap:18px;margin:8px 0;'>
        <div><div class='metric-label'>Before</div>
             <div class='metric-value before-col'>{b:,.0f}</div></div>
        <div><div class='metric-label'>After ✓</div>
             <div class='metric-value after-col'>{a:,.0f}</div></div>
      </div>
      <div class='{d_cls}'>{arrow} {abs(delta):,.1f} ({abs(pct):.1f}%)</div>
      <div style='font-size:0.72rem;color:#94a3b8;margin-top:5px;'>incl. incomplete: {a_all:,.1f}</div>
    </div>"""


# Show aggregated card if aggregated mode, else per-province
if view_mode.startswith("Aggregated") and len(sel_provinces) > 1:
    b, a, a_all = get_agg_avgs()
    label = " + ".join(sel_provinces)
    st.markdown(kpi_card(label, b, a, a_all), unsafe_allow_html=True)
else:
    cols = st.columns(len(sel_provinces))
    for i, prov in enumerate(sel_provinces):
        b, a, a_all = get_avgs(prov)
        with cols[i]:
            st.markdown(kpi_card(prov, b, a, a_all), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Trend chart ────────────────────────────────────────────────────────────────
st.markdown(
    "<div class='section-header'>📈 Quarterly Notification Trend</div>",
    unsafe_allow_html=True,
)

agg_label = "Aggregated" if view_mode.startswith("Aggregated") else "Individual"
st.caption(
    f"Mode: **{agg_label}** | "
    "Solid = Before Waiver · Dotted = After Waiver (complete) · Grey = Incomplete quarters · "
    "Dashed flat lines = period averages"
)


def add_waiver_line(fig):
    if "2024Q4" in all_quarters and len(all_quarters) > 1:
        xf = all_quarters.index("2024Q4") / (len(all_quarters) - 1)
        fig.add_shape(
            type="line",
            xref="paper",
            yref="paper",
            x0=xf,
            x1=xf,
            y0=0,
            y1=1,
            line=dict(color="#f59e0b", width=2, dash="dash"),
        )
        fig.add_annotation(
            xref="paper",
            yref="paper",
            x=xf + 0.01,
            y=0.97,
            text="Waiver",
            showarrow=False,
            font=dict(color="#f59e0b", size=12),
            xanchor="left",
        )
    if incomplete_qtrs and incomplete_qtrs[0] in all_quarters and len(all_quarters) > 1:
        ix = all_quarters.index(incomplete_qtrs[0])
        x_start = max((ix - 0.5) / (len(all_quarters) - 1), 0)
        fig.add_shape(
            type="rect",
            xref="paper",
            yref="paper",
            x0=x_start,
            x1=1,
            y0=0,
            y1=1,
            fillcolor="rgba(148,163,184,0.07)",
            line=dict(width=0),
        )
        fig.add_annotation(
            xref="paper",
            yref="paper",
            x=(x_start + 1) / 2,
            y=0.03,
            text="Incomplete data region",
            showarrow=False,
            font=dict(color="#94a3b8", size=11),
        )


def add_avg_line(fig, quarters, avg, color):
    if avg and quarters:
        qs = sorted(quarters)
        fig.add_trace(
            go.Scatter(
                x=[qs[0], qs[-1]],
                y=[avg, avg],
                mode="lines",
                showlegend=False,
                line=dict(color=color, dash="dash", width=1),
                opacity=0.4,
            )
        )


def make_individual_trend(prov_list):
    fig = go.Figure()
    for prov in prov_list:
        pdf = qtr_df[qtr_df["Province Short"] == prov].sort_values("Q_Sort")
        clr = PROV_CLRS[PROVINCES.index(prov) % len(PROV_CLRS)]
        b_df = pdf[pdf["Period"].str.startswith("Before")]
        a_comp = pdf[pdf["Period"].str.startswith("After") & pdf["Complete"]]
        a_inc = pdf[pdf["Period"].str.startswith("After") & ~pdf["Complete"]]

        fig.add_trace(
            go.Scatter(
                x=b_df["Quarter"],
                y=b_df["Notifications"],
                mode="lines+markers",
                name=f"{prov} · Before",
                line=dict(color=clr, dash="solid", width=2.5),
                marker=dict(symbol="circle", size=7),
            )
        )
        if not a_comp.empty:
            fig.add_trace(
                go.Scatter(
                    x=a_comp["Quarter"],
                    y=a_comp["Notifications"],
                    mode="lines+markers",
                    name=f"{prov} · After",
                    line=dict(color=clr, dash="dot", width=2.5),
                    marker=dict(symbol="diamond", size=7),
                )
            )
        if not a_inc.empty:
            if not a_comp.empty:
                fig.add_trace(
                    go.Scatter(
                        x=[a_comp["Quarter"].iloc[-1], a_inc["Quarter"].iloc[0]],
                        y=[
                            a_comp["Notifications"].iloc[-1],
                            a_inc["Notifications"].iloc[0],
                        ],
                        mode="lines",
                        showlegend=False,
                        line=dict(color=INCOMPLETE_CLR, dash="dot", width=1.5),
                    )
                )
            fig.add_trace(
                go.Scatter(
                    x=a_inc["Quarter"],
                    y=a_inc["Notifications"],
                    mode="lines+markers",
                    name=f"{prov} · Incomplete ⚠",
                    line=dict(color=INCOMPLETE_CLR, dash="dot", width=1.5),
                    marker=dict(symbol="x", size=8, color=INCOMPLETE_CLR),
                )
            )
        add_avg_line(
            fig,
            b_df["Quarter"].tolist(),
            b_df["Notifications"].mean() if not b_df.empty else None,
            clr,
        )
        add_avg_line(
            fig,
            a_comp["Quarter"].tolist(),
            a_comp["Notifications"].mean() if not a_comp.empty else None,
            clr,
        )

    add_waiver_line(fig)
    fig.update_layout(
        template="plotly_white",
        title=dict(
            text="Quarterly Notifications — Individual Province Lines",
            font=dict(size=14),
        ),
        xaxis=dict(title="Quarter", tickangle=-35),
        yaxis=dict(title="Notifications"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        height=460,
        hovermode="x unified",
        margin=dict(l=40, r=20, t=70, b=40),
    )
    return fig


def make_aggregated_trend():
    fig = go.Figure()
    b_df = agg_qtr[agg_qtr["Period"].str.startswith("Before")]
    a_comp = agg_qtr[agg_qtr["Period"].str.startswith("After") & agg_qtr["Complete"]]
    a_inc = agg_qtr[agg_qtr["Period"].str.startswith("After") & ~agg_qtr["Complete"]]

    fig.add_trace(
        go.Scatter(
            x=b_df["Quarter"],
            y=b_df["Notifications"],
            mode="lines+markers",
            name="Before Waiver",
            line=dict(color=BEFORE_CLR, dash="solid", width=3),
            marker=dict(symbol="circle", size=8),
            fill="tozeroy",
            fillcolor="rgba(83,74,183,0.07)",
        )
    )
    if not a_comp.empty:
        fig.add_trace(
            go.Scatter(
                x=a_comp["Quarter"],
                y=a_comp["Notifications"],
                mode="lines+markers",
                name="After Waiver (complete)",
                line=dict(color=AFTER_CLR, dash="dot", width=3),
                marker=dict(symbol="diamond", size=8),
                fill="tozeroy",
                fillcolor="rgba(29,158,117,0.07)",
            )
        )
    if not a_inc.empty:
        if not a_comp.empty:
            fig.add_trace(
                go.Scatter(
                    x=[a_comp["Quarter"].iloc[-1], a_inc["Quarter"].iloc[0]],
                    y=[
                        a_comp["Notifications"].iloc[-1],
                        a_inc["Notifications"].iloc[0],
                    ],
                    mode="lines",
                    showlegend=False,
                    line=dict(color=INCOMPLETE_CLR, dash="dot", width=1.5),
                )
            )
        fig.add_trace(
            go.Scatter(
                x=a_inc["Quarter"],
                y=a_inc["Notifications"],
                mode="lines+markers",
                name="Incomplete ⚠",
                line=dict(color=INCOMPLETE_CLR, dash="dot", width=2),
                marker=dict(symbol="x", size=9, color=INCOMPLETE_CLR),
            )
        )

    add_avg_line(
        fig,
        b_df["Quarter"].tolist(),
        b_df["Notifications"].mean() if not b_df.empty else None,
        BEFORE_CLR,
    )
    add_avg_line(
        fig,
        a_comp["Quarter"].tolist(),
        a_comp["Notifications"].mean() if not a_comp.empty else None,
        AFTER_CLR,
    )

    prov_label = (
        " + ".join(sel_provinces)
        if len(sel_provinces) < 4
        else f"{len(sel_provinces)} Provinces Combined"
    )
    add_waiver_line(fig)
    fig.update_layout(
        template="plotly_white",
        title=dict(
            text=f"Quarterly Notifications — Aggregated ({prov_label})",
            font=dict(size=14),
        ),
        xaxis=dict(title="Quarter", tickangle=-35),
        yaxis=dict(title="Total Notifications"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        height=460,
        hovermode="x unified",
        margin=dict(l=40, r=20, t=70, b=40),
    )
    return fig


if view_mode.startswith("Aggregated") and len(sel_provinces) > 1:
    st.plotly_chart(make_aggregated_trend(), use_container_width=True)
    with st.expander("Also show individual province lines"):
        st.plotly_chart(make_individual_trend(sel_provinces), use_container_width=True)
else:
    st.plotly_chart(make_individual_trend(sel_provinces), use_container_width=True)
    if len(sel_provinces) > 1:
        with st.expander("Also show aggregated combined view"):
            st.plotly_chart(make_aggregated_trend(), use_container_width=True)

# ── Bar chart ──────────────────────────────────────────────────────────────────
st.markdown(
    "<div class='section-header'>📊 Average Quarterly Notifications: Before vs After Waiver</div>",
    unsafe_allow_html=True,
)
st.caption("After Waiver uses complete quarters only.")

bar_data = []
for prov in sel_provinces:
    b, a, _ = get_avgs(prov)
    bar_data.append({"Province": prov, "Period": "Before Waiver (2022–2024)", "Avg": b})
    bar_data.append(
        {"Province": prov, "Period": "After Waiver (complete qtrs only)", "Avg": a}
    )
bar_df = pd.DataFrame(bar_data)

fig_bar = px.bar(
    bar_df,
    x="Province",
    y="Avg",
    color="Period",
    barmode="group",
    color_discrete_map={
        "Before Waiver (2022–2024)": BEFORE_CLR,
        "After Waiver (complete qtrs only)": AFTER_CLR,
    },
    text_auto=".0f",
    labels={"Avg": "Avg Quarterly Notifications"},
    template="plotly_white",
    height=400,
)
fig_bar.update_traces(textposition="outside")
fig_bar.update_layout(
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
    margin=dict(l=40, r=20, t=60, b=40),
)
st.plotly_chart(fig_bar, use_container_width=True)

# ── Heatmap ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div class='section-header'>🗓️ Annual Notifications Heatmap</div>",
    unsafe_allow_html=True,
)

annual = (
    filtered.groupby(["Province Short", "Year"])
    .size()
    .reset_index(name="Notifications")
)
pivot = annual.pivot(
    index="Province Short", columns="Year", values="Notifications"
).fillna(0)
pivot = pivot.reindex(index=[p for p in sel_provinces if p in pivot.index])
years = [str(c) for c in pivot.columns]

fig_heat = go.Figure(
    go.Heatmap(
        z=pivot.values,
        x=years,
        y=pivot.index.tolist(),
        colorscale="PuBuGn",
        text=pivot.values.astype(int),
        texttemplate="%{text:,}",
        hovertemplate="Province: %{y}<br>Year: %{x}<br>Notifications: %{z:,}<extra></extra>",
        showscale=True,
    )
)
if "2024" in years and "2025" in years:
    xp = years.index("2024") + 0.5
    fig_heat.add_shape(
        type="line",
        x0=xp,
        x1=xp,
        y0=-0.5,
        y1=len(pivot) - 0.5,
        line=dict(color="#f59e0b", width=3, dash="dash"),
    )
    fig_heat.add_annotation(
        x=xp + 0.05,
        y=len(pivot) - 0.6,
        text="Waiver",
        showarrow=False,
        font=dict(color="#f59e0b", size=11),
        xanchor="left",
    )
fig_heat.update_layout(
    template="plotly_white",
    height=max(250, 60 * len(sel_provinces) + 100),
    xaxis=dict(title="Year"),
    yaxis=dict(title="Province"),
    margin=dict(l=110, r=20, t=30, b=40),
)
st.plotly_chart(fig_heat, use_container_width=True)

# ── Summary table ──────────────────────────────────────────────────────────────
st.markdown(
    "<div class='section-header'>📋 Summary Table</div>", unsafe_allow_html=True
)

rows = []
for prov in sel_provinces:
    b, a, a_all = get_avgs(prov)
    delta = a - b
    pct = (delta / b * 100) if b else 0
    total_b = filtered[
        (filtered["Province Short"] == prov) & (filtered["Year"] <= 2024)
    ].shape[0]
    total_a = filtered[
        (filtered["Province Short"] == prov) & (filtered["Year"] >= 2025)
    ].shape[0]
    rows.append(
        {
            "Province": prov,
            "Total (Before)": total_b,
            "Total (After)": total_a,
            "Avg/Qtr (Before)": f"{b:,.1f}",
            "Avg/Qtr (After ✓)": f"{a:,.1f}",
            "Avg/Qtr (After all)": f"{a_all:,.1f}",
            "Delta Avg/Qtr": f"{'UP' if delta>=0 else 'DN'} {abs(delta):,.1f}",
            "% Change": f"{'+'if pct>=0 else ''}{pct:.1f}%",
        }
    )

# Aggregated totals row
if len(sel_provinces) > 1:
    b_agg, a_agg, a_all_agg = get_agg_avgs()
    delta_agg = a_agg - b_agg
    pct_agg = (delta_agg / b_agg * 100) if b_agg else 0
    rows.append(
        {
            "Province": "ALL SELECTED",
            "Total (Before)": filtered[filtered["Year"] <= 2024].shape[0],
            "Total (After)": filtered[filtered["Year"] >= 2025].shape[0],
            "Avg/Qtr (Before)": f"{b_agg:,.1f}",
            "Avg/Qtr (After ✓)": f"{a_agg:,.1f}",
            "Avg/Qtr (After all)": f"{a_all_agg:,.1f}",
            "Delta Avg/Qtr": f"{'UP' if delta_agg>=0 else 'DN'} {abs(delta_agg):,.1f}",
            "% Change": f"{'+'if pct_agg>=0 else ''}{pct_agg:.1f}%",
        }
    )

summary = pd.DataFrame(rows)
st.dataframe(
    summary.style.map(
        lambda v: (
            "color: #1D9E75; font-weight:600"
            if isinstance(v, str) and v.startswith("UP")
            else (
                "color: #534AB7; font-weight:600"
                if isinstance(v, str) and v.startswith("DN")
                else ""
            )
        ),
        subset=["Delta Avg/Qtr"],
    ),
    use_container_width=True,
    hide_index=True,
)

st.markdown(
    """
<div class='incomplete-note'>
<strong>📌 Note for stakeholders:</strong>
<ul style='margin:6px 0 0 0;padding-left:18px;'>
  <li><strong>Avg/Qtr (After ✓)</strong> — complete quarters only. Use this for performance conclusions.</li>
  <li><strong>Avg/Qtr (After all)</strong> — includes incomplete quarters, artificially deflated. Do not use for comparisons.</li>
  <li>Incomplete quarters are shown as grey markers in the trend chart.</li>
</ul>
</div>
""",
    unsafe_allow_html=True,
)

st.caption(
    f"Source: Impilo EHR | Zim-TTECH | Waiver cut-off: 2025 Q1 | Extracted: {date.today().strftime('%d %b %Y')}"
)
