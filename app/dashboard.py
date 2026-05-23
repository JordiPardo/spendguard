"""
SpendGuard — portfolio risk & spend intelligence dashboard.

Run: ./run_dashboard.sh
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.data import load_dashboard_data
from app.ui import (
    ACCENT,
    DANGER,
    WARN,
    build_signal_rows,
    footer,
    inject_styles,
    panel_header,
    render_global_bar,
    render_kpi_row,
    render_next_review,
    render_signal_table,
    render_workspace_hero,
    render_workspace_tabs,
    sidebar_brand,
    sidebar_section,
)

WORKSPACE_OPTIONS = ["Overview", "Merchants", "Risk", "Registry"]

CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="IBM Plex Sans, system-ui, sans-serif", color="#7d8da8", size=11),
    margin=dict(l=6, r=6, t=24, b=6),
    height=220,
    legend=dict(
        bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e8eef4", size=10),
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="right",
        x=1,
    ),
    xaxis=dict(gridcolor="#1e2a3a", linecolor="#1e2a3a", tickfont=dict(color="#7d8da8", size=10)),
    yaxis=dict(gridcolor="#1e2a3a", linecolor="#1e2a3a", tickfont=dict(color="#7d8da8", size=10)),
    hoverlabel=dict(bgcolor="#121820", font_color="#e8eef4", bordercolor="#1e2a3a", font_size=11),
)


def apply_layout(fig: go.Figure, title: str, y_title: str = "", x_title: str = "") -> go.Figure:
    fig.update_layout(**CHART_LAYOUT, title=dict(text=title, font=dict(size=12, color="#e8eef4")))
    if y_title:
        fig.update_yaxes(title=dict(text=y_title, font=dict(size=10)))
    if x_title:
        fig.update_xaxes(title=dict(text=x_title, font=dict(size=10)))
    return fig


def pct_change(current: float, previous: float) -> float | None:
    if previous == 0:
        return None
    return (current - previous) / previous * 100


def _data_as_of_label(latest_ts) -> str:
    if latest_ts is None or (isinstance(latest_ts, float) and pd.isna(latest_ts)):
        return "—"
    try:
        return pd.Timestamp(latest_ts).strftime("%Y-%m-%d")
    except Exception:
        return str(latest_ts)[:10]


def build_investigations_table(over_limit: pd.DataFrame, dupes: pd.DataFrame, data_as_of: str) -> pd.DataFrame:
    rows: list[dict[str, str]] = []
    for _, r in over_limit.head(6).iterrows():
        rows.append(
            {
                "entity": r["user_id"],
                "signal": "Credit limit breach",
                "severity": "HIGH",
                "metric": f"€{float(r['over_by']):,.2f} over limit",
                "status": "Open",
                "updated_at": data_as_of,
            }
        )
    for _, r in dupes.head(4).iterrows():
        rows.append(
            {
                "entity": r["user_id"],
                "signal": "Near-duplicate",
                "severity": "MED",
                "metric": f"€{float(r['amount']):,.2f} · {float(r['minutes_apart']):.0f}m",
                "status": "Open",
                "updated_at": data_as_of,
            }
        )
    return pd.DataFrame(rows)


def build_dashboard_context(k, data: dict, tech) -> dict:
    """Shared metrics for workspace hero, KPIs and insights."""
    apr_spend = float(tech["april_2025_approved_spend"])
    may_spend = float(tech["may_2025_approved_spend"])
    may_vol = float(k["may_approved_spend"])
    spike_pct = pct_change(may_spend, apr_spend)
    share = may_spend / may_vol * 100 if may_vol else 0
    top_may = data["top_may"]
    top_merchant = str(top_may.iloc[0]["merchant"]) if len(top_may) else "—"
    fail_rate = float(k["failed_txns"]) / max(float(k["transactions"]), 1) * 100
    limit_breaches = int(k["over_limit_users"])
    duplicate_pairs = int(k["near_duplicate_pairs"])
    late_repayments = int(k["late_repayments"])
    compound = int(k["overlap_risk_users"])
    open_signals = limit_breaches + duplicate_pairs

    return {
        "k": k,
        "apr_spend": apr_spend,
        "may_spend": may_spend,
        "may_vol": may_vol,
        "spike_pct": spike_pct,
        "spike_label": f"+{spike_pct:.0f}% vs April" if spike_pct is not None else "—",
        "share": share,
        "concentration": "Yes" if share > 50 else "No",
        "top_merchant": top_merchant,
        "fail_rate": fail_rate,
        "limit_breaches": limit_breaches,
        "duplicate_pairs": duplicate_pairs,
        "late_repayments": late_repayments,
        "compound": compound,
        "open_signals": open_signals,
    }


def workspace_hero(page: str, ctx: dict) -> dict[str, str]:
    if page == "Overview":
        return {
            "title": "Portfolio overview",
            "subtitle": "High-level transaction volume, customer base and risk signals.",
            "badge": "Live portfolio",
            "insight": "May 2025 volume is heavily influenced by a TechMart spike.",
        }
    if page == "Merchants":
        return {
            "title": "Merchant monitoring",
            "subtitle": "Concentration, merchant spikes and abnormal spend patterns.",
            "badge": "Spike detected",
            "insight": f"TechMart Online accounts for {ctx['share']:.0f}% of May approved spend.",
        }
    if page == "Risk":
        return {
            "title": "Risk operations",
            "subtitle": "Limit breaches, duplicate transactions and late repayment monitoring.",
            "badge": f"{ctx['open_signals']} open signals",
            "insight": "Credit limit breaches and duplicate pairs should be reviewed first.",
        }
    return {
        "title": "SQL registry",
        "subtitle": "Validated golden questions and SQL-backed views.",
        "badge": "SQL verified",
        "insight": "Metrics are sourced from approved Postgres views, not LLM-generated answers.",
    }


def workspace_kpis(page: str, ctx: dict) -> list[tuple[str, str, str | None]]:
    k = ctx["k"]
    if page == "Overview":
        return [
            ("Portfolio users", f"{int(k['users']):,}", "Accounts under management"),
            (
                "Approved volume",
                f"€{float(k['approved_volume']):,.0f}",
                f"{int(k['approved_txns']):,} txns · {ctx['fail_rate']:.1f}% fail rate",
            ),
            ("May 2025 spend", f"€{ctx['may_vol']:,.0f}", "Approved transactions"),
            (
                "Open risk signals",
                f"{ctx['open_signals']}",
                f"{ctx['limit_breaches']} limit · {ctx['duplicate_pairs']} duplicates",
            ),
        ]
    if page == "Merchants":
        return [
            ("TechMart May spend", f"€{ctx['may_spend']:,.0f}", ctx["spike_label"]),
            ("TechMart share of May", f"{ctx['share']:.1f}%", "Of May approved spend"),
            ("Top merchant", ctx["top_merchant"], "May 2025 approved spend"),
            ("Concentration flag", ctx["concentration"], "Single merchant > 50% of month"),
        ]
    if page == "Risk":
        return [
            ("Limit breaches", f"{ctx['limit_breaches']:,}", "gq11 · 30-day approved spend"),
            ("Duplicate pairs", f"{ctx['duplicate_pairs']:,}", "gq12 · ≤10 min apart"),
            ("Late repayments", f"{ctx['late_repayments']:,}", "gq09 · past-due installments"),
            ("Late + limit overlap", f"{ctx['compound']:,}", "gq13 · both cohorts"),
        ]
    return [
        ("Golden views", "13", "gq01–gq13 in Postgres"),
        ("Validated questions", "13", "golden_questions_v1.md"),
        ("Pandas parity", "Pass", "Seed 42 · local CSV check"),
        ("Source of truth", "Supabase", "Postgres SQL views"),
    ]


def workspace_next_review(page: str) -> str:
    actions = {
        "Overview": "Review May spike and transaction outcome mix.",
        "Merchants": "Investigate TechMart velocity spike and concentration risk.",
        "Risk": "Prioritize users above credit limit, then inspect duplicate pairs.",
        "Registry": "Use SQL views as the trusted layer before enabling AI copilot.",
    }
    return actions[page]


def render_sidebar() -> tuple[bool, int]:
    sidebar_brand()
    sidebar_section("Controls")
    show_tables = st.toggle("Investigation tables", value=True)
    table_rows = st.select_slider("Table rows", options=[10, 15, 20, 25], value=10)
    st.caption("Pipeline: CSV → Supabase → gq views")
    return show_tables, table_rows


def page_overview(
    data: dict,
    fail_rate: float,
    signal_rows: list[dict[str, str]],
) -> None:
    render_signal_table(signal_rows, title="Portfolio signal queue")

    c1, c2 = st.columns([1.55, 1])
    with c1:
        panel_header("Transaction volume", "Daily approved spend · 90d window")
        daily = data["daily_volume"].copy()
        daily["day"] = daily["day"].astype(str)
        fig = px.area(
            daily,
            x="day",
            y="approved_spend",
            labels={"approved_spend": "€", "day": ""},
        )
        fig.update_traces(line_color=ACCENT, fillcolor="rgba(20,184,166,0.12)", line_width=1.5)
        st.plotly_chart(apply_layout(fig, "Approved spend by day", "€"), use_container_width=True)

    with c2:
        panel_header("Authorization outcomes", "Transaction status mix")
        mix = data["status_mix"]
        fig = px.bar(
            mix,
            x="count",
            y="status",
            orientation="h",
            text="count",
            color="status",
            color_discrete_map={"approved": ACCENT, "failed": DANGER, "reversed": WARN},
        )
        fig.update_traces(textposition="outside", marker_line_width=0)
        fig.update_layout(showlegend=False)
        st.plotly_chart(apply_layout(fig, "Count by status", "Count"), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        panel_header("Geographic exposure", "Approved spend by country")
        geo = data["spend_by_country"]
        fig = px.bar(geo, x="approved_spend", y="country", orientation="h", labels={"approved_spend": "€"})
        fig.update_traces(marker_color="#3b82f6", marker_line_width=0)
        st.plotly_chart(apply_layout(fig, "Spend by country", "€"), use_container_width=True)

    with c4:
        panel_header("Customer segments", "Users vs avg credit limit")
        inc = data["income_mix"]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=inc["income_band"], y=inc["users"], name="Users", marker_color="#475569"))
        fig.add_trace(
            go.Scatter(
                x=inc["income_band"],
                y=inc["avg_limit"],
                name="Avg limit",
                yaxis="y2",
                mode="lines+markers",
                line=dict(color=ACCENT, width=1.5),
                marker=dict(size=5),
            )
        )
        fig.update_layout(
            **CHART_LAYOUT,
            title=dict(text="Income band mix", font=dict(size=12, color="#e8eef4")),
            showlegend=True,
            yaxis2=dict(title="€", overlaying="y", side="right", gridcolor="#1e2a3a"),
        )
        st.plotly_chart(fig, use_container_width=True)

    panel_header("Approval rate", f"Monthly · portfolio fail rate {fail_rate:.2f}%")
    appr = data["approval_monthly"].copy()
    appr["approval_rate"] = (appr["approved"] / appr["total"] * 100).round(2)
    fig = px.line(appr, x="month", y="approval_rate", markers=True)
    fig.update_traces(line_color=ACCENT, line_width=2, marker=dict(size=5))
    st.plotly_chart(apply_layout(fig, "Approval rate (%)", "%"), use_container_width=True)


def page_merchants(
    data: dict,
    ctx: dict,
) -> None:
    may_spend = ctx["may_spend"]
    apr_spend = ctx["apr_spend"]
    spike_pct = ctx["spike_pct"]
    spike_label = ctx["spike_label"]
    share = ctx["share"]
    concentration = ctx["concentration"]

    merchant_rows = [
        {
            "severity": "HIGH" if spike_pct and spike_pct > 500 else "MED",
            "signal": "TechMart Online spike",
            "count": "1",
            "detail": f"May €{may_spend:,.0f} vs April €{apr_spend:,.0f} ({spike_label})",
            "updated": "May 2025",
        },
    ]
    if concentration == "Yes":
        merchant_rows.append(
            {
                "severity": "MED",
                "signal": "Merchant concentration",
                "count": f"{share:.0f}%",
                "detail": "TechMart exceeds 50% of May approved spend",
                "updated": "May 2025",
            }
        )
    render_signal_table(merchant_rows, title="Merchant alerts", empty_message="No merchant alerts.")

    m1, m2 = st.columns([1.5, 1])
    with m1:
        panel_header("TechMart Online", "Monthly approved spend")
        tm = data["techmart_monthly"].copy()
        tm["month"] = tm["month"].dt.strftime("%Y-%m")
        fig = go.Figure(
            go.Bar(
                x=tm["month"],
                y=tm["approved_spend"],
                marker_color=[DANGER if m == "2025-05" else "#334155" for m in tm["month"]],
            )
        )
        st.plotly_chart(apply_layout(fig, "TechMart spend", "€"), use_container_width=True)

    with m2:
        panel_header("May 2025 ranking", "Top merchants · approved")
        top = data["top_may"].iloc[::-1]
        fig = px.bar(top, x="approved_spend", y="merchant", orientation="h")
        colors = [DANGER if m == "TechMart Online" else "#475569" for m in top["merchant"]]
        fig.update_traces(marker_color=colors, marker_line_width=0)
        st.plotly_chart(apply_layout(fig, "Top merchants", "€"), use_container_width=True)


def page_risk(
    data: dict,
    show_tables: bool,
    table_rows: int,
    signal_rows: list[dict[str, str]],
    data_as_of: str,
) -> None:
    render_signal_table(signal_rows, title="Risk signal queue")

    flagged = build_investigations_table(data["over_limit"], data["dupes"], data_as_of)
    if not flagged.empty:
        panel_header("Flagged entities", "Top limit breaches and near-duplicates for review")
        st.dataframe(
            flagged,
            hide_index=True,
            use_container_width=True,
            height=min(220, 38 + 32 * len(flagged)),
            column_config={
                "entity": "Entity",
                "signal": "Signal",
                "severity": "Severity",
                "metric": "Metric",
                "status": "Status",
                "updated_at": "Updated",
            },
        )

    if show_tables:
        t1, t2 = st.columns(2)
        over = data["over_limit"]
        dupes = data["dupes"]
        with t1:
            panel_header("Limit breach register", f"{len(over)} rows · top {table_rows}")
            st.dataframe(
                over.head(table_rows),
                use_container_width=True,
                hide_index=True,
                height=min(360, 32 * table_rows + 36),
                column_config={
                    "user_id": st.column_config.TextColumn("User", width="medium"),
                    "approved_spend_30d": st.column_config.NumberColumn("30d spend", format="€%.2f"),
                    "credit_limit": st.column_config.NumberColumn("Limit", format="€%.2f"),
                    "over_by": st.column_config.NumberColumn("Over by", format="€%.2f"),
                },
            )
        with t2:
            panel_header("Duplicate investigation queue", f"{len(dupes)} sample rows")
            st.dataframe(
                dupes.head(table_rows),
                use_container_width=True,
                hide_index=True,
                height=min(360, 32 * table_rows + 36),
                column_config={
                    "minutes_apart": st.column_config.NumberColumn("Δ min", format="%.1f"),
                    "amount": st.column_config.NumberColumn("Amount", format="€%.2f"),
                },
            )

    panel_header("Repayment status", "Installment ledger distribution")
    rep = data["repayments"]
    fig = px.bar(rep, x="status", y="count", color="status", color_discrete_map={
        "paid": ACCENT, "late": WARN, "missed": DANGER,
    })
    fig.update_layout(showlegend=False)
    st.plotly_chart(apply_layout(fig, "Repayment count", "Count"), use_container_width=True)


def page_registry(data: dict, k, fail_rate: float) -> None:
    registry_rows = [
        {
            "severity": "INFO",
            "signal": "Golden SQL views",
            "count": "13",
            "detail": "gq01–gq13 materialized in Postgres",
            "updated": "Seed 42",
        },
        {
            "severity": "INFO",
            "signal": "Pandas parity",
            "count": "Pass",
            "detail": "run_golden_pandas.sh --check",
            "updated": "Local CSVs",
        },
    ]
    render_signal_table(registry_rows, title="Validation status", empty_message="No registry items.")

    panel_header("Golden KPI snapshot", "Materialized golden views · read-only")
    st.dataframe(
        data["golden_snapshot"],
        use_container_width=True,
        hide_index=True,
        column_config={"metric": "Metric", "value": st.column_config.TextColumn("Value")},
    )

    panel_header("System context", "Architecture & runbooks")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            f"""
            | Layer | Function |
            |-------|----------|
            | Generator | Seed-42 synthetic CSVs |
            | Supabase | Postgres system of record |
            | `gq*` views | Versioned SQL metrics |
            | Console | Ops visualization |

            **Transaction failure rate:** {fail_rate:.2f}%  
            **Late repayment rate:** {float(k['late_repayments']) / max(float(k['users']), 1) * 100:.2f}%
            """
        )
    with c2:
        with st.expander("Analyst runbooks"):
            st.markdown(
                """
                1. **TechMart spike** — merchant velocity, refunds, device fingerprint.
                2. **Limit breach** — freeze spend, collections handoff.
                3. **Near-duplicate** — card-testing or replay check.
                4. **Late + limit overlap** — escalate when gq13 matches.
                """
            )


def main() -> None:
    st.set_page_config(
        page_title="SpendGuard Console",
        page_icon="🛡️",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_styles()

    refreshed_at = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")

    try:
        data = load_dashboard_data()
    except ValueError as exc:
        st.error(str(exc))
        st.info("Fix `.env` (see `.env.example`), then run `./run_dashboard.sh` again.")
        st.stop()
    except Exception as exc:
        st.error("Could not load dashboard data. Check `.env` and run `./run_golden.sh --apply-views`.")
        st.exception(exc)
        st.stop()

    k = data["kpis"].iloc[0]
    tech = data["techmart_compare"].iloc[0]

    data_as_of = _data_as_of_label(k.get("latest_txn_ts"))
    ctx = build_dashboard_context(k, data, tech)

    show_tables, table_rows = render_sidebar()

    if render_global_bar(data_as_of=data_as_of, refreshed_at=refreshed_at):
        st.cache_data.clear()
        st.rerun()

    page = render_workspace_tabs(WORKSPACE_OPTIONS)
    st.divider()

    hero = workspace_hero(page, ctx)
    render_workspace_hero(**hero)
    render_kpi_row(workspace_kpis(page, ctx))
    render_next_review(workspace_next_review(page))
    st.divider()

    signal_rows = build_signal_rows(
        ctx["limit_breaches"],
        ctx["duplicate_pairs"],
        ctx["late_repayments"],
        ctx["compound"],
        refreshed_at,
    )

    if page == "Overview":
        page_overview(data, ctx["fail_rate"], signal_rows)
    elif page == "Merchants":
        page_merchants(data, ctx)
    elif page == "Risk":
        page_risk(data, show_tables, table_rows, signal_rows, data_as_of)
    else:
        page_registry(data, k, ctx["fail_rate"])

    footer()


if __name__ == "__main__":
    main()
