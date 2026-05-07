import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import date

st.set_page_config(
    page_title="HIV Notification Rate – Waiver Impact Analysis",
    page_icon="🏥",
    layout="wide"
)

st.markdown("""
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
  .after-col  { color: #0369a1; }
  .delta-pos  { color: #16a34a; font-size: 0.9rem; }
  .delta-neg  { color: #dc2626; font-size: 0.9rem; }
  .section-header {
    font-size: 1.05rem; font-weight: 700; color: #1e3a5f;
    border-bottom: 2px solid #2563eb; padding-bottom: 6px; margin: 1.4rem 0 0.8rem 0;
  }
  .badge-before {
    display:inline-block; background:#EEEDFE; color:#3C3489;
    border-radius:6px; padding:2px 10px; font-size:0.82rem; font-weight:600;
  }
  .badge-after {
    display:inline-block; background:#E0F2FE; color:#0c4a6e;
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
""", unsafe_allow_html=True)

PROVINCES      = ["Mat South", "Bulawayo", "Midlands", "Masvingo", "Manicaland"]
BEFORE_CLR     = "#534AB7"
AFTER_CLR      = "#0369a1"
INCOMPLETE_CLR = "#94a3b8"
PROV_CLRS      = px.colors.qualitative.Bold

PROVINCE_MAP = {
    "ms Matabeleland South Province": "Mat South",
    "bu Bulawayo Province":           "Bulawayo",
    "mi Midlands Province":           "Midlands",
    "mv Masvingo Province":           "Masvingo",
    "ma Manicaland Province":         "Manicaland",
}

def get_complete_quarter_cutoff():
    today = date.today()
    y, m  = today.year, today.month
    q     = (m - 1) // 3 + 1
    return f"{y-1}Q4" if q == 1 else f"{y}Q{q-1}"

COMPLETE_CUTOFF = get_complete_quarter_cutoff()

@st.cache_data
def load_data():
    df = pd.read_excel("notifications_data.xlsx")
    df["Event date"]     = pd.to_datetime(df["Event date"], errors="coerce")
    df = df.dropna(subset=["Event date"])
    df["Year"]           = df["Event date"].dt.year
    df["Month"]          = df["Event date"].dt.to_period("M").astype(str)
    df["Quarter"]        = df["Event date"].dt.to_period("Q").astype(str)
    Q_LABELS = {"Q1": "Jan-Mar", "Q2": "Apr-Jun", "Q3": "Jul-Sep", "Q4": "Oct-Dec"}
    df["QLabel"] = df["Quarter"].apply(
        lambda q: f"{Q_LABELS[q[4:]]} {q[:4]}"
    )
    df["Province Short"] = df["Province"].map(PROVINCE_MAP)
    df = df[df["Province Short"].notna()]
    df["Period"]         = df["Year"].apply(
        lambda y: "Before Waiver (2022-2024)" if y <= 2024 else "After Waiver (2025-2026)"
    )
    df["Complete"] = True  # all data treated as complete
    return df

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("## 🏥 HIV Notification Rate – Waiver Impact Analysis")
st.markdown(
    "<span class='badge-before'>Before Waiver: 2022–2024</span> &nbsp;&nbsp;"
    "<span class='badge-after'>After Waiver: 2025–2026</span>",
    unsafe_allow_html=True
)
st.markdown("---")

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    try:
        st.image("https://www.zim-ttech.org/wp-content/uploads/2020/04/Logo-ZIMTTECH.png",
                 width=160, use_container_width=False)
    except Exception:
        st.markdown("**Zim-TTECH**")

    st.markdown("### 🔽 Filters")

df = load_data()

# Build available quarters from data for period selector
all_avail_quarters = sorted(df["Quarter"].unique().tolist())
all_avail_qlabels  = {q: q[:4] + " " + {"Q1":"Jan-Mar","Q2":"Apr-Jun","Q3":"Jul-Sep","Q4":"Oct-Dec"}[q[4:]]
                      for q in all_avail_quarters}
qlabel_options = [all_avail_qlabels[q] for q in all_avail_quarters]

