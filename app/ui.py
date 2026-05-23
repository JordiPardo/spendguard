"""Shared UI helpers — native Streamlit only for content; CSS for density only."""

from __future__ import annotations

import pandas as pd
import streamlit as st

ACCENT = "#14b8a6"
WARN = "#d97706"
DANGER = "#dc2626"
CONSOLE_VERSION = "2.2"

CUSTOM_CSS = """
<style>
.block-container {
    padding-top: 0.35rem;
    padding-bottom: 1rem;
    max-width: 1360px;
}
[data-testid="stHeading"] h1,
[data-testid="stHeading"] h2,
[data-testid="stHeading"] h3 {
    font-size: 1.45rem !important;
    font-weight: 600 !important;
    color: #e8eef4 !important;
    letter-spacing: -0.01em;
    margin-bottom: 0.1rem !important;
}
motion div[data-testid="stMetric"] {
    background: #121820;
    border: 1px solid #1e2a3a;
    border-radius: 4px;
    padding: 0.35rem 0.55rem;
}
motion div[data-testid="stMetric"] label {
    font-size: 0.72rem !important;
    color: #7d8da8 !important;
    letter-spacing: 0.02em;
    text-transform: none !important;
}
motion div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    font-size: 1.15rem !important;
    font-weight: 600 !important;
    color: #e8eef4 !important;
}
motion div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
    font-size: 0.68rem !important;
    color: #7d8da8 !important;
}
div[data-testid="stSidebar"] {
    border-right: 1px solid #1e2a3a;
}
div[data-testid="stDataFrame"] {
    border: 1px solid #1e2a3a;
    border-radius: 4px;
    font-size: 0.8rem;
}
motion div[data-testid="stPlotlyChart"] {
    border: 1px solid #1e2a3a;
    border-radius: 4px;
    padding: 0.15rem;
}
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
</style>
"""


def inject_styles() -> None:
    st.markdown(CUSTOM_CSS.replace("motion ", ""), unsafe_allow_html=True)


def render_global_bar(*, data_as_of: str, refreshed_at: str) -> bool:
    """Minimal global metadata line + refresh. Returns True if refresh clicked."""
    meta_col, btn_col = st.columns([6, 0.7])
    with meta_col:
        st.caption(
            f"Postgres live · Synthetic data · Seed 42 · "
            f"Data as of **{data_as_of}** · Last refreshed **{refreshed_at}**"
        )
    with btn_col:
        return st.button("Refresh", type="secondary", use_container_width=True, help="Reload from Supabase")


def render_workspace_tabs(options: list[str], key: str = "workspace") -> str:
    """Horizontal segmented workspace selector in the main area."""
    selected = st.segmented_control(
        "Workspace",
        options,
        default=options[0],
        label_visibility="collapsed",
        key=key,
    )
    return selected or options[0]


def render_workspace_hero(*, title: str, subtitle: str, badge: str, insight: str) -> None:
    """Above-the-fold workspace identity: title, subtitle, status badge, insight."""
    title_col, badge_col = st.columns([5, 1.2])
    with title_col:
        st.header(title)
        st.markdown(subtitle)
    with badge_col:
        st.markdown("**Status**")
        st.markdown(f"**{badge}**")
    st.caption(insight)
    st.markdown("")


def render_next_review(action: str) -> None:
    """Compact primary-action panel near the top of each workspace."""
    st.info(f"**Next review:** {action}")


def render_kpi_row(items: list[tuple[str, str, str | None]]) -> None:
    cols = st.columns(len(items))
    for col, (label, value, extra) in zip(cols, items, strict=True):
        col.metric(label, value, delta=extra, delta_color="off")
    st.markdown("")


def panel_header(title: str, meta: str = "") -> None:
    line = f"**{title}**"
    if meta:
        line += f"  \n_{meta}_"
    st.markdown(line)


def render_signal_table(
    rows: list[dict[str, str]],
    *,
    title: str = "Open signals",
    empty_message: str = "No open signals in this workspace.",
) -> None:
    """Main-area compact signal table (severity · signal · count · detail · updated)."""
    panel_header(title, "Prioritized items for this workspace")
    if not rows:
        st.caption(empty_message)
        return
    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True,
        height=min(160, 40 + 36 * len(rows)),
        column_config={
            "severity": st.column_config.TextColumn("Severity", width="small"),
            "signal": st.column_config.TextColumn("Signal", width="medium"),
            "count": st.column_config.TextColumn("Count", width="small"),
            "detail": st.column_config.TextColumn("Detail", width="large"),
            "updated": st.column_config.TextColumn("Updated", width="small"),
        },
    )


def build_signal_rows(
    limit_breaches: int,
    duplicate_pairs: int,
    late_repayments: int,
    compound: int,
    updated_label: str,
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    if limit_breaches > 0:
        rows.append(
            {
                "severity": "HIGH",
                "signal": "Credit limit breach",
                "count": str(limit_breaches),
                "detail": "30-day approved spend exceeds credit limit",
                "updated": updated_label,
            }
        )
    if duplicate_pairs > 0:
        rows.append(
            {
                "severity": "MED",
                "signal": "Near-duplicate transactions",
                "count": str(duplicate_pairs),
                "detail": "Same user, merchant, amount within 10 minutes",
                "updated": updated_label,
            }
        )
    if late_repayments > 0:
        rows.append(
            {
                "severity": "MED",
                "signal": "Late repayment",
                "count": str(late_repayments),
                "detail": "Past-due installment ledger entries",
                "updated": updated_label,
            }
        )
    if compound > 0:
        rows.append(
            {
                "severity": "HIGH",
                "signal": "Late + limit overlap",
                "count": str(compound),
                "detail": "Users in both late repayment and limit-breach cohorts",
                "updated": updated_label,
            }
        )
    return rows


def sidebar_section(title: str) -> None:
    st.caption(title.upper())


def sidebar_brand() -> None:
    st.markdown("**SpendGuard Console**")
    st.caption(f"SQL views · Supabase · v{CONSOLE_VERSION}")


def footer() -> None:
    st.caption(f"Synthetic portfolio · Not production · Console v{CONSOLE_VERSION}")


def section(title: str, subtitle: str = "") -> None:
    panel_header(title, subtitle)


def alert_box(title: str, body: str, level: str = "warn") -> None:
    sev = {"critical": "HIGH", "warn": "MED", "info": "LOW"}.get(level, "MED")
    st.caption(f"**{sev}** · {title} — {body}")


def render_hero() -> None:
    pass
