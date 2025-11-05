"""
Monitoring Page Module for Windows System Scanner Pro

This module provides the Streamlit page for real-time system monitoring
using fragments for non-blocking updates.
"""

import streamlit as st
import pandas as pd
import logging
from datetime import datetime
import plotly.graph_objs as go
from typing import Dict, Any, List
import sys
import os

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

logger = logging.getLogger("windows_scanner")

# Import monitoring scanner
try:
    from src.core_logic.monitoring_scanner import MonitoringScanner
    MONITORING_AVAILABLE = True
    logger.info("Successfully imported MonitoringScanner for monitoring_page.")
except ImportError as e:
    logger.error(f"Failed to import MonitoringScanner: {e}", exc_info=True)
    MONITORING_AVAILABLE = False
    MonitoringScanner = None


def init_monitoring_session_state():
    """Initialize monitoring-related session state variables."""
    if "monitoring_scanner" not in st.session_state:
        if MONITORING_AVAILABLE and callable(MonitoringScanner):
            st.session_state.monitoring_scanner = MonitoringScanner()
            logger.info("MonitoringScanner instance created in session state")
        else:
            st.session_state.monitoring_scanner = None
            logger.warning("MonitoringScanner not available - using None placeholder")

    defaults = {
        "monitoring_active": False,
        "monitoring_latest_metrics": {},
        "monitoring_history": [],
        "monitoring_process_data": []
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

def display_real_time_metrics(metrics: Dict[str, Any]):
    """Display current metrics in a dashboard format."""
    st.subheader("📊 Current System Metrics")
    
    cols = st.columns(4)
    cols[0].metric("CPU Usage", f"{metrics.get('cpu_usage_percent', 0):.1f}%")
    cols[1].metric("Memory Usage", f"{metrics.get('memory_usage_percent', 0):.1f}%")
    cols[2].metric("Disk Usage", f"{metrics.get('disk_usage_percent', 0):.1f}%")

    timestamp = metrics.get("timestamp", "")
    if timestamp:
        try:
            dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            cols[3].caption(f"Last updated: {dt.strftime('%H:%M:%S')}")
        except Exception:
            cols[3].caption("Last updated: N/A")

def display_metrics_charts(history: List[Dict[str, Any]]):
    """Display historical metrics using Plotly charts."""
    st.subheader("📈 Historical Trends")

    if len(history) < 2:
        st.info("Collecting more data points to display trends...")
        return

    df = pd.DataFrame(history)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['cpu_usage_percent'], mode='lines', name='CPU %'))
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['memory_usage_percent'], mode='lines', name='Memory %'))
    
    fig.update_layout(
        title="CPU and Memory Usage Over Time",
        xaxis_title="Time",
        yaxis_title="Usage (%)",
        legend_title="Metric",
        height=300,
        margin=dict(l=20, r=20, t=40, b=20)
    )
    st.plotly_chart(fig, use_container_width=True)

def display_process_table(process_data: List[Dict[str, Any]]):
    """Display top resource-consuming processes."""
    st.subheader("⚙️ Top Processes")

    if not process_data:
        st.info("No process data collected yet.")
        return
        
    df = pd.DataFrame(process_data)
    # FIX: Rename only the columns that exist in the collected data
    df = df.rename(columns={
        "name": "Process Name",
        "memory_usage_mb": "Memory (MB)"
    })
    
    # FIX: Select only the columns that exist to prevent the KeyError
    st.dataframe(df[['Process Name', 'pid', 'Memory (MB)']], use_container_width=True, hide_index=True)

def monitoring_page():
    st.title("🌡️ System Monitoring")
    st.write("Real-time system performance monitoring with configurable intervals.")
    init_monitoring_session_state()

    if not MONITORING_AVAILABLE:
        st.error("❌ Monitoring functionality is not available. Check logs for import errors.")
        return

    # --- TEMPORARY FIX UI ---
    col1, col2 = st.columns(2)
    with col1:
        if not st.session_state.get("monitoring_active", False):
            if st.button("🚀 Start Monitoring", type="primary", use_container_width=True):
                st.session_state.monitoring_active = True
                st.rerun()
        else:
            if st.button("🛑 Stop Monitoring", use_container_width=True):
                st.session_state.monitoring_active = False
                st.rerun()
    with col2:
        default_interval = 10
        st.info(f"Refresh Interval: {default_interval} seconds (default)")
    st.markdown("---")
    # --- END TEMPORARY FIX UI ---
    
    @st.fragment(run_every=default_interval)
    def monitoring_fragment_temporary():
        """This fragment contains the logic to fetch and display data."""
        scanner = st.session_state.monitoring_scanner
        
        metrics = st.session_state.get('monitoring_latest_metrics', {})
        history = st.session_state.get('monitoring_history', [])
        process_data = st.session_state.get('monitoring_process_data', [])

        if scanner:
            result = scanner.get_current_metrics()

            if isinstance(result, (list, tuple)) and len(result) == 3:
                metrics, history, process_data = result
                st.session_state.monitoring_latest_metrics = metrics
                st.session_state.monitoring_history = history
                st.session_state.monitoring_process_data = process_data
            else:
                logger.warning(f"MonitoringScanner.get_current_metrics() returned an unexpected value: {result}.")
        
        display_real_time_metrics(metrics)
        display_metrics_charts(history)
        display_process_table(process_data)

    if st.session_state.get("monitoring_active", False):
        st.success("Monitoring is active. System metrics are being collected in real-time.")
        monitoring_fragment_temporary()
    else:
        st.info("▶️ Click 'Start Monitoring' to begin.")