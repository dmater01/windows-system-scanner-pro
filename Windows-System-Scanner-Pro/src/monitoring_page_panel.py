"""
Monitoring Page Module for Windows System Scanner Pro (Panel Version)

This module provides the Panel page for real-time system monitoring
using periodic callbacks for non-blocking updates.
"""

import panel as pn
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
    logger.info("Successfully imported MonitoringScanner for monitoring_page_panel.")
except ImportError as e:
    logger.error(f"Failed to import MonitoringScanner: {e}", exc_info=True)
    MONITORING_AVAILABLE = False
    MonitoringScanner = None


class MonitoringDashboard(pn.viewable.Viewer):
    """
    Real-time monitoring dashboard using Panel.

    This class creates a dashboard that updates periodically to show
    system metrics, historical trends, and process information.
    """

    def __init__(self, **params):
        super().__init__(**params)

        # Initialize monitoring scanner
        if MONITORING_AVAILABLE and callable(MonitoringScanner):
            self.scanner = MonitoringScanner()
            logger.info("MonitoringScanner instance created")
        else:
            self.scanner = None
            logger.warning("MonitoringScanner not available")

        # State
        self.monitoring_active = False
        self.latest_metrics = {}
        self.history = []
        self.process_data = []
        self.target = 'localhost'
        self.interval_seconds = 10

        # UI Components
        self._create_widgets()

        # Periodic callback reference
        self._periodic_callback = None

    def _create_widgets(self):
        """Create dashboard widgets."""

        # Metric indicators
        self.cpu_indicator = pn.indicators.Number(
            name='CPU Usage',
            value=0,
            format='{value:.1f}%',
            colors=[(50, 'green'), (80, 'orange'), (100, 'red')],
            width=200
        )

        self.memory_indicator = pn.indicators.Number(
            name='Memory Usage',
            value=0,
            format='{value:.1f}%',
            colors=[(50, 'green'), (80, 'orange'), (100, 'red')],
            width=200
        )

        self.disk_indicator = pn.indicators.Number(
            name='Disk Usage',
            value=0,
            format='{value:.1f}%',
            colors=[(70, 'green'), (90, 'orange'), (100, 'red')],
            width=200
        )

        self.timestamp_text = pn.pane.Markdown(
            "**Last updated:** N/A",
            sizing_mode='stretch_width'
        )

        # Charts (placeholder)
        self.metrics_chart = pn.pane.Plotly(
            self._create_empty_chart(),
            sizing_mode='stretch_width',
            height=300
        )

        # Process table
        self.process_table = pn.widgets.Tabulator(
            pd.DataFrame(),
            name='Top Processes',
            disabled=True,
            sizing_mode='stretch_width',
            page_size=10,
            pagination='local'
        )

    def _create_empty_chart(self):
        """Create an empty placeholder chart."""
        fig = go.Figure()
        fig.update_layout(
            title="CPU and Memory Usage Over Time",
            xaxis_title="Time",
            yaxis_title="Usage (%)",
            height=300,
            margin=dict(l=40, r=20, t=40, b=30)
        )
        fig.add_annotation(
            text="Collecting data...",
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16)
        )
        return fig

    def _update_metrics(self):
        """Update dashboard with latest metrics."""
        if not self.scanner:
            return

        try:
            result = self.scanner.get_current_metrics()

            if isinstance(result, (list, tuple)) and len(result) == 3:
                metrics, history, process_data = result
                self.latest_metrics = metrics
                self.history = history
                self.process_data = process_data

                # Update indicators
                self.cpu_indicator.value = metrics.get('cpu_usage_percent', 0)
                self.memory_indicator.value = metrics.get('memory_usage_percent', 0)
                self.disk_indicator.value = metrics.get('disk_usage_percent', 0)

                # Update timestamp
                timestamp = metrics.get("timestamp", "")
                if timestamp:
                    try:
                        dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                        self.timestamp_text.object = f"**Last updated:** {dt.strftime('%H:%M:%S')}"
                    except Exception:
                        self.timestamp_text.object = "**Last updated:** N/A"

                # Update chart
                if len(history) >= 2:
                    self._update_chart(history)

                # Update process table
                if process_data:
                    self._update_process_table(process_data)

            else:
                logger.warning(f"MonitoringScanner.get_current_metrics() returned unexpected value: {result}")

        except Exception as e:
            logger.error(f"Error updating metrics: {e}", exc_info=True)

    def _update_chart(self, history: List[Dict[str, Any]]):
        """Update the metrics chart with historical data."""
        try:
            df = pd.DataFrame(history)
            df['timestamp'] = pd.to_datetime(df['timestamp'])

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df['timestamp'],
                y=df['cpu_usage_percent'],
                mode='lines',
                name='CPU %',
                line=dict(color='#1E88E5')
            ))
            fig.add_trace(go.Scatter(
                x=df['timestamp'],
                y=df['memory_usage_percent'],
                mode='lines',
                name='Memory %',
                line=dict(color='#FFA726')
            ))

            fig.update_layout(
                title="CPU and Memory Usage Over Time",
                xaxis_title="Time",
                yaxis_title="Usage (%)",
                legend_title="Metric",
                height=300,
                margin=dict(l=40, r=20, t=40, b=30)
            )

            self.metrics_chart.object = fig

        except Exception as e:
            logger.error(f"Error updating chart: {e}", exc_info=True)

    def _update_process_table(self, process_data: List[Dict[str, Any]]):
        """Update the process table with current data."""
        try:
            df = pd.DataFrame(process_data)

            # Rename columns for display
            df = df.rename(columns={
                "name": "Process Name",
                "pid": "PID",
                "memory_usage_mb": "Memory (MB)"
            })

            # Select columns to display
            if not df.empty:
                display_cols = ['Process Name', 'PID', 'Memory (MB)']
                available_cols = [col for col in display_cols if col in df.columns]
                if available_cols:
                    self.process_table.value = df[available_cols]
                else:
                    self.process_table.value = df

        except Exception as e:
            logger.error(f"Error updating process table: {e}", exc_info=True)

    def configure_monitoring(self, target: str, username: str = None,
                           password: str = None, domain: str = None,
                           interval_seconds: int = 10):
        """Configure monitoring parameters."""
        self.target = target
        self.interval_seconds = interval_seconds

        if self.scanner:
            self.scanner.configure_target(
                target=target,
                username=username,
                password=password,
                domain=domain
            )

    def start_monitoring(self):
        """Start periodic monitoring updates."""
        if self._periodic_callback:
            # Already running
            return

        # Create periodic callback
        self._periodic_callback = pn.state.add_periodic_callback(
            self._update_metrics,
            period=self.interval_seconds * 1000  # Convert to milliseconds
        )

        self.monitoring_active = True

        # Initial update
        self._update_metrics()

    def stop_monitoring(self):
        """Stop periodic monitoring updates."""
        if self._periodic_callback:
            self._periodic_callback.stop()
            self._periodic_callback = None

        self.monitoring_active = False

    def __panel__(self):
        """Return the Panel layout."""
        return pn.Column(
            pn.pane.Markdown("# 🌡️ System Monitoring"),
            pn.pane.Markdown("Real-time system performance monitoring with configurable intervals."),
            pn.layout.Divider(),
            pn.pane.Markdown("## 📊 Current System Metrics"),
            pn.Row(
                self.cpu_indicator,
                self.memory_indicator,
                self.disk_indicator,
                self.timestamp_text,
                sizing_mode='stretch_width'
            ),
            pn.layout.Divider(),
            pn.pane.Markdown("## 📈 Historical Trends"),
            self.metrics_chart,
            pn.layout.Divider(),
            pn.pane.Markdown("## ⚙️ Top Processes"),
            self.process_table,
            sizing_mode='stretch_both'
        )