with st.sidebar:
    sel_provinces = st.multiselect("Provinces", PROVINCES, default=PROVINCES)

    st.markdown("**View mode**")
    view_mode = st.radio(
        "Trend chart display",
        ["Individual lines per province", "Aggregated (combined total)"],
        index=0
    )

    st.markdown("**Analysis period**")
    period_col1, period_col2 = st.columns(2)
    with period_col1:
        default_start = "2024 Jan-Mar" if "2024 Jan-Mar" in qlabel_options else qlabel_options[0]
        start_label = st.selectbox("From", qlabel_options, index=qlabel_options.index(default_start))
    with period_col2:
        end_label   = st.selectbox("To",   qlabel_options, index=len(qlabel_options)-1)

    # Reverse map label -> quarter code
    label_to_q = {v: k for k, v in all_avail_qlabels.items()}
    start_q = label_to_q[start_label]
    end_q   = label_to_q[end_label]

    if start_q > end_q:
        st.warning("'From' period must be before 'To' period.")
        st.stop()

    st.markdown("---")
    st.markdown("**Waiver cut-off:** January 2025")
    st.caption("Data: Impilo EHR | Zim-TTECH")

if not sel_provinces:
    st.warning("Select at least one province.")
    st.stop()

filtered = df[
    (df["Province Short"].isin(sel_provinces)) &
    (df["Quarter"] >= start_q) &
    (df["Quarter"] <= end_q)
].copy()
if filtered.empty:
    st.warning("No data found for the selected filters.")
    st.stop()

# ── Quarterly counts ───────────────────────────────────────────────────────────
qtr_df = (
    filtered.groupby(["Province Short", "Quarter", "QLabel", "Period", "Complete"])
    .size().reset_index(name="Notifications")
)
qtr_df["Q_Sort"] = pd.PeriodIndex(qtr_df["Quarter"], freq="Q")
qtr_df = qtr_df.sort_values("Q_Sort")

# Aggregated quarterly (sum across selected provinces)
agg_qtr = (
    qtr_df.groupby(["Quarter", "QLabel", "Period", "Complete", "Q_Sort"])["Notifications"]
    .sum().reset_index()
).sort_values("Q_Sort")

incomplete_qtrs = []  # all data treated as complete
all_quarters    = sorted(qtr_df["Quarter"].unique().tolist())
qlabel_map      = qtr_df.drop_duplicates("Quarter").set_index("Quarter")["QLabel"].to_dict()
all_qlabels     = [qlabel_map[q] for q in all_quarters]

# ── Monthly counts (for KPI cards) ───────────────────────────────────────────
mth_df = (
    filtered.groupby(["Province Short", "Month", "Period"])
    .size().reset_index(name="Notifications")
)
agg_mth = (
    mth_df.groupby(["Month", "Period"])["Notifications"]
    .sum().reset_index()
)

# ── Average helpers ────────────────────────────────────────────────────────────
def get_avgs(prov):
    b_df = mth_df[(mth_df["Province Short"]==prov) & mth_df["Period"].str.startswith("Before")]
    a_df = mth_df[(mth_df["Province Short"]==prov) & mth_df["Period"].str.startswith("After")]
    return (
        round(b_df["Notifications"].mean(), 1) if not b_df.empty else 0,
        round(a_df["Notifications"].mean(), 1) if not a_df.empty else 0,
        round(a_df["Notifications"].mean(), 1) if not a_df.empty else 0,
    )

def get_agg_avgs():
    b_df = agg_mth[agg_mth["Period"].str.startswith("Before")]
    a_df = agg_mth[agg_mth["Period"].str.startswith("After")]
    return (
        round(b_df["Notifications"].mean(), 1) if not b_df.empty else 0,
        round(a_df["Notifications"].mean(), 1) if not a_df.empty else 0,
        round(a_df["Notifications"].mean(), 1) if not a_df.empty else 0,
    )

# ── Completeness warning ───────────────────────────────────────────────────────
if incomplete_qtrs:
    st.markdown(
        f"<div class='incomplete-note'>"
        f"<strong>Note on partial quarters:</strong> The quarters "
        f"<strong>{', '.join(incomplete_qtrs)}</strong> reflect actual figures recorded so far — "
        f"these quarters are still in progress and not yet complete. "
        f"They are shown as grey markers in the trend chart for visibility but are "
        f"<strong>excluded from averages</strong> to avoid comparing partial quarters "
        f"against full quarters from the Before Waiver period."
        f"</div>",
        unsafe_allow_html=True
    )

