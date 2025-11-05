"""
Anomaly Detection Dashboard for Windows System Scanner Pro (Panel Version)

This module provides the UI for analyzing system data with
machine learning-based anomaly detection.
"""

import panel as pn
import param
import pandas as pd
import numpy as np
import plotly.graph_objects as go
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
from src.core_logic.anomaly_detection import AnomalyDetector
from src.core_logic.logger import setup_logger

# Setup logging
logger = setup_logger()


def load_scan_data(scan_id: str) -> Optional[Dict[str, Any]]:
    """
    Load scan data from a history record or JSON file.

    Args:
        scan_id: ID of the scan to analyze

    Returns:
        Dictionary of scan data if found, None otherwise
    """
    try:
        # Initialize history manager to get scan details
        history_manager = ScanHistoryManager()
        scan_details = history_manager.get_scan_details(scan_id)

        if not scan_details:
            logger.warning(f"No scan details found for ID: {scan_id}")
            return None

        # Check if we have a report path
        if "report_paths" in scan_details and "json" in scan_details["report_paths"]:
            report_path = scan_details["report_paths"]["json"]

            # Load the JSON report
            if os.path.exists(report_path):
                with open(report_path, 'r') as f:
                    scan_data = json.load(f)
                logger.info(f"Loaded scan data from {report_path}")
                return scan_data
            else:
                logger.warning(f"Report file not found: {report_path}")
        else:
            logger.warning(f"No JSON report path found for scan {scan_id}")

    except Exception as e:
        logger.error(f"Error loading scan data: {e}", exc_info=True)

    return None


def format_timestamp(timestamp_str: str) -> str:
    """Convert ISO timestamp to a human-readable format."""
    try:
        dt = datetime.fromisoformat(timestamp_str)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return timestamp_str or "Unknown"


