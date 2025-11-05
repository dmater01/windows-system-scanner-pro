"""
Scan History Dashboard for Windows System Scanner Pro (Panel Version)

This module provides the UI for viewing and managing scan history records.
"""

import panel as pn
import param
import pandas as pd
import os
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import sys

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.core_logic.scan_history import ScanHistoryManager
from src.core_logic.logger import setup_logger

# Setup logging
logger = setup_logger()


def format_timestamp(timestamp_str: str) -> str:
    """Convert ISO timestamp to a human-readable format."""
    try:
        dt = datetime.fromisoformat(timestamp_str)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return timestamp_str or "Unknown"


def format_duration(seconds: float) -> str:
    """Format duration seconds into a human-readable string."""
    if not seconds or seconds < 0:
        return "Unknown"

    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)

    if hours > 0:
        return f"{hours}h {minutes}m {seconds}s"
    elif minutes > 0:
        return f"{minutes}m {seconds}s"
    else:
        return f"{seconds}s"


class ScanHistoryDashboard(pn.viewable.Viewer):
    """
    Scan history dashboard for viewing and managing past scans.
    """

    def __init__(self, **params):
        super().__init__(**params)

        # Initialize history manager
        self.history_manager = ScanHistoryManager()

        # Load all history
        self.all_history = self.history_manager.get_scan_history(limit=50)

        # State
        self.selected_scan = None

        # Create widgets
        self._create_widgets()

    def _create_widgets(self):
        """Create all UI widgets."""

        # Filter widgets
        self.format_filter = pn.widgets.Select(
            name='Filter by Output Format:',
            options=['All Formats', 'JSON', 'XML', 'HTML', 'CSV', 'Excel'],
            value='All Formats'
        )

        self.min_targets_input = pn.widgets.IntInput(
            name='Minimum Targets',
            value=0,
            start=0,
            step=1
        )

        self.max_targets_input = pn.widgets.IntInput(
            name='Maximum Targets',
            value=100,
            start=0,
            step=1
        )

        self.status_filter = pn.widgets.Select(
            name='Filter by Status:',
            options=['All Statuses', 'Success', 'Partial Success', 'Failed'],
            value='All Statuses'
        )

        self.apply_filter_btn = pn.widgets.Button(
            name='Apply Filters',
            button_type='primary'
        )
        self.apply_filter_btn.on_click(self._apply_filters)

        # Main content area
        self.main_content = pn.Column(sizing_mode='stretch_both')

        # Initial render
        self._render_history_table()

    def _apply_filters(self, event=None):
        """Apply filters and update the history table."""
        filtered_history = self.all_history.copy()

        # Format filter
        if self.format_filter.value != "All Formats":
            filtered_history = [
                scan for scan in filtered_history
                if scan.get("output_format", "").lower() == self.format_filter.value.lower()
            ]

        # Target count filter
        min_targets = self.min_targets_input.value or 0
        max_targets = self.max_targets_input.value or 100

        if min_targets > 0 or max_targets < 100:
            filtered_history = [
                scan for scan in filtered_history
                if scan.get("targets", {}).get("total", 0) >= min_targets and
                scan.get("targets", {}).get("total", 0) <= max_targets
            ]

        # Status filter
        if self.status_filter.value != "All Statuses":
            if self.status_filter.value == "Success":
                filtered_history = [
                    scan for scan in filtered_history
                    if scan.get("targets", {}).get("failed", 0) == 0
                ]
            elif self.status_filter.value == "Partial Success":
                filtered_history = [
                    scan for scan in filtered_history
                    if scan.get("targets", {}).get("successful", 0) > 0 and
                    scan.get("targets", {}).get("failed", 0) > 0
                ]
            elif self.status_filter.value == "Failed":
                filtered_history = [
                    scan for scan in filtered_history
                    if scan.get("targets", {}).get("successful", 0) == 0 and
                    scan.get("targets", {}).get("total", 0) > 0
                ]

        self._render_history_table(filtered_history)

    def _render_history_table(self, filtered_history=None):
        """Render the history table."""
        if filtered_history is None:
            filtered_history = self.all_history

        if not filtered_history:
            self.main_content.objects = [
                pn.pane.Alert(
                    "No scan records match the applied filters." if filtered_history is not None and self.all_history
                    else "No scan history records found. Complete a scan to see it in your history.",
                    alert_type='info'
                )
            ]
            return

        # Create DataFrame for table
        table_data = []
        for scan in filtered_history:
            table_data.append({
                "Timestamp": format_timestamp(scan.get("timestamp", "")),
                "Duration": format_duration(scan.get("duration_seconds", 0)),
                "Targets": scan.get("targets", {}).get("total", 0),
                "Success": scan.get("targets", {}).get("successful", 0),
                "Failed": scan.get("targets", {}).get("failed", 0),
                "Format": scan.get("output_format", "").upper(),
                "_scan_id": scan.get("scan_id", "")
            })

        df = pd.DataFrame(table_data)

        # Caption
        caption = pn.pane.Markdown(
            f"**Showing {len(filtered_history)} of {len(self.all_history)} scan records**"
        )

        # Create Tabulator table
        history_table = pn.widgets.Tabulator(
            df[["Timestamp", "Duration", "Targets", "Success", "Failed", "Format"]],
            sizing_mode='stretch_width',
            page_size=15,
            pagination='local',
            selectable='single',
            show_index=False
        )

        # Store filtered history for selection
        self.filtered_history = filtered_history
        self.history_df = df

        # Add selection event handler
        def on_selection(event):
            """Handle row selection."""
            if event.new:
                selected_idx = event.new[0]
                scan_id = self.history_df.iloc[selected_idx]["_scan_id"]
                self.selected_scan = next(
                    (scan for scan in self.all_history if scan.get("scan_id") == scan_id),
                    None
                )
                self._render_scan_details()

        history_table.param.watch(on_selection, 'selection')

        self.main_content.objects = [
            caption,
            history_table
        ]

    def _render_scan_details(self):
        """Render detailed view of selected scan."""
        if not self.selected_scan:
            return

        # Close button
        close_btn = pn.widgets.Button(
            name='← Back to List',
            button_type='light'
        )

        def close_details(event):
            """Close details and return to list."""
            self.selected_scan = None
            self._apply_filters()

        close_btn.on_click(close_details)

        # Create detail tabs
        summary_tab = self._create_summary_tab()
        config_tab = self._create_configuration_tab()
        targets_tab = self._create_targets_tab()
        reports_tab = self._create_reports_tab()

        tabs = pn.Tabs(
            ("Summary", summary_tab),
            ("Configuration", config_tab),
            ("Targets", targets_tab),
            ("Reports", reports_tab),
            sizing_mode='stretch_both'
        )

        self.main_content.objects = [
            close_btn,
            pn.pane.Markdown(f"## Scan Details: {format_timestamp(self.selected_scan.get('timestamp', ''))}"),
            pn.layout.Divider(),
            tabs
        ]

    def _create_summary_tab(self):
        """Create the summary tab."""
        scan = self.selected_scan

        # Metrics
        total_indicator = pn.indicators.Number(
            name='Total Targets',
            value=scan.get("targets", {}).get("total", 0),
            format='{value:.0f}',
            default_color='primary',
            width=200
        )

        success_indicator = pn.indicators.Number(
            name='Successful',
            value=scan.get("targets", {}).get("successful", 0),
            format='{value:.0f}',
            default_color='success',
            width=200
        )

        failed_indicator = pn.indicators.Number(
            name='Failed',
            value=scan.get("targets", {}).get("failed", 0),
            format='{value:.0f}',
            default_color='danger',
            width=200
        )

        # Additional info
        output_format = pn.pane.Markdown(f"**Output Format:** {scan.get('output_format', '').upper()}")
        duration = pn.pane.Markdown(f"**Duration:** {format_duration(scan.get('duration_seconds', 0))}")

        # Timestamps
        timestamps = pn.pane.Markdown(f"""
### Timestamps
**Started:** {format_timestamp(scan.get('timestamp', ''))}
        """)

        # Calculate end time if possible
        if "duration_seconds" in scan:
            timestamp = scan.get("timestamp", "")
            if timestamp:
                try:
                    start_time = datetime.fromisoformat(timestamp)
                    end_time = start_time.timestamp() + scan.get("duration_seconds", 0)
                    end_time_str = datetime.fromtimestamp(end_time).isoformat()
                    timestamps.object += f"\n**Completed:** {format_timestamp(end_time_str)}"
                except (ValueError, TypeError):
                    pass

        return pn.Column(
            pn.Row(total_indicator, success_indicator, failed_indicator),
            pn.layout.Divider(),
            pn.Row(output_format, duration),
            pn.layout.Divider(),
            timestamps,
            sizing_mode='stretch_width'
        )

    def _create_configuration_tab(self):
        """Create the configuration tab."""
        scan = self.selected_scan
        config = scan.get("config", {})

        components = []

        # WMI options
        if "wmi_options" in config and config["wmi_options"]:
            components.append(pn.pane.Markdown("### WMI Data Collection Options"))
            components.append(pn.pane.Markdown(", ".join(config["wmi_options"])))
            components.append(pn.layout.Divider())

        # Registry options
        if "registry_options" in config and config["registry_options"]:
            components.append(pn.pane.Markdown("### Registry Data Collection Options"))
            components.append(pn.pane.Markdown(", ".join(config["registry_options"])))
            components.append(pn.layout.Divider())

        # Target sources
        components.append(pn.pane.Markdown("### Target Sources"))

        target_info = []
        if config.get("scan_local_machine"):
            target_info.append("✅ Local Machine")
        else:
            target_info.append("❌ Local Machine")

        if config.get("scan_remote_machines"):
            target_info.append("✅ Remote Machines")
            target_info.append(f"  - Source: {config.get('target_source', 'Unknown')}")

            if config.get("target_source") == "domain":
                target_info.append(f"  - Domain: {config.get('domain_name', 'Unknown')}")
            elif config.get("target_source") == "ad":
                target_info.append(f"  - AD Path: {config.get('ad_path', 'Default')}")
        else:
            target_info.append("❌ Remote Machines")

        components.append(pn.pane.Markdown("\n".join(target_info)))

        return pn.Column(*components, sizing_mode='stretch_width')

    def _create_targets_tab(self):
        """Create the targets tab."""
        scan = self.selected_scan
        target_list = scan.get("targets", {}).get("target_list", [])

        if not target_list:
            return pn.Column(
                pn.pane.Alert("No target information available.", alert_type='info')
            )

        results_summary = scan.get("results_summary", {})

        # Create DataFrame
        target_data = []
        for target in target_list:
            target_info = results_summary.get(target, {})
            status = target_info.get("status", "unknown")

            # Clean up data types collected
            data_types = target_info.get("data_types_collected", [])
            data_types = [t for t in data_types if t]  # Remove None values
            data_types_str = ", ".join(data_types) if data_types else "None"

            target_data.append({
                "Target": target,
                "Status": "✅ Success" if status == "success" else "❌ Failed",
                "Data Collected": data_types_str
            })

        df = pd.DataFrame(target_data)

        return pn.Column(
            pn.pane.Markdown(f"### Target Computers ({len(target_list)})"),
            pn.widgets.Tabulator(
                df,
                sizing_mode='stretch_width',
                page_size=15,
                pagination='local',
                show_index=False
            ),
            sizing_mode='stretch_width'
        )

    def _create_reports_tab(self):
        """Create the reports tab."""
        scan = self.selected_scan
        report_paths = scan.get("report_paths", {})

        if not report_paths:
            return pn.Column(
                pn.pane.Alert("No report files were generated for this scan.", alert_type='info')
            )

        components = [pn.pane.Markdown("### Generated Reports")]

        for report_format, report_path in report_paths.items():
            # Check if file exists
            if os.path.exists(report_path):
                components.append(pn.pane.Alert(
                    f"✅ {report_format.upper()} Report: {os.path.basename(report_path)}",
                    alert_type='success'
                ))
                components.append(pn.pane.Markdown(f"**Path:** `{report_path}`"))

                # Option to view file content for text-based formats
                if report_format.lower() in ["json", "xml", "html", "csv"]:
                    view_btn = pn.widgets.Button(
                        name=f'View {report_format.upper()} Content',
                        button_type='light'
                    )

                    content_pane = pn.Column()

                    def create_viewer(path, fmt, content_col):
                        """Create viewer function with closure."""
                        def view_content(event):
                            try:
                                with open(path, 'r') as f:
                                    content = f.read()
                                    # Limit display to first 10000 characters
                                    if len(content) > 10000:
                                        content_col.objects = [
                                            pn.pane.Markdown(f"*Showing first 10000 characters of {len(content)} total*"),
                                            pn.pane.Markdown(f"```{fmt}\n{content[:10000]}\n...\n```")
                                        ]
                                    else:
                                        content_col.objects = [
                                            pn.pane.Markdown(f"```{fmt}\n{content}\n```")
                                        ]
                            except Exception as e:
                                content_col.objects = [
                                    pn.pane.Alert(f"Error reading file: {str(e)}", alert_type='danger')
                                ]
                        return view_content

                    view_btn.on_click(create_viewer(report_path, report_format, content_pane))

                    components.append(view_btn)
                    components.append(content_pane)

                components.append(pn.layout.Divider())
            else:
                components.append(pn.pane.Alert(
                    f"⚠️ {report_format.upper()} Report file not found: {report_path}",
                    alert_type='warning'
                ))
                components.append(pn.layout.Divider())

        return pn.Column(*components, sizing_mode='stretch_width')

    def _create_filter_sidebar(self):
        """Create the filter sidebar."""
        return pn.Column(
            pn.pane.Markdown("## Filter Options"),
            pn.layout.Divider(),
            self.format_filter,
            pn.pane.Markdown("### Target Count Range"),
            self.min_targets_input,
            self.max_targets_input,
            pn.layout.Divider(),
            self.status_filter,
            pn.layout.Divider(),
            self.apply_filter_btn,
            width=300
        )

    def __panel__(self):
        """Return the Panel layout."""
        return pn.Row(
            self._create_filter_sidebar(),
            pn.Column(
                pn.pane.Markdown("# 📜 Scan History Dashboard"),
                pn.pane.Markdown("""
                View and manage your scan history. Select a scan to view detailed information, or use the
                filters to narrow down your search.
                """),
                pn.layout.Divider(),
                self.main_content,
                sizing_mode='stretch_both'
            ),
            sizing_mode='stretch_both'
        )


def scan_history_page():
    """
    Create and return the scan history page.

    This function is called from the main app to display the scan history page.
    """
    dashboard = ScanHistoryDashboard()
    return dashboard


if __name__ == "__main__":
    # For standalone testing
    pn.extension('tabulator')

    dashboard = ScanHistoryDashboard()

    pn.serve(
        dashboard,
        port=5008,
        title='Scan History Dashboard',
        show=True
    )
