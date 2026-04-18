"""
🦊 k8s Fox Dashboard - Streamlit dashboard for k8sGPT analysis results.
Connects to a k8sGPT backend, displays analysis results with fox-themed UI.
"""

import streamlit as st
import requests
import json
import os
from datetime import datetime, timedelta

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="🦊 k8s Fox Dashboard",
    page_icon="🦊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Fox-themed custom CSS ───────────────────────────────────────────────────
FOX_CSS = """
<style>
[data-testid="stHeader"] { background-color: #ff6b0010; }
.main .block-container { max-width: 1400px; }
.stMetric { background: linear-gradient(135deg, #fff3e6 0%, #ffe0b2 100%); border-radius: 12px; padding: 16px; border: 1px solid #ffb74d; }
.stMetric label { color: #e65100 !important; font-weight: 700 !important; }
.stMetric .css-1lcb4c0 { color: #ff6f00 !important; }
[data-testid="stDataFrame"] { border-radius: 12px; }
.sidebar .css-1d391kg { background-color: #fff3e0; }
.sidebar h2 { color: #e65100; }
.dashboard-card {
    background: white; border-radius: 12px; padding: 20px; margin-bottom: 16px;
    box-shadow: 0 2px 8px rgba(255,107,0,0.12); border-left: 4px solid #ff6b00;
}
fox-title {
    font-size: 2rem; color: #e65100; font-weight: 800;
    text-shadow: 2px 2px 4px rgba(255,107,0,0.2);
}
fox-subtitle { font-size: 1.1rem; color: #bf360c; }
.status-healthy { color: #2e7d32; font-weight: 700; }
.status-warning { color: #f57f17; font-weight: 700; }
.status-unhealthy { color: #c62828; font-weight: 700; }
</style>
"""
st.markdown(FOX_CSS, unsafe_allow_html=True)

# ── Configuration helpers ────────────────────────────────────────────────────
DEFAULT_K8SGPT_URL = os.environ.get("K8SGPT_URL", "http://localhost:8080")
DEFAULT_CLUSTER_NAME = os.environ.get("CLUSTER_NAME", "fox-cluster")


def get_k8sgpt_url():
    return st.sidebar.text_input("🦊 k8sGPT Backend URL", value=DEFAULT_K8SGPT_URL, key="k8sgpt_url")


def get_filters():
    with st.sidebar.expander("🔍 Filters"):
        filters = {}
        filters["integration"] = st.text_input("Integration", "all", help="e.g. prometheus, datadog, all")
        filters["exclude"] = st.text_input("Exclude", "", help="Comma-separated integrations to exclude")
        filters["namespace"] = st.text_input("Namespace", "", help="Filter by Kubernetes namespace")
        filters["detail"] = st.checkbox("Include details", value=True)
    return filters


# ── API helpers ──────────────────────────────────────────────────────────────
def call_k8sgpt(url, endpoint, params=None):
    """Call k8sGPT API and return parsed JSON."""
    try:
        resp = requests.get(f"{url}{endpoint}", params=params or {}, timeout=15)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {"error": f"Cannot connect to k8sGPT at {url}. Is it running?"}
    except requests.exceptions.Timeout:
        return {"error": f"Request to {url} timed out."}
    except Exception as e:
        return {"error": f"Error: {str(e)}"}


def get_analyses(url, filters):
    """Fetch k8sGPT analysis results."""
    params = {}
    if filters.get("integration") and filters["integration"] != "all":
        params["integration"] = filters["integration"]
    if filters.get("exclude"):
        params["exclude"] = filters["exclude"]
    if filters.get("namespace"):
        params["namespace"] = filters["namespace"]
    return call_k8sgpt(url, "/v1/analyze", params=params)


def get_health(url):
    """Fetch cluster health status."""
    return call_k8sgpt(url, "/v1/health")


def get_history(url, limit=10):
    """Fetch historical analysis results."""
    params = {"limit": limit}
    return call_k8sgpt(url, "/v1/history", params=params)


# ── UI Components ────────────────────────────────────────────────────────────
def render_fox_header():
    """Render the fox-themed dashboard header."""
    st.markdown("<fox-title>🦊 k8s Fox Dashboard</fox-title>", unsafe_allow_html=True)
    st.markdown(
        "<fox-subtitle>Your k8sGPT results, but make them fox-ified 🦊🔥</fox-subtitle>",
        unsafe_allow_html=True,
    )
    st.markdown("---")