class AnomalyDetectionPage(pn.viewable.Viewer):
    """
    Anomaly detection page for ML-based analysis of scan data.
    """

    def __init__(self, **params):
        super().__init__(**params)

        # Initialize history manager
        self.history_manager = ScanHistoryManager()

        # State
        self.scan_data = None
        self.anomaly_results = None

        # Create widgets
        self._create_widgets()

    def _create_widgets(self):
        """Create all UI widgets."""

        # Get available scans
        available_scans = self.history_manager.get_scan_history(limit=20)

        if not available_scans:
            self.scan_selector = None
            self.results_area = pn.Column(
                pn.pane.Alert(
                    "No scan history found. Complete a scan first to use the anomaly detection feature.",
                    alert_type='info'
                )
            )
            return

        # Create scan options
        self.scan_options = {}
        for scan in available_scans:
            scan_id = scan.get("scan_id", "Unknown")
            timestamp = format_timestamp(scan.get("timestamp", ""))
            target_count = scan.get("targets", {}).get("total", 0)
            display_name = f"{timestamp} - {target_count} targets (ID: {scan_id})"
            self.scan_options[display_name] = scan_id

        # Scan selector
        self.scan_selector = pn.widgets.Select(
            name='Select a scan to analyze:',
            options=list(self.scan_options.keys()),
            sizing_mode='stretch_width'
        )

        # Configuration widgets
        self.contamination_slider = pn.widgets.FloatSlider(
            name='Expected anomaly percentage (contamination):',
            start=0.01,
            end=0.3,
            value=0.1,
            step=0.01,
            sizing_mode='stretch_width'
        )

        self.analyze_wmi_check = pn.widgets.Checkbox(
            name='WMI Data',
            value=True
        )

        self.analyze_registry_check = pn.widgets.Checkbox(
            name='Registry Data',
            value=True
        )

        # Run button
        self.run_button = pn.widgets.Button(
            name='🔍 Run Anomaly Detection',
            button_type='primary',
            width=200
        )
        self.run_button.on_click(self._run_anomaly_detection)

        # Results area
        self.results_area = pn.Column(sizing_mode='stretch_both')

    def _run_anomaly_detection(self, event):
        """Run the anomaly detection analysis."""
        if not self.scan_selector:
            return

        # Get selected scan ID
        selected_display = self.scan_selector.value
        scan_id = self.scan_options.get(selected_display)

        if not scan_id:
            self.results_area.objects = [
                pn.pane.Alert("No scan selected. Please select a scan to analyze.", alert_type='warning')
            ]
            return

        # Show loading state
        self.results_area.objects = [
            pn.pane.Markdown("### Analyzing system data for anomalies..."),
            pn.indicators.LoadingSpinner(value=True, size=50)
        ]

        # Load scan data
        self.scan_data = load_scan_data(scan_id)

        if not self.scan_data:
            self.results_area.objects = [
                pn.pane.Alert(
                    "Could not load scan data. Ensure the scan has a JSON report.",
                    alert_type='danger'
                )
            ]
            return

        try:
            # Initialize the anomaly detector
            contamination = self.contamination_slider.value
            detector = AnomalyDetector(contamination=contamination)

            # Train the model
            logger.info("Training anomaly detection model...")
            detector.train(self.scan_data)

            # Detect anomalies
            logger.info("Detecting anomalies...")
            self.anomaly_results = detector.detect_anomalies(self.scan_data)

            # Display results
            self._display_results()

        except Exception as e:
            logger.error(f"Error during anomaly detection: {e}", exc_info=True)
            self.results_area.objects = [
                pn.pane.Alert(
                    f"An error occurred during anomaly detection: {str(e)}",
                    alert_type='danger'
                )
            ]

    def _display_results(self):
        """Display the anomaly detection results."""
        if not self.anomaly_results:
            self.results_area.objects = [
                pn.pane.Alert("No results generated from anomaly detection.", alert_type='warning')
            ]
            return

        # Determine anomalous machines
        anomalous_machines = [
            hostname for hostname, result in self.anomaly_results.items()
            if result.get("is_anomalous", False)
        ]

        # Calculate metrics
        total_machines = len(self.anomaly_results)
        anomaly_count = len(anomalous_machines)
        anomaly_rate = (anomaly_count / total_machines * 100) if total_machines > 0 else 0

        # Create indicators
        total_indicator = pn.indicators.Number(
            name='Total Machines',
            value=total_machines,
            format='{value:.0f}',
            default_color='primary',
            width=200
        )

        anomaly_indicator = pn.indicators.Number(
            name='Machines with Anomalies',
            value=anomaly_count,
            format='{value:.0f}',
            default_color='danger',
            width=200
        )

        rate_indicator = pn.indicators.Number(
            name='Anomaly Rate',
            value=anomaly_rate,
            format='{value:.1f}%',
            default_color='warning',
            width=200
        )

        # Create tabs
        anomalous_tab = self._create_anomalous_tab(anomalous_machines)
        all_results_tab = self._create_all_results_tab()

        tabs = pn.Tabs(
            ("Anomalous Machines", anomalous_tab),
            ("All Results", all_results_tab),
            sizing_mode='stretch_both'
        )

        # Update results area
        self.results_area.objects = [
            pn.pane.Markdown("## Anomaly Detection Results"),
            pn.Row(total_indicator, anomaly_indicator, rate_indicator),
            pn.layout.Divider(),
            tabs
        ]

    def _create_anomalous_tab(self, anomalous_machines: List[str]):
        """Create the anomalous machines tab."""
        if not anomalous_machines:
            return pn.Column(
                pn.pane.Alert("No anomalies detected in the scan data.", alert_type='success')
            )

        components = [
            pn.pane.Markdown(f"### Found {len(anomalous_machines)} machines with unusual configurations:")
        ]

        # Display each anomalous machine
        for hostname in anomalous_machines:
            machine_results = self.anomaly_results[hostname]
            machine_card = self._create_machine_card(hostname, machine_results)
            components.append(machine_card)

        return pn.Column(*components, sizing_mode='stretch_width')

    def _create_machine_card(self, hostname: str, machine_results: Dict[str, Any]):
        """Create a card for an anomalous machine."""
        card_contents = []

        for anomaly in machine_results.get("anomalies", []):
            data_type = anomaly.get("data_type", "Unknown")
            score = anomaly.get("anomaly_score", 0.0)

            card_contents.append(
                pn.pane.Markdown(f"#### Anomaly detected in {data_type}")
            )
            card_contents.append(
                pn.pane.Markdown(f"**Anomaly score:** {score:.3f}")
            )

            # Display anomalous features
            features = anomaly.get("anomalous_features", [])
            if features:
                # Create DataFrame
                feature_data = {
                    "Feature": [],
                    "Value": [],
                    "Population Mean": [],
                    "Z-Score": [],
                    "Status": []
                }

                for feature in features:
                    feature_data["Feature"].append(feature.get("feature", ""))
                    feature_data["Value"].append(str(feature.get("value", "")))
                    feature_data["Population Mean"].append(str(feature.get("population_mean", "")))

                    z_score = feature.get("z_score", 0)
                    feature_data["Z-Score"].append(f"{z_score:.2f}")

                    # Add status description
                    if z_score > 0:
                        status = "Unusually high" if z_score > 3 else "Higher than normal"
                    else:
                        status = "Unusually low" if z_score < -3 else "Lower than normal"

                    feature_data["Status"].append(status)

                df = pd.DataFrame(feature_data)

                # Create bar chart of z-scores
                if len(df) > 0:
                    fig = go.Figure()

                    # Extract z-scores as floats
                    z_scores = []
                    feature_names = []
                    for idx, row in df.iterrows():
                        try:
                            z_val = float(row["Z-Score"])
                            z_scores.append(z_val)
                            feature_names.append(row["Feature"])
                        except ValueError:
                            continue

                    if z_scores:
                        # Color bars based on magnitude
                        colors = ['#FF5555' if abs(z) > 3 else '#FFA500' for z in z_scores]

                        fig.add_trace(go.Bar(
                            x=feature_names,
                            y=z_scores,
                            marker_color=colors,
                            name='Z-Score'
                        ))

                        fig.update_layout(
                            title="Feature Z-Scores",
                            xaxis_title="Feature",
                            yaxis_title="Z-Score",
                            height=300,
                            margin=dict(l=40, r=20, t=40, b=80)
                        )
                        fig.update_xaxes(tickangle=45)

                        card_contents.append(pn.pane.Plotly(fig, sizing_mode='stretch_width'))

                # Show the detailed data table
                card_contents.append(
                    pn.widgets.Tabulator(
                        df,
                        sizing_mode='stretch_width',
                        show_index=False,
                        page_size=10
                    )
                )

                # Provide explanation
                if len(features) > 0:
                    top_feature = features[0]
                    feature_name = top_feature.get("feature", "")
                    direction = top_feature.get("direction", "")

                    explanation = f"This machine has a {direction} value for '{feature_name}' "
                    explanation += "compared to other machines in the scan."

                    card_contents.append(
                        pn.pane.Alert(explanation, alert_type='info')
                    )
            else:
                card_contents.append(
                    pn.pane.Markdown("*No specific anomalous features identified.*")
                )

        # Create card
        card = pn.Card(
            *card_contents,
            title=f"🖥️ Machine: {hostname}",
            collapsed=False,
            sizing_mode='stretch_width',
            margin=(10, 10)
        )

        return card

    def _create_all_results_tab(self):
        """Create the all results tab."""
        # Create summary table
        summary_data = {
            "Hostname": [],
            "Anomalous": [],
            "Anomaly Count": [],
            "Most Anomalous Data Type": []
        }

        for hostname, result in self.anomaly_results.items():
            is_anomalous = result.get("is_anomalous", False)
            anomalies = result.get("anomalies", [])

            summary_data["Hostname"].append(hostname)
            summary_data["Anomalous"].append("✅ Yes" if is_anomalous else "No")
            summary_data["Anomaly Count"].append(len(anomalies))

            if anomalies:
                most_anomalous = anomalies[0].get("data_type", "Unknown")
                summary_data["Most Anomalous Data Type"].append(most_anomalous)
            else:
                summary_data["Most Anomalous Data Type"].append("None")

        # Display summary table
        summary_df = pd.DataFrame(summary_data)

        return pn.Column(
            pn.pane.Markdown("### Summary of All Machines"),
            pn.widgets.Tabulator(
                summary_df,
                sizing_mode='stretch_width',
                page_size=15,
                pagination='local',
                show_index=False
            ),
            sizing_mode='stretch_width'
        )

    def __panel__(self):
        """Return the Panel layout."""
        if not self.scan_selector:
            return pn.Column(
                pn.pane.Markdown("# 🔍 Anomaly Detection Dashboard"),
                pn.pane.Markdown("""
                Analyze scan results using machine learning to identify unusual system configurations
                and potential issues. Select a completed scan to analyze.
                """),
                pn.layout.Divider(),
                self.results_area,
                sizing_mode='stretch_both'
            )

        # Configuration card
        config_card = pn.Card(
            self.contamination_slider,
            pn.pane.Markdown("**Data Types to Analyze:**"),
            self.analyze_wmi_check,
            self.analyze_registry_check,
            title="Anomaly Detection Configuration",
            collapsed=True,
            sizing_mode='stretch_width'
        )

        return pn.Column(
            pn.pane.Markdown("# 🔍 Anomaly Detection Dashboard"),
            pn.pane.Markdown("""
            Analyze scan results using machine learning to identify unusual system configurations
            and potential issues. Select a completed scan to analyze.
            """),
            pn.layout.Divider(),
            self.scan_selector,
            config_card,
            self.run_button,
            pn.layout.Divider(),
            self.results_area,
            sizing_mode='stretch_both'
        )


def anomaly_detection_page():
    """
    Create and return the anomaly detection page.

    This function is called from the main app to display the anomaly detection page.
    """
    page = AnomalyDetectionPage()
    return page


if __name__ == "__main__":
    # For standalone testing
    pn.extension('plotly', 'tabulator')

    page = AnomalyDetectionPage()

    pn.serve(
        page,
        port=5010,
        title='Anomaly Detection Dashboard',
        show=True
    )