# ── KPI cards ──────────────────────────────────────────────────────────────────
st.markdown("<div class='section-header'>📊 Average Monthly Notifications by Province</div>",
            unsafe_allow_html=True)
st.caption("Average number of notifications per month, split by Before Waiver (2022–2024) and After Waiver (2025–2026).")

def kpi_card(label, b, a, a_all):
    delta = a - b
    pct   = (delta / b * 100) if b else 0
    arrow = "▲" if delta >= 0 else "▼"
    d_cls = "delta-pos" if delta >= 0 else "delta-neg"
    return f"""
    <div class='metric-card'>
      <div class='metric-label'>{label}</div>
      <div style='display:flex;justify-content:center;gap:18px;margin:8px 0;'>
        <div><div class='metric-label'>Before</div>
             <div class='metric-value before-col'>{b:,.0f}</div></div>
        <div><div class='metric-label'>After</div>
             <div class='metric-value after-col'>{a:,.0f}</div></div>
      </div>
      <div class='{d_cls}'>{arrow} {abs(delta):,.1f} ({abs(pct):.1f}%)</div>
      <div style='font-size:0.72rem;color:#94a3b8;margin-top:5px;'>avg notifications / month</div>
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
st.markdown("<div class='section-header'>📈 Notification Trend by Period</div>",
            unsafe_allow_html=True)

agg_label = "Aggregated" if view_mode.startswith("Aggregated") else "Individual"
st.caption(
    f"Mode: **{agg_label}** | "
    "Solid = Before Waiver · Dotted = After Waiver · Dashed flat lines = period averages"
)

def add_waiver_line(fig):
    if "2025Q1" in all_quarters and len(all_quarters) > 1:
        xf = all_qlabels.index(qlabel_map["2025Q1"]) / (len(all_qlabels) - 1)
        fig.add_shape(type="line", xref="paper", yref="paper",
                      x0=xf, x1=xf, y0=0, y1=1,
                      line=dict(color="#f59e0b", width=2, dash="dash"))
        fig.add_annotation(xref="paper", yref="paper", x=xf + 0.01, y=0.97,
                           text="Waiver", showarrow=False,
                           font=dict(color="#f59e0b", size=12), xanchor="left")
    if incomplete_qtrs and incomplete_qtrs[0] in all_quarters and len(all_quarters) > 1:
        ix      = all_qlabels.index(qlabel_map[incomplete_qtrs[0]])
        x_start = max((ix - 0.5) / (len(all_qlabels) - 1), 0)
        fig.add_shape(type="rect", xref="paper", yref="paper",
                      x0=x_start, x1=1, y0=0, y1=1,
                      fillcolor="rgba(148,163,184,0.07)", line=dict(width=0))
        fig.add_annotation(xref="paper", yref="paper",
                           x=(x_start + 1) / 2, y=0.03,
                           text="Partial quarter region", showarrow=False,
                           font=dict(color="#94a3b8", size=11))

def add_avg_line(fig, quarters, avg, color):
    if avg and quarters:
        qs = sorted(quarters)
        fig.add_trace(go.Scatter(
            x=[qs[0], qs[-1]], y=[avg, avg],
            mode="lines", showlegend=False,
            line=dict(color=color, dash="dash", width=1), opacity=0.4
        ))

def make_individual_trend(prov_list):
    fig = go.Figure()
    partial_legend_added = False

    for prov in prov_list:
        pdf    = qtr_df[qtr_df["Province Short"] == prov].sort_values("Q_Sort")
        clr    = PROV_CLRS[PROVINCES.index(prov) % len(PROV_CLRS)]
        b_df   = pdf[pdf["Period"].str.startswith("Before")]
        a_comp = pdf[pdf["Period"].str.startswith("After") &  pdf["Complete"]]
        a_inc  = pdf[pdf["Period"].str.startswith("After") & ~pdf["Complete"]]

        # Before — solid line, ONE legend entry per province
        fig.add_trace(go.Scatter(
            x=b_df["QLabel"], y=b_df["Notifications"],
            mode="lines+markers", name=prov, legendgroup=prov,
            line=dict(color=clr, dash="solid", width=2.5),
            marker=dict(symbol="circle", size=7),
        ))
        # Bridge: join last Before point to first After point (dotted)
        if not b_df.empty and not a_comp.empty:
            fig.add_trace(go.Scatter(
                x=[b_df["QLabel"].iloc[-1], a_comp["QLabel"].iloc[0]],
                y=[b_df["Notifications"].iloc[-1], a_comp["Notifications"].iloc[0]],
                mode="lines", showlegend=False, legendgroup=prov,
                line=dict(color=clr, dash="dot", width=2.5),
            ))
        # After complete — dotted, same colour, hidden from legend
        if not a_comp.empty:
            fig.add_trace(go.Scatter(
                x=a_comp["QLabel"], y=a_comp["Notifications"],
                mode="lines+markers", name=prov, legendgroup=prov,
                showlegend=False,
                line=dict(color=clr, dash="dot", width=2.5),
                marker=dict(symbol="diamond", size=7),
            ))
        # Partial quarters — grey, single shared legend entry across all provinces
        if not a_inc.empty:
            if not a_comp.empty:
                fig.add_trace(go.Scatter(
                    x=[a_comp["QLabel"].iloc[-1], a_inc["QLabel"].iloc[0]],
                    y=[a_comp["Notifications"].iloc[-1], a_inc["Notifications"].iloc[0]],
                    mode="lines", showlegend=False, legendgroup="partial",
                    line=dict(color=INCOMPLETE_CLR, dash="dot", width=1.5),
                ))
            fig.add_trace(go.Scatter(
                x=a_inc["QLabel"], y=a_inc["Notifications"],
                mode="lines+markers",
                name="Partial quarters",
                legendgroup="partial",
                showlegend=(not partial_legend_added),
                line=dict(color=INCOMPLETE_CLR, dash="dot", width=1.5),
                marker=dict(symbol="x", size=8, color=INCOMPLETE_CLR),
            ))
            partial_legend_added = True

        add_avg_line(fig, b_df["QLabel"].tolist(),
                     b_df["Notifications"].mean() if not b_df.empty else None, clr)
        add_avg_line(fig, a_comp["QLabel"].tolist(),
                     a_comp["Notifications"].mean() if not a_comp.empty else None, clr)

    add_waiver_line(fig)

    fig.update_layout(
        template="plotly_white",
        title=dict(text="Notification Trend by Period — Individual Province Lines", font=dict(size=14)),
        xaxis=dict(title="Period", tickangle=-40),
        yaxis=dict(title="Notifications"),
        legend=dict(
            orientation="h", yanchor="top", y=-0.28,
            xanchor="left", x=0,
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor="#e2e8f0", borderwidth=1,
            font=dict(size=12),
            title=dict(
                text="Province  |  Line style: ── solid = Before  ╌╌ dotted = After  (same colour per province)",
                font=dict(size=10, color="#64748b")
            )
        ),
        height=520, hovermode="x unified",
        margin=dict(l=40, r=20, t=70, b=100)
    )
    return fig

def make_aggregated_trend():
    fig  = go.Figure()
    b_df   = agg_qtr[agg_qtr["Period"].str.startswith("Before")]
    a_comp = agg_qtr[agg_qtr["Period"].str.startswith("After") &  agg_qtr["Complete"]]
    a_inc  = agg_qtr[agg_qtr["Period"].str.startswith("After") & ~agg_qtr["Complete"]]

    fig.add_trace(go.Scatter(
        x=b_df["QLabel"], y=b_df["Notifications"],
        mode="lines+markers", name="Before Waiver",
        line=dict(color=BEFORE_CLR, dash="solid", width=3),
        marker=dict(symbol="circle", size=8),
        fill="tozeroy", fillcolor="rgba(83,74,183,0.07)"
    ))
    # Bridge: join last Before point to first After point (dotted)
    if not b_df.empty and not a_comp.empty:
        fig.add_trace(go.Scatter(
            x=[b_df["QLabel"].iloc[-1], a_comp["QLabel"].iloc[0]],
            y=[b_df["Notifications"].iloc[-1], a_comp["Notifications"].iloc[0]],
            mode="lines", showlegend=False,
            line=dict(color=AFTER_CLR, dash="dot", width=3),
        ))
    if not a_comp.empty:
        fig.add_trace(go.Scatter(
            x=a_comp["QLabel"], y=a_comp["Notifications"],
            mode="lines+markers", name="After Waiver (complete)",
            line=dict(color=AFTER_CLR, dash="dot", width=3),
            marker=dict(symbol="diamond", size=8),
            fill="tozeroy", fillcolor="rgba(29,158,117,0.07)"
        ))
    if not a_inc.empty:
        if not a_comp.empty:
            fig.add_trace(go.Scatter(
                x=[a_comp["QLabel"].iloc[-1], a_inc["QLabel"].iloc[0]],
                y=[a_comp["Notifications"].iloc[-1], a_inc["Notifications"].iloc[0]],
                mode="lines", showlegend=False,
                line=dict(color=INCOMPLETE_CLR, dash="dot", width=1.5),
            ))
        fig.add_trace(go.Scatter(
            x=a_inc["QLabel"], y=a_inc["Notifications"],
            mode="lines+markers", name="Partial quarters ⚠",
            line=dict(color=INCOMPLETE_CLR, dash="dot", width=2),
            marker=dict(symbol="x", size=9, color=INCOMPLETE_CLR),
        ))

    add_avg_line(fig, b_df["QLabel"].tolist(),
                 b_df["Notifications"].mean() if not b_df.empty else None, BEFORE_CLR)
    add_avg_line(fig, a_comp["QLabel"].tolist(),
                 a_comp["Notifications"].mean() if not a_comp.empty else None, AFTER_CLR)

    prov_label = " + ".join(sel_provinces) if len(sel_provinces) < 4 else f"{len(sel_provinces)} Provinces Combined"
    add_waiver_line(fig)
    fig.update_layout(
        template="plotly_white",
        title=dict(text=f"Notification Trend by Period — Aggregated ({prov_label})", font=dict(size=14)),
        xaxis=dict(title="Period", tickangle=-40),
        yaxis=dict(title="Total Notifications"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        height=460, hovermode="x unified",
        margin=dict(l=40, r=20, t=70, b=40)
    )
    return fig

if view_mode.startswith("Aggregated") and len(sel_provinces) > 1:
    st.plotly_chart(make_aggregated_trend(), use_container_width=True)
    with st.expander("Also show individual province lines"):
        st.plotly_chart(make_individual_trend(sel_provinces), use_container_width=True)
else:
    st.plotly_chart(make_individual_trend(sel_provinces), use_container_width=True)
    if len(sel_provinces) > 1:
        st.markdown("**Combined view — all selected provinces**")
        st.plotly_chart(make_aggregated_trend(), use_container_width=True)

# ── Summary table ──────────────────────────────────────────────────────────────
st.markdown("<div class='section-header'>📋 Summary Table</div>", unsafe_allow_html=True)

# Build monthly breakdown per province
all_months = sorted(filtered["Month"].unique().tolist())
before_months = sorted(filtered[filtered["Year"] <= 2024]["Month"].unique().tolist())
after_months  = sorted(filtered[filtered["Year"] >= 2025]["Month"].unique().tolist())

# Monthly counts per province
mth_prov = (
    filtered.groupby(["Province Short", "Month", "Year"])
    .size().reset_index(name="Count")
)

def build_table():
    html = """
    <style>
      .sum-table { width:100%; border-collapse:collapse; font-family:Arial,sans-serif; font-size:13px; }
      .sum-table th { padding:9px 12px; text-align:center; font-weight:700; font-size:12px;
                      text-transform:uppercase; letter-spacing:0.04em; }
      .sum-table td { padding:8px 12px; text-align:center; border-bottom:1px solid #e2e8f0; }
      .sum-table td:first-child { text-align:left; font-weight:600; }
      .th-prov  { background:#1E293B; color:white; text-align:left !important; border-radius:6px 0 0 0; }
      .th-before{ background:#534AB7; color:white; }
      .th-after { background:#0369a1; color:white; }
      .th-delta { background:#475569; color:white; border-radius:0 6px 0 0; }
      .td-before{ background:#F3F1FE; color:#3C3489; }
      .td-after { background:#E0F2FE; color:#0c4a6e; }
      .td-delta { background:#F8FAFC; }
      .td-prov  { color:#1E293B; }
      .row-total{ background:#F1F5F9; font-weight:700 !important; border-top:2px solid #CBD5E1; }
      .up { color:#16a34a; font-weight:700; }
      .dn { color:#dc2626; font-weight:700; }
    </style>
    <table class="sum-table">
      <thead>
        <tr>
          <th class="th-prov" rowspan="2">Province</th>
          <th class="th-before" colspan="3">Before Waiver (2022–2024)</th>
          <th class="th-after"  colspan="3">After Waiver (2025–2026)</th>
          <th class="th-delta"  colspan="2">Change</th>
        </tr>
        <tr>
          <th class="th-before">Total</th>
          <th class="th-before">Months</th>
          <th class="th-before">Avg/Month</th>
          <th class="th-after">Total</th>
          <th class="th-after">Months</th>
          <th class="th-after">Avg/Month</th>
          <th class="th-delta">Δ Avg/Month</th>
          <th class="th-delta">% Change</th>
        </tr>
      </thead>
      <tbody>
    """

    grand = {"tot_b":0,"tot_a":0,"n_b":len(before_months),"n_a":len(after_months)}

    for prov in sel_provinces:
        pdf_b = mth_prov[(mth_prov["Province Short"]==prov) & (mth_prov["Month"].isin(before_months))]
        pdf_a = mth_prov[(mth_prov["Province Short"]==prov) & (mth_prov["Month"].isin(after_months))]
        tot_b = int(pdf_b["Count"].sum())
        tot_a = int(pdf_a["Count"].sum())
        n_b   = pdf_b["Month"].nunique()
        n_a   = pdf_a["Month"].nunique()
        avg_b = round(tot_b / n_b, 1) if n_b else 0
        avg_a = round(tot_a / n_a, 1) if n_a else 0
        delta = round(avg_a - avg_b, 1)
        pct   = round(delta / avg_b * 100, 1) if avg_b else 0
        d_cls = "up" if delta >= 0 else "dn"
        arrow = "▲" if delta >= 0 else "▼"
        grand["tot_b"] += tot_b
        grand["tot_a"] += tot_a

        html += f"""
        <tr>
          <td class="td-prov">{prov}</td>
          <td class="td-before">{tot_b:,}</td>
          <td class="td-before">{n_b}</td>
          <td class="td-before">{avg_b:,.1f}</td>
          <td class="td-after">{tot_a:,}</td>
          <td class="td-after">{n_a}</td>
          <td class="td-after">{avg_a:,.1f}</td>
          <td class="td-delta"><span class="{d_cls}">{arrow} {abs(delta):,.1f}</span></td>
          <td class="td-delta"><span class="{d_cls}">{"+" if pct>=0 else ""}{pct:.1f}%</span></td>
        </tr>"""

    # Grand total row
    if len(sel_provinces) > 1:
        gt_b   = grand["tot_b"]
        gt_a   = grand["tot_a"]
        n_b    = grand["n_b"]
        n_a    = grand["n_a"]
        gavg_b = round(gt_b / n_b, 1) if n_b else 0
        gavg_a = round(gt_a / n_a, 1) if n_a else 0
        gdelta = round(gavg_a - gavg_b, 1)
        gpct   = round(gdelta / gavg_b * 100, 1) if gavg_b else 0
        g_cls  = "up" if gdelta >= 0 else "dn"
        garrow = "▲" if gdelta >= 0 else "▼"
        html += f"""
        <tr class="row-total">
          <td class="td-prov">ALL PROVINCES</td>
          <td class="td-before">{gt_b:,}</td>
          <td class="td-before">{n_b}</td>
          <td class="td-before">{gavg_b:,.1f}</td>
          <td class="td-after">{gt_a:,}</td>
          <td class="td-after">{n_a}</td>
          <td class="td-after">{gavg_a:,.1f}</td>
          <td class="td-delta"><span class="{g_cls}">{garrow} {abs(gdelta):,.1f}</span></td>
          <td class="td-delta"><span class="{g_cls}">{"+" if gpct>=0 else ""}{gpct:.1f}%</span></td>
        </tr>"""

    html += "</tbody></table>"
    return html

components.html(build_table(), height=80 + (len(sel_provinces) + 2) * 50, scrolling=False)

st.caption(f"Source: Impilo EHR | Zim-TTECH | Waiver cut-off: January 2025 | Extracted: {date.today().strftime('%d %b %Y')} | Period: {start_label} to {end_label}")