def render_health_metrics(health_data):
    """Render health status using st.metric."""
    if "error" in health_data:
        st.error(f"⚠️ {health_data['error']}")
        return

    st.subheader("🏥 Cluster Health Status")

    # Determine overall health
    components = health_data.get("components", [])
    healthy_count = sum(1 for c in components if c.get("status") == "healthy")
    total = len(components) if components else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("🟢 Healthy", healthy_count, delta=None)
    col2.metric("🟡 Warnings", total - healthy_count, delta=None)
    col3.metric("📊 Components", total)
    col4.metric("🦊 Cluster", DEFAULT_CLUSTER_NAME)

    if components:
        st.markdown("**Component Details:**")
        rows = []
        for comp in components:
            status = comp.get("status", "unknown")
            icon = {"healthy": "🟢", "unhealthy": "🔴", "warning": "🟡"}.get(status, "⚪")
            status_class = f"status-{status}"
            rows.append({
                "Component": comp.get("name", "N/A"),
                "Status": f'<span class="{status_class}">{icon} {status.upper()}</span>',
                "Details": comp.get("details", ""),
            })
        st.dataframe(
            rows,
            use_container_width=True,
            column_config={
                "Status": st.column_config.HTMLColumnConfig("Status", help="Health status"),
                "Details": st.column_config.Column("Details", width="large"),
            },
            hide_index=True,
        )


def render_analysis_results(analysis_data):
    """Render analysis results in tables and metrics."""
    if "error" in analysis_data:
        st.error(f"⚠️ {analysis_data['error']}")
        return

    results = analysis_data.get("result", [])
    if not results:
        st.info("🦊 No analysis results found. The cluster looks like a well-behaved fox!")
        return

    st.subheader("🦊 Analysis Results")

    # Summary metrics
    errors = sum(1 for r in results if r.get("status") == "error")
    warnings = sum(1 for r in results if r.get("status") == "warning")
    clean = sum(1 for r in results if r.get("status") == "clean")
    total = len(results)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("🔴 Errors", errors)
    col2.metric("🟡 Warnings", warnings)
    col3.metric("🟢 Clean", clean)
    col4.metric("📋 Total Issues", total)

    # Detailed dataframe
    rows = []
    for r in results:
        status = r.get("status", "unknown")
        icon_map = {"error": "🔴", "warning": "🟡", "clean": "🟢"}
        icon = icon_map.get(status, "⚪")
        rows.append({
            "Status": f'{icon} {status.upper()}',
            "Kubernetes Object": r.get("kind", "N/A") + " / " + r.get("name", "N/A"),
            "Error": r.get("error", {}).get("message", "N/A") if r.get("error") else "N/A",
            "Health Check": r.get("healthcheck", "N/A"),
            "Integrations": ", ".join(r.get("integrations", [])) or "N/A",
        })

    st.dataframe(
        rows,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Status": st.column_config.Column("Status", width="medium"),
            "Kubernetes Object": st.column_config.Column("K8s Object", width="medium"),
            "Error": st.column_config.Column("Issue", width="large"),
        },
    )

    # Detailed view per result
    if results and st.checkbox("🔎 Show detailed analysis (with AI explanations)"):
        for i, r in enumerate(results):
            with st.expander(f"🦊 #{i+1}: {r.get('kind', 'N/A')} / {r.get('name', 'N/A')}"):
                st.write(f"**Status:** {r.get('status', 'unknown').upper()}")
                st.write(f"**Kubernetes Object:** {r.get('kind', 'N/A')} / {r.get('name', 'N/A')}")
                if r.get("error"):
                    st.warning(f"**Issue:** {r['error'].get('message', 'N/A')}")
                if r.get("details"):
                    st.info(f"**Details:** {r['details']}")
                st.write(f"**Health Check:** {r.get('healthcheck', 'N/A')}")
                st.write(f"**Integrations:** {', '.join(r.get('integrations', [])) or 'N/A'}")


