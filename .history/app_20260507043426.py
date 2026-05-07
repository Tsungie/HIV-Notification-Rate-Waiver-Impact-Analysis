import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

st.set_page_config(
    page_title="HIV Notification Rate – Waiver Impact Analysis",
    page_icon="🏥",
    layout="wide",
)

# ── Styling ──────────────────────────────────────────────────────────────────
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
  .before-col { color: #ef4444; }
  .after-col  { color: #22c55e; }
  .delta-pos  { color: #22c55e; font-size: 0.9rem; }
  .delta-neg  { color: #ef4444; font-size: 0.9rem; }
  .section-header {
    font-size: 1.05rem; font-weight: 700; color: #1e3a5f;
    border-bottom: 2px solid #2563eb; padding-bottom: 6px; margin: 1.2rem 0 0.8rem 0;
  }
  .badge-before {
    display:inline-block; background:#fee2e2; color:#b91c1c;
    border-radius:6px; padding:2px 10px; font-size:0.82rem; font-weight:600;
  }
  .badge-after {
    display:inline-block; background:#dcfce7; color:#15803d;
    border-radius:6px; padding:2px 10px; font-size:0.82rem; font-weight:600;
  }
</style>
""",
    unsafe_allow_html=True,
)


# ── Load & prepare data ───────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_excel("FILTERED.xlsx")
    df["Event date"] = pd.to_datetime(df["Event date"], errors="coerce")
    df = df.dropna(subset=["Event date"])
    df["Year"] = df["Event date"].dt.year
    df["Quarter"] = df["Event date"].dt.to_period("Q").astype(str)

    province_map = {
        "ms Matabeleland South Province": "Mat South",
        "bu Bulawayo Province": "Bulawayo",
        "mi Midlands Province": "Midlands",
        "mv Masvingo Province": "Masvingo",
        "ma Manicaland Province": "Manicaland",
    }
    df["Province Short"] = df["Province"].map(province_map)
    df = df[df["Province Short"].notna()]

    # Period labels
    df["Period"] = df["Year"].apply(
        lambda y: (
            "Before Waiver (2022–2024)" if y <= 2024 else "After Waiver (2025–2026)"
        )
    )
    return df


df = load_data()

PROVINCES = ["Mat South", "Bulawayo", "Midlands", "Masvingo", "Manicaland"]
BEFORE_CLR = "#ef4444"
AFTER_CLR = "#22c55e"
PROV_CLRS = px.colors.qualitative.Bold

# ── Header ───────────────────────────────────────────────────────────────────
st.markdown("## 🏥 HIV Notification Rate – Waiver Impact Analysis")
st.markdown(
    "<span class='badge-before'>Before Waiver: 2022–2024</span> &nbsp;&nbsp;"
    "<span class='badge-after'>After Waiver: 2025–2026</span>",
    unsafe_allow_html=True,
)
st.markdown("---")

# ── Sidebar filters ──────────────────────────────────────────────────────────
with st.sidebar:
    st.image(
        "https://www.zim-ttech.org/wp-content/uploads/2020/04/Logo-ZIMTTECH.png",
        width=160,
        use_container_width=False,
    )
    st.markdown("### Filters")
    sel_provinces = st.multiselect("Provinces", PROVINCES, default=PROVINCES)
    rate_basis = st.selectbox(
        "Notification count basis",
        ["All visits", "New diagnoses only (Already Positive = NO)"],
    )
    st.markdown("---")
    st.markdown("**Waiver cut-off:** 2025 Q1")
    st.caption("Data: Impilo EHR | Zim-TTECH")

if not sel_provinces:
    st.warning("Select at least one province.")
    st.stop()

filtered = df[df["Province Short"].isin(sel_provinces)].copy()
if "New diagnoses" in rate_basis:
    filtered = filtered[filtered["Already Positive"] == "NO"]

# ── Quarterly counts ─────────────────────────────────────────────────────────
qtr_df = (
    filtered.groupby(["Province Short", "Quarter", "Period"])
    .size()
    .reset_index(name="Notifications")
)
qtr_df["Q_Sort"] = pd.PeriodIndex(qtr_df["Quarter"], freq="Q")
qtr_df = qtr_df.sort_values("Q_Sort")

# Province averages per period
avg_df = (
    qtr_df.groupby(["Province Short", "Period"])["Notifications"]
    .mean()
    .reset_index(name="Avg Quarterly Notifications")
    .round(1)
)
before = avg_df[avg_df["Period"].str.startswith("Before")].set_index("Province Short")
after = avg_df[avg_df["Period"].str.startswith("After")].set_index("Province Short")

# ── KPI row ──────────────────────────────────────────────────────────────────
st.markdown(
    "<div class='section-header'>📊 Average Quarterly Notifications by Province</div>",
    unsafe_allow_html=True,
)

cols = st.columns(len(sel_provinces))
for i, prov in enumerate(sel_provinces):
    b = before.loc[prov, "Avg Quarterly Notifications"] if prov in before.index else 0
    a = after.loc[prov, "Avg Quarterly Notifications"] if prov in after.index else 0
    delta = a - b
    pct = (delta / b * 100) if b else 0
    arrow = "▲" if delta >= 0 else "▼"
    d_cls = "delta-pos" if delta >= 0 else "delta-neg"
    with cols[i]:
        st.markdown(
            f"""
        <div class='metric-card'>
          <div class='metric-label'>{prov}</div>
          <div style='display:flex;justify-content:center;gap:18px;margin:8px 0;'>
            <div>
              <div class='metric-label'>Before</div>
              <div class='metric-value before-col'>{b:,.0f}</div>
            </div>
            <div>
              <div class='metric-label'>After</div>
              <div class='metric-value after-col'>{a:,.0f}</div>
            </div>
          </div>
          <div class='{d_cls}'>{arrow} {abs(delta):,.1f} ({abs(pct):.1f}%)</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

st.markdown("<br>", unsafe_allow_html=True)

# ── Main chart: quarterly trend lines ────────────────────────────────────────
st.markdown(
    "<div class='section-header'>📈 Quarterly Notification Trend</div>",
    unsafe_allow_html=True,
)

tabs = st.tabs(["All Provinces", *sel_provinces])


def make_trend(prov_list, title_suffix=""):
    fig = go.Figure()
    waiver_added = False
    for idx, prov in enumerate(prov_list):
        pdf = qtr_df[qtr_df["Province Short"] == prov].sort_values("Q_Sort")
        clr = PROV_CLRS[PROVINCES.index(prov) % len(PROV_CLRS)]
        # Before segment
        b_df = pdf[pdf["Period"].str.startswith("Before")]
        a_df = pdf[pdf["Period"].str.startswith("After")]

        fig.add_trace(
            go.Scatter(
                x=b_df["Quarter"],
                y=b_df["Notifications"],
                mode="lines+markers",
                name=f"{prov} (Before)",
                line=dict(color=clr, dash="solid", width=2.5),
                marker=dict(symbol="circle", size=7),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=a_df["Quarter"],
                y=a_df["Notifications"],
                mode="lines+markers",
                name=f"{prov} (After)",
                line=dict(color=clr, dash="dot", width=2.5),
                marker=dict(symbol="diamond", size=7),
            )
        )
        # Province average lines
        b_avg = b_df["Notifications"].mean() if not b_df.empty else None
        a_avg = a_df["Notifications"].mean() if not a_df.empty else None
        all_q = sorted(pdf["Quarter"].tolist())
        if b_avg:
            b_qs = sorted(b_df["Quarter"].tolist())
            fig.add_trace(
                go.Scatter(
                    x=[b_qs[0], b_qs[-1]],
                    y=[b_avg, b_avg],
                    mode="lines",
                    showlegend=False,
                    line=dict(color=clr, dash="dash", width=1),
                    opacity=0.5,
                )
            )
        if a_avg:
            a_qs = sorted(a_df["Quarter"].tolist())
            fig.add_trace(
                go.Scatter(
                    x=[a_qs[0], a_qs[-1]],
                    y=[a_avg, a_avg],
                    mode="lines",
                    showlegend=False,
                    line=dict(color=clr, dash="dash", width=1),
                    opacity=0.5,
                )
            )

    # Waiver line — use add_shape with paper coords to avoid categorical x TypeError
    all_quarters = sorted(qtr_df["Quarter"].unique().tolist())
    waiver_idx = all_quarters.index("2024Q4") if "2024Q4" in all_quarters else None
    if waiver_idx is not None:
        x_frac = waiver_idx / (len(all_quarters) - 1) if len(all_quarters) > 1 else 0.5
        fig.add_shape(
            type="line",
            xref="paper",
            yref="paper",
            x0=x_frac,
            x1=x_frac,
            y0=0,
            y1=1,
            line=dict(color="#f59e0b", width=2, dash="dash"),
        )
        fig.add_annotation(
            xref="paper",
            yref="paper",
            x=x_frac + 0.01,
            y=0.97,
            text="◀ Waiver",
            showarrow=False,
            font=dict(color="#f59e0b", size=12),
            xanchor="left",
        )
    fig.update_layout(
        template="plotly_white",
        title=dict(text=f"Quarterly Notifications {title_suffix}", font=dict(size=15)),
        xaxis=dict(title="Quarter", tickangle=-35),
        yaxis=dict(title="Notifications"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        height=420,
        hovermode="x unified",
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return fig


with tabs[0]:
    st.plotly_chart(
        make_trend(sel_provinces, "– All Selected Provinces"), use_container_width=True
    )

for i, prov in enumerate(sel_provinces):
    with tabs[i + 1]:
        st.plotly_chart(make_trend([prov], f"– {prov}"), use_container_width=True)

# ── Bar chart: before vs after averages ──────────────────────────────────────
st.markdown(
    "<div class='section-header'>📊 Average Quarterly Notifications: Before vs After Waiver</div>",
    unsafe_allow_html=True,
)

bar_data = []
for prov in sel_provinces:
    b = before.loc[prov, "Avg Quarterly Notifications"] if prov in before.index else 0
    a = after.loc[prov, "Avg Quarterly Notifications"] if prov in after.index else 0
    bar_data.append({"Province": prov, "Period": "Before Waiver (2022–2024)", "Avg": b})
    bar_data.append({"Province": prov, "Period": "After Waiver (2025–2026)", "Avg": a})
bar_df = pd.DataFrame(bar_data)

fig_bar = px.bar(
    bar_df,
    x="Province",
    y="Avg",
    color="Period",
    barmode="group",
    color_discrete_map={
        "Before Waiver (2022–2024)": BEFORE_CLR,
        "After Waiver (2025–2026)": AFTER_CLR,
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

# ── Annual heatmap ────────────────────────────────────────────────────────────
st.markdown(
    "<div class='section-header'>🗓️ Annual Notifications Heatmap</div>",
    unsafe_allow_html=True,
)

annual = (
    filtered[filtered["Province Short"].isin(sel_provinces)]
    .groupby(["Province Short", "Year"])
    .size()
    .reset_index(name="Notifications")
)
pivot = annual.pivot(
    index="Province Short", columns="Year", values="Notifications"
).fillna(0)
pivot = pivot.reindex(index=[p for p in sel_provinces if p in pivot.index])

fig_heat = go.Figure(
    go.Heatmap(
        z=pivot.values,
        x=[str(c) for c in pivot.columns],
        y=pivot.index.tolist(),
        colorscale="RdYlGn",
        text=pivot.values.astype(int),
        texttemplate="%{text:,}",
        hovertemplate="Province: %{y}<br>Year: %{x}<br>Notifications: %{z:,}<extra></extra>",
        showscale=True,
    )
)
fig_heat.add_shape(
    type="line",
    x0=2.5,
    x1=2.5,
    y0=-0.5,
    y1=len(pivot) - 0.5,
    line=dict(color="#f59e0b", width=3, dash="dash"),
)
fig_heat.add_annotation(
    x=2.5,
    y=len(pivot) - 0.5,
    text="Waiver →",
    showarrow=False,
    font=dict(color="#f59e0b", size=12),
    xanchor="left",
)
fig_heat.update_layout(
    template="plotly_white",
    height=300,
    xaxis=dict(title="Year"),
    yaxis=dict(title="Province"),
    margin=dict(l=110, r=20, t=30, b=40),
)
st.plotly_chart(fig_heat, use_container_width=True)

# ── Raw summary table ─────────────────────────────────────────────────────────
st.markdown(
    "<div class='section-header'>📋 Summary Table</div>", unsafe_allow_html=True
)

rows = []
for prov in sel_provinces:
    b_val = (
        before.loc[prov, "Avg Quarterly Notifications"] if prov in before.index else 0
    )
    a_val = after.loc[prov, "Avg Quarterly Notifications"] if prov in after.index else 0
    delta = a_val - b_val
    pct = (delta / b_val * 100) if b_val else 0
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
            "Avg/Qtr (Before)": f"{b_val:,.1f}",
            "Avg/Qtr (After)": f"{a_val:,.1f}",
            "Δ Avg/Qtr": f"{'↑' if delta>=0 else '↓'} {abs(delta):,.1f}",
            "% Change": f"{'+'if pct>=0 else ''}{pct:.1f}%",
        }
    )

summary = pd.DataFrame(rows)
st.dataframe(
    summary.style.applymap(
        lambda v: (
            "color: #22c55e; font-weight:600"
            if isinstance(v, str) and v.startswith("↑")
            else (
                "color: #ef4444; font-weight:600"
                if isinstance(v, str) and v.startswith("↓")
                else ""
            )
        ),
        subset=["Δ Avg/Qtr"],
    ),
    use_container_width=True,
    hide_index=True,
)

st.caption("Source: Impilo EHR | Zim-TTECH | Waiver cut-off: 2025 Q1")