# Global dashboard instance
_dashboard_instance = None


def monitoring_page():
    """
    Create and return the monitoring page.

    This function is called from the main app to display the monitoring page.
    It maintains a singleton instance to preserve state across navigation.
    """
    global _dashboard_instance

    if not MONITORING_AVAILABLE:
        return pn.Column(
            pn.pane.Markdown("# 🌡️ System Monitoring"),
            pn.pane.Alert(
                "❌ Monitoring functionality is not available. Check logs for import errors.",
                alert_type="danger"
            ),
            sizing_mode='stretch_width'
        )

    # Get monitoring configuration from app state
    target = pn.state.cache.get('monitoring_target', 'localhost')
    use_creds = pn.state.cache.get('monitoring_use_creds', False)
    interval = pn.state.cache.get('monitoring_interval_seconds', 10)
    monitoring_active = pn.state.cache.get('monitoring_active', False)

    # Create or reuse dashboard instance
    if _dashboard_instance is None:
        _dashboard_instance = MonitoringDashboard()

    # Configure monitoring
    _dashboard_instance.configure_monitoring(
        target=target,
        username=pn.state.cache.get('monitoring_user') if use_creds else None,
        password=pn.state.cache.get('monitoring_pass') if use_creds else None,
        domain=pn.state.cache.get('monitoring_domain') if use_creds else None,
        interval_seconds=interval
    )

    # Start or stop monitoring based on active state
    if monitoring_active and not _dashboard_instance.monitoring_active:
        _dashboard_instance.start_monitoring()
        info_message = pn.pane.Alert(
            f"✅ Monitoring is active for **{target}**. System metrics are being collected in real-time.",
            alert_type="success"
        )
    elif not monitoring_active and _dashboard_instance.monitoring_active:
        _dashboard_instance.stop_monitoring()
        info_message = pn.pane.Alert(
            "▶️ Configure and start monitoring using the controls in the sidebar.",
            alert_type="info"
        )
    elif monitoring_active:
        info_message = pn.pane.Alert(
            f"✅ Monitoring is active for **{target}**. System metrics are being collected in real-time.",
            alert_type="success"
        )
    else:
        info_message = pn.pane.Alert(
            "▶️ Configure and start monitoring using the controls in the sidebar.",
            alert_type="info"
        )

    return pn.Column(
        info_message,
        pn.layout.Divider(),
        _dashboard_instance,
        sizing_mode='stretch_both'
    )


if __name__ == "__main__":
    # For standalone testing
    pn.extension('plotly', 'tabulator')

    dashboard = MonitoringDashboard()
    dashboard.configure_monitoring('localhost', interval_seconds=5)
    dashboard.start_monitoring()

    pn.serve(
        dashboard,
        port=5001,
        title='Monitoring Dashboard',
        show=True
    )