def render_historical_results(history_data):
    """Render historical analysis results."""
    if "error" in history_data:
        st.error(f"⚠️ {history_data['error']}")
        return

    history = history_data.get("result", [])
    if not history:
        st.info("🦊 No historical results available yet.")
        return

    st.subheader("📜 Historical Analysis")

    rows = []
    for entry in history:
        results = entry.get("results", [])
        errors = sum(1 for r in results if r.get("status") == "error")
        warnings = sum(1 for r in results if r.get("status") == "warning")
        ts = entry.get("timestamp", "N/A")
        if isinstance(ts, (int, float)):
            ts = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
        rows.append({
            "Timestamp": ts,
            "Errors": errors,
            "Warnings": warnings,
            "Total": len(results),
            "Status": "🔴" if errors > 0 else "🟡" if warnings > 0 else "🟢",
        })

    st.dataframe(
        rows,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Timestamp": st.column_config.Column("Time", width="medium"),
            "Status": st.column_config.Column("Health", width="small"),
        },
    )

    # Trend chart using st.metric for visual trend
    st.markdown("**📈 Trend Overview**")
    if len(rows) > 1:
        col1, col2, col3 = st.columns(3)
        latest_errors = rows[-1]["Errors"] if rows else 0
        prev_errors = rows[-2]["Errors"] if len(rows) >= 2 else 0
        col1.metric("🔴 Latest Errors", latest_errors, delta=latest_errors - prev_errors)

        latest_warnings = rows[-1]["Warnings"] if rows else 0
        prev_warnings = rows[-2]["Warnings"] if len(rows) >= 2 else 0
        col2.metric("🟡 Latest Warnings", latest_warnings, delta=latest_warnings - prev_warnings)

        col3.metric("📋 Total Records", len(rows))

    # Per-time-slot breakdown
    st.markdown("**🔍 Breakdown by Time Slot:**")
    for entry in reversed(history[-5:]):
        with st.expander(f"🦊 {entry.get('timestamp', 'N/A')}"):
            for res in entry.get("results", []):
                status = res.get("status", "unknown")
                icon = {"error": "🔴", "warning": "🟡", "clean": "🟢"}.get(status, "⚪")
                st.write(f"- {icon} **{res.get('kind', 'N/A')}** / {res.get('name', 'N/A')}: {status}")
                if res.get("error"):
                    st.caption(f"  ↳ {res['error'].get('message', '')}")


def render_fox_sidebar():
    """Render fox-themed sidebar."""
    st.sidebar.markdown("🦊 **k8s Fox Dashboard**")
    st.sidebar.markdown("---")
    st.sidebar.info(
        "🦊 *Your k8sGPT results, but make them fox-ified!*\n\n"
        "This dashboard connects to a k8sGPT backend and "
        "presents cluster health and analysis results with a fox-themed UI."
    )
    st.sidebar.markdown("---")

    with st.sidebar.expander("🦊 About"):
        st.markdown(
            """
            ### 🦊 k8s Fox Dashboard
            - Connects to **k8sGPT** for AI-powered Kubernetes analysis
            - Displays results in **tables, metrics, and dashboards**
            - Tracks **historical results** for trend analysis
            - Fox-themed UI with 🦊🔥

            **Config:**
            - Set `K8SGPT_URL` env var or use the sidebar input
            - Set `CLUSTER_NAME` env var for your cluster name
            """
        )

    st.sidebar.markdown("---")
    st.sidebar.caption("🦊 Built with Streamlit & k8sGPT")


# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    """Main entry point for the k8s Fox Dashboard."""
    render_fox_header()
    render_fox_sidebar()

    # Sidebar controls
    k8sgpt_url = get_k8sgpt_url()
    filters = get_filters()

    # Refresh button
    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 Refresh Dashboard", type="primary"):
        st.rerun()

    # Main content columns
    col_main, col_side = st.columns([4, 1])

    with col_main:
        # Cluster health
        st.markdown('<div class="dashboard-card">', unsafe_allow_html=True)
        health_data = get_health(k8sgpt_url)
        render_health_metrics(health_data)
        st.markdown('</div>', unsafe_allow_html=True)

        # Analysis results
        st.markdown('<div class="dashboard-card">', unsafe_allow_html=True)
        analysis_data = get_analyses(k8sgpt_url, filters)
        render_analysis_results(analysis_data)
        st.markdown('</div>', unsafe_allow_html=True)

        # Historical results
        st.markdown('<div class="dashboard-card">', unsafe_allow_html=True)
        history_data = get_history(k8sgpt_url)
        render_historical_results(history_data)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_side:
        # Quick stats sidebar panel
        st.markdown("### 📊 Quick Stats")
        st.metric("🦊 Fox Status", "Active")
        st.metric("🔗 k8sGPT", "Connected" if "error" not in get_health(k8sgpt_url) else "Disconnected")

        if st.button("🦊 Run Analysis"):
            with st.spinner("🦊 Analyzing cluster..."):
                result = get_analyses(k8sgpt_url, filters)
            st.success("✅ Analysis complete!")
            render_analysis_results(result)


if __name__ == "__main__":
    main()
