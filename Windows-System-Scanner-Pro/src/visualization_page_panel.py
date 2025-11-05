"""
Visualization Dashboard for Windows System Scanner Pro (Panel Version)

This module provides charts and graphs for analyzing and comparing system data
across multiple machines.
"""

import panel as pn
import os
import sys
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from typing import Dict, Any, List, Optional
import glob

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import configuration
try:
    from src.config import WMI_OPTIONS
    WMI_CLASS_TO_CLI_ARG_MAP = {
        details.get("wmi_class"): details.get("cli_arg")
        for details in WMI_OPTIONS.values()
        if isinstance(details, dict) and details.get("wmi_class") and details.get("cli_arg")
    }
except ImportError:
    WMI_OPTIONS = {}
    WMI_CLASS_TO_CLI_ARG_MAP = {}

# Import logger
try:
    from src.core_logic.logger import setup_logger
    logger = setup_logger()
except ImportError:
    import logging
    logger = logging.getLogger("visualization_page_panel")
    logger.setLevel(logging.INFO)


def get_wmi_class_data_from_host(host_wmi_data: Dict[str, Any], target_wmi_class_name: str) -> Optional[Dict[str, Any]]:
    """Retrieves specific WMI class data from a host's WMI data."""
    if not isinstance(host_wmi_data, dict):
        return None
    if target_wmi_class_name in host_wmi_data:
        return host_wmi_data[target_wmi_class_name]
    cli_arg = WMI_CLASS_TO_CLI_ARG_MAP.get(target_wmi_class_name)
    if cli_arg and cli_arg in host_wmi_data:
        return host_wmi_data[cli_arg]
    return None


def extract_os_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    """Extract operating system data from scan results."""
    os_data_list = []
    target_wmi_class = "Win32_OperatingSystem"

    for hostname, data in scan_data.items():
        if not isinstance(data, dict) or "wmi_data" not in data or not data["wmi_data"]:
            continue

        os_wmi_entry = get_wmi_class_data_from_host(data["wmi_data"], target_wmi_class)
        if os_wmi_entry and os_wmi_entry.get("status") == "collected" and isinstance(os_wmi_entry.get("data"), list) and os_wmi_entry["data"]:
            os_info = os_wmi_entry["data"][0]
            if isinstance(os_info, dict):
                try:
                    memory_gb = int(os_info.get("TotalVisibleMemorySize", 0)) / (1024**2)
                except (ValueError, TypeError):
                    memory_gb = 0.0

                os_data_list.append({
                    "Hostname": hostname,
                    "OS Name": os_info.get("Caption", "N/A"),
                    "Version": os_info.get("Version", "N/A"),
                    "Build Number": os_info.get("BuildNumber", "N/A"),
                    "Architecture": os_info.get("OSArchitecture", "N/A"),
                    "Install Date": os_info.get("InstallDate", "N/A"),
                    "Last Boot": os_info.get("LastBootUpTime", "N/A"),
                    "Memory (GB)": round(memory_gb, 2)
                })

    return pd.DataFrame(os_data_list)


def extract_processor_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    """Extract processor data from scan results."""
    cpu_data_list = []
    target_wmi_class = "Win32_Processor"

    for hostname, data in scan_data.items():
        if not isinstance(data, dict) or "wmi_data" not in data or not data["wmi_data"]:
            continue

        cpu_wmi_entry = get_wmi_class_data_from_host(data["wmi_data"], target_wmi_class)
        if cpu_wmi_entry and cpu_wmi_entry.get("status") == "collected" and isinstance(cpu_wmi_entry.get("data"), list):
            for cpu_info in cpu_wmi_entry["data"]:
                if isinstance(cpu_info, dict):
                    try:
                        cores = int(cpu_info.get("NumberOfCores", 0))
                        logical_processors = int(cpu_info.get("NumberOfLogicalProcessors", 0))
                        max_clock = int(cpu_info.get("MaxClockSpeed", 0))
                        l2_cache = int(cpu_info.get("L2CacheSize", 0))
                        l3_cache = int(cpu_info.get("L3CacheSize", 0))
                    except (ValueError, TypeError):
                        cores, logical_processors, max_clock, l2_cache, l3_cache = 0, 0, 0, 0, 0

                    cpu_data_list.append({
                        "Hostname": hostname,
                        "Processor": cpu_info.get("Name", "N/A"),
                        "Manufacturer": cpu_info.get("Manufacturer", "N/A"),
                        "Cores": cores,
                        "Logical Processors": logical_processors,
                        "Max Clock Speed (MHz)": max_clock,
                        "L2 Cache (KB)": l2_cache,
                        "L3 Cache (KB)": l3_cache
                    })

    return pd.DataFrame(cpu_data_list)


def extract_disk_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    """Extract disk data from scan results."""
    disk_data_list = []
    target_wmi_class = "Win32_LogicalDisk"

    for hostname, data in scan_data.items():
        if not isinstance(data, dict) or "wmi_data" not in data or not data["wmi_data"]:
            continue

        logical_disk_wmi_entry = get_wmi_class_data_from_host(data["wmi_data"], target_wmi_class)
        if logical_disk_wmi_entry and logical_disk_wmi_entry.get("status") == "collected" and isinstance(logical_disk_wmi_entry.get("data"), list):
            for disk_info in logical_disk_wmi_entry["data"]:
                if not isinstance(disk_info, dict):
                    continue

                drive_type_val = disk_info.get("DriveType")
                is_fixed_disk = str(drive_type_val) == "3" if isinstance(drive_type_val, (str, int)) else False

                if is_fixed_disk and disk_info.get("Size") is not None:
                    try:
                        size_gb = int(str(disk_info.get("Size", "0"))) / (1024**3)
                        free_gb = int(str(disk_info.get("FreeSpace", "0"))) / (1024**3)

                        if size_gb > 0:
                            disk_data_list.append({
                                "Hostname": hostname,
                                "Drive": disk_info.get("DeviceID", "N/A"),
                                "Volume Name": disk_info.get("VolumeName", ""),
                                "File System": disk_info.get("FileSystem", "N/A"),
                                "Size (GB)": round(size_gb, 2),
                                "Used (GB)": round(size_gb - free_gb, 2),
                                "Free (GB)": round(free_gb, 2),
                                "Free (%)": round((free_gb / size_gb) * 100, 2)
                            })
                    except (ValueError, TypeError, ZeroDivisionError) as e:
                        logger.warning(f"Could not parse disk data for {hostname} - {disk_info.get('DeviceID', 'N/A')}: {e}")

    return pd.DataFrame(disk_data_list)


def extract_network_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    """Extract network adapter data from scan results."""
    network_data_list = []
    target_wmi_class = "Win32_NetworkAdapter"

    for hostname, data in scan_data.items():
        if not isinstance(data, dict) or "wmi_data" not in data or not data["wmi_data"]:
            continue

        adapter_wmi_entry = get_wmi_class_data_from_host(data["wmi_data"], target_wmi_class)
        if adapter_wmi_entry and adapter_wmi_entry.get("status") == "collected" and isinstance(adapter_wmi_entry.get("data"), list):
            for adapter_info in adapter_wmi_entry["data"]:
                if not isinstance(adapter_info, dict):
                    continue

                is_physical = str(adapter_info.get("PhysicalAdapter", "False")).lower() == 'true'
                is_enabled = str(adapter_info.get("NetEnabled", "False")).lower() == 'true'
                mac_address = adapter_info.get("MACAddress")

                if is_physical and is_enabled and mac_address:
                    try:
                        speed_val = adapter_info.get("Speed")
                        speed_mbps = int(str(speed_val)) / 1000000 if speed_val is not None else 0.0
                    except (ValueError, TypeError):
                        speed_mbps = 0.0

                    network_data_list.append({
                        "Hostname": hostname,
                        "Adapter Name": adapter_info.get("Name", "N/A"),
                        "Manufacturer": adapter_info.get("Manufacturer", "N/A"),
                        "MAC Address": mac_address,
                        "Speed (Mbps)": speed_mbps,
                        "Adapter Type": adapter_info.get("AdapterType", "N/A")
                    })

    return pd.DataFrame(network_data_list)


def extract_software_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    """Extract software installation data from scan results."""
    software_data_list = []
    target_wmi_class = "Win32_Product"

    for hostname, data in scan_data.items():
        if not isinstance(data, dict) or "wmi_data" not in data or not data["wmi_data"]:
            continue

        software_wmi_entry = get_wmi_class_data_from_host(data["wmi_data"], target_wmi_class)
        if software_wmi_entry and software_wmi_entry.get("status") == "collected" and isinstance(software_wmi_entry.get("data"), list):
            for product in software_wmi_entry["data"]:
                if isinstance(product, dict):
                    software_data_list.append({
                        "Hostname": hostname,
                        "Name": product.get("Name", "N/A"),
                        "Vendor": product.get("Vendor", "N/A"),
                        "Version": product.get("Version", "N/A"),
                        "Install Date": product.get("InstallDate", "N/A")
                    })

    return pd.DataFrame(software_data_list)


class VisualizationDashboard(pn.viewable.Viewer):
    """
    Visualization dashboard for comparing system data across machines.
    """

    def __init__(self, scan_data: Optional[Dict[str, Any]] = None, **params):
        super().__init__(**params)

        self.scan_data = scan_data

        # Extract data
        if self.scan_data:
            try:
                self.os_df = extract_os_data(self.scan_data)
                self.cpu_df = extract_processor_data(self.scan_data)
                self.disk_df = extract_disk_data(self.scan_data)
                self.network_df = extract_network_data(self.scan_data)
                self.software_df = extract_software_data(self.scan_data)
            except Exception as e:
                logger.error(f"Error extracting data: {e}", exc_info=True)
                self.os_df = pd.DataFrame()
                self.cpu_df = pd.DataFrame()
                self.disk_df = pd.DataFrame()
                self.network_df = pd.DataFrame()
                self.software_df = pd.DataFrame()
        else:
            self.os_df = pd.DataFrame()
            self.cpu_df = pd.DataFrame()
            self.disk_df = pd.DataFrame()
            self.network_df = pd.DataFrame()
            self.software_df = pd.DataFrame()

    def _create_os_tab(self):
        """Create the operating systems visualization tab."""
        if self.os_df.empty:
            return pn.Column(
                pn.pane.Alert("No operating system data available to visualize.", alert_type='warning')
            )

        components = []

        # OS Distribution Pie Chart
        try:
            os_counts = self.os_df['OS Name'].value_counts().reset_index()
            os_counts.columns = ['OS Name', 'Count']
            fig_os_dist = px.pie(
                os_counts, values='Count', names='OS Name',
                title="OS Distribution Across Machines",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Plotly
            )
            components.extend([
                pn.pane.Markdown("### Operating System Distribution"),
                pn.pane.Plotly(fig_os_dist, sizing_mode='stretch_width', height=400)
            ])
        except Exception as e:
            components.append(pn.pane.Alert(f"OS Distribution Chart Error: {e}", alert_type='danger'))

        # Memory Comparison Bar Chart
        try:
            fig_mem = px.bar(
                self.os_df.sort_values("Memory (GB)", ascending=False),
                x='Hostname', y='Memory (GB)',
                title="Total Memory by Machine",
                color='OS Name',
                labels={'Memory (GB)': 'Memory (GB)', 'Hostname': 'Machine'},
                color_discrete_sequence=px.colors.qualitative.Plotly
            )
            components.extend([
                pn.pane.Markdown("### Memory Comparison (GB)"),
                pn.pane.Plotly(fig_mem, sizing_mode='stretch_width', height=400)
            ])
        except Exception as e:
            components.append(pn.pane.Alert(f"Memory Chart Error: {e}", alert_type='danger'))

        # OS Details Table
        components.extend([
            pn.pane.Markdown("### Operating System Details"),
            pn.widgets.Tabulator(
                self.os_df[['Hostname', 'OS Name', 'Version', 'Build Number', 'Architecture', 'Install Date', 'Last Boot']],
                sizing_mode='stretch_width',
                page_size=10,
                pagination='local'
            )
        ])

        return pn.Column(*components, sizing_mode='stretch_width')

    def _create_processor_tab(self):
        """Create the processors visualization tab."""
        if self.cpu_df.empty:
            return pn.Column(
                pn.pane.Alert("No processor data available to visualize.", alert_type='warning')
            )

        components = []

        # CPU Core Count Chart
        try:
            cpu_core_data = self.cpu_df.groupby('Hostname', as_index=False).agg(
                Cores=('Cores', 'sum'),
                LogicalProcessors=('Logical Processors', 'sum'),
                Processor=('Processor', 'first')
            )

            fig_cores = px.bar(
                cpu_core_data.sort_values("LogicalProcessors", ascending=False),
                x='Hostname', y=['Cores', 'LogicalProcessors'],
                title="CPU Core & Logical Processor Count Comparison",
                barmode='group',
                labels={'value': 'Count', 'variable': 'Type'},
                color_discrete_sequence=px.colors.qualitative.Plotly
            )
            components.extend([
                pn.pane.Markdown("### CPU Core Count by Machine"),
                pn.pane.Plotly(fig_cores, sizing_mode='stretch_width', height=400)
            ])
        except Exception as e:
            components.append(pn.pane.Alert(f"CPU Core Chart Error: {e}", alert_type='danger'))

        # CPU Clock Speed Chart
        try:
            cpu_speed_data = self.cpu_df.sort_values('Max Clock Speed (MHz)', ascending=False).drop_duplicates(subset=['Hostname'], keep='first')

            fig_speed = px.bar(
                cpu_speed_data,
                x='Hostname', y='Max Clock Speed (MHz)',
                title="Maximum CPU Clock Speed by Machine",
                color='Processor',
                labels={'Max Clock Speed (MHz)': 'Clock Speed (MHz)', 'Hostname': 'Machine'},
                color_discrete_sequence=px.colors.qualitative.Set2
            )
            components.extend([
                pn.pane.Markdown("### CPU Max Clock Speed (MHz) by Machine"),
                pn.pane.Plotly(fig_speed, sizing_mode='stretch_width', height=400)
            ])
        except Exception as e:
            components.append(pn.pane.Alert(f"CPU Speed Chart Error: {e}", alert_type='danger'))

        # Processor Type Distribution
        try:
            cpu_counts = self.cpu_df['Processor'].value_counts().reset_index()
            cpu_counts.columns = ['Processor', 'Count']

            fig_cpu_dist = px.pie(
                cpu_counts, values='Count', names='Processor',
                title="Processor Type Distribution",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            components.extend([
                pn.pane.Markdown("### Processor Type Distribution"),
                pn.pane.Plotly(fig_cpu_dist, sizing_mode='stretch_width', height=400)
            ])
        except Exception as e:
            components.append(pn.pane.Alert(f"Processor Distribution Error: {e}", alert_type='danger'))

        return pn.Column(*components, sizing_mode='stretch_width')

    def _create_disk_tab(self):
        """Create the disk storage visualization tab."""
        if self.disk_df.empty:
            return pn.Column(
                pn.pane.Alert("No disk data available in the scan results.", alert_type='warning')
            )

        components = []

        # Disk Space Usage Chart
        try:
            disk_usage_df = self.disk_df.copy()
            disk_usage_df['Drive Label'] = disk_usage_df['Hostname'] + ' - ' + disk_usage_df['Drive']

            fig_disk_usage = px.bar(
                disk_usage_df.sort_values("Size (GB)", ascending=False),
                x='Drive Label', y=['Used (GB)', 'Free (GB)'],
                title="Disk Space Usage by Drive",
                barmode='stack',
                labels={'value': 'Size (GB)', 'variable': 'Space Type'},
                color_discrete_map={
                    'Used (GB)': px.colors.qualitative.Plotly[0],
                    'Free (GB)': px.colors.qualitative.Plotly[1]
                }
            )
            fig_disk_usage.update_xaxes(tickangle=45)

            components.extend([
                pn.pane.Markdown("### Disk Space Usage (GB)"),
                pn.pane.Plotly(fig_disk_usage, sizing_mode='stretch_width', height=400)
            ])
        except Exception as e:
            components.append(pn.pane.Alert(f"Disk Usage Chart Error: {e}", alert_type='danger'))

        # Free Space Gauges
        try:
            components.append(pn.pane.Markdown("### Free Space Percentage by Drive"))

            gauge_panes = []
            for _, row in self.disk_df.iterrows():
                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=row['Free (%)'],
                    title={'text': f"{row['Hostname']}<br>{row['Drive']} ({row['Volume Name']})", 'font': {'size': 12}},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "green" if row['Free (%)'] > 20 else ("orange" if row['Free (%)'] > 10 else "red")},
                        'steps': [
                            {'range': [0, 10], 'color': "rgba(255,0,0,0.2)"},
                            {'range': [10, 20], 'color': "rgba(255,165,0,0.2)"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 10
                        }
                    }
                ))
                fig_gauge.update_layout(height=250, margin=dict(l=20, r=20, t=50, b=20))
                gauge_panes.append(pn.pane.Plotly(fig_gauge, sizing_mode='stretch_width'))

            # Arrange gauges in rows of 3
            gauge_rows = []
            for i in range(0, len(gauge_panes), 3):
                gauge_rows.append(pn.Row(*gauge_panes[i:i+3], sizing_mode='stretch_width'))

            components.extend(gauge_rows)

        except Exception as e:
            components.append(pn.pane.Alert(f"Disk Gauge Chart Error: {e}", alert_type='danger'))

        return pn.Column(*components, sizing_mode='stretch_width')

    def _create_network_tab(self):
        """Create the network visualization tab."""
        if self.network_df.empty:
            return pn.Column(
                pn.pane.Alert("No network adapter data available to visualize.", alert_type='warning')
            )

        components = []

        # Network Adapter Speed Chart
        try:
            fig_net_speed = px.bar(
                self.network_df.sort_values("Speed (Mbps)", ascending=False),
                x='Hostname', y='Speed (Mbps)',
                color='Adapter Name',
                title="Network Adapter Speeds by Machine",
                labels={'Speed (Mbps)': 'Speed (Mbps)', 'Hostname': 'Machine'},
                color_discrete_sequence=px.colors.qualitative.Plotly
            )
            components.extend([
                pn.pane.Markdown("### Network Adapter Speed (Mbps) Comparison"),
                pn.pane.Plotly(fig_net_speed, sizing_mode='stretch_width', height=400)
            ])
        except Exception as e:
            components.append(pn.pane.Alert(f"Network Speed Chart Error: {e}", alert_type='danger'))

        # Manufacturer Distribution
        if 'Manufacturer' in self.network_df.columns:
            try:
                manufacturer_counts = self.network_df['Manufacturer'].value_counts().reset_index()
                manufacturer_counts.columns = ['Manufacturer', 'Count']

                fig_mfg_dist = px.pie(
                    manufacturer_counts, values='Count', names='Manufacturer',
                    title="Network Adapter Manufacturers",
                    hole=0.4,
                    color_discrete_sequence=px.colors.qualitative.Set3
                )
                components.extend([
                    pn.pane.Markdown("### Network Adapter Manufacturer Distribution"),
                    pn.pane.Plotly(fig_mfg_dist, sizing_mode='stretch_width', height=400)
                ])
            except Exception as e:
                components.append(pn.pane.Alert(f"Manufacturer Distribution Error: {e}", alert_type='danger'))

        # Network Details Table
        components.extend([
            pn.pane.Markdown("### Network Adapter Details"),
            pn.widgets.Tabulator(
                self.network_df[['Hostname', 'Adapter Name', 'MAC Address', 'Speed (Mbps)', 'Adapter Type']],
                sizing_mode='stretch_width',
                page_size=10,
                pagination='local'
            )
        ])

        return pn.Column(*components, sizing_mode='stretch_width')

    def _create_software_tab(self):
        """Create the software visualization tab."""
        if self.software_df.empty:
            return pn.Column(
                pn.pane.Alert("No installed software data available. (Note: Win32_Product query can be slow).", alert_type='warning')
            )

        components = []

        # Top 20 Most Common Software
        if 'Name' in self.software_df.columns:
            try:
                top_software = self.software_df['Name'].value_counts().reset_index().head(20)
                top_software.columns = ['Software', 'Count']

                fig_common_sw = px.bar(
                    top_software, x='Software', y='Count',
                    title="Top 20 Most Common Software",
                    color='Count',
                    labels={'Count': '# Machines', 'Software': 'Software Name'},
                    color_continuous_scale=px.colors.sequential.Viridis
                )
                fig_common_sw.update_xaxes(tickangle=45)

                components.extend([
                    pn.pane.Markdown("### Most Common Software (Top 20)"),
                    pn.pane.Plotly(fig_common_sw, sizing_mode='stretch_width', height=500)
                ])
            except Exception as e:
                components.append(pn.pane.Alert(f"Top Software Chart Error: {e}", alert_type='danger'))

        # Software Count by Machine
        if 'Hostname' in self.software_df.columns:
            try:
                software_by_machine = self.software_df.groupby('Hostname').size().reset_index()
                software_by_machine.columns = ['Hostname', 'Software Count']

                fig_sw_count = px.bar(
                    software_by_machine.sort_values("Software Count", ascending=False),
                    x='Hostname', y='Software Count',
                    title="# Installed Software by Machine",
                    color='Software Count',
                    labels={'Software Count': 'Count', 'Hostname': 'Machine'},
                    color_continuous_scale=px.colors.sequential.Plasma
                )
                components.extend([
                    pn.pane.Markdown("### Software Count by Machine"),
                    pn.pane.Plotly(fig_sw_count, sizing_mode='stretch_width', height=400)
                ])
            except Exception as e:
                components.append(pn.pane.Alert(f"Software Count Chart Error: {e}", alert_type='danger'))

        # Vendor Distribution
        if 'Vendor' in self.software_df.columns:
            try:
                vendor_counts = self.software_df['Vendor'].value_counts().reset_index().head(10)
                vendor_counts.columns = ['Vendor', 'Count']

                fig_vendor_dist = px.pie(
                    vendor_counts, values='Count', names='Vendor',
                    title="Top 10 Software Vendors by Installation Count",
                    hole=0.4,
                    color_discrete_sequence=px.colors.qualitative.Bold
                )
                components.extend([
                    pn.pane.Markdown("### Software Vendor Distribution (Top 10)"),
                    pn.pane.Plotly(fig_vendor_dist, sizing_mode='stretch_width', height=400)
                ])
            except Exception as e:
                components.append(pn.pane.Alert(f"Vendor Distribution Error: {e}", alert_type='danger'))

        return pn.Column(*components, sizing_mode='stretch_width')

    def __panel__(self):
        """Return the Panel layout."""
        if not self.scan_data:
            return pn.Column(
                pn.pane.Markdown("# 📊 System Data Visualizations"),
                pn.pane.Alert(
                    "No scan data available to visualize. Please run a scan first.",
                    alert_type='warning'
                ),
                sizing_mode='stretch_width'
            )

        # Create tabs
        tabs = pn.Tabs(
            ("Operating Systems", self._create_os_tab()),
            ("Processors", self._create_processor_tab()),
            ("Disk Storage", self._create_disk_tab()),
            ("Network", self._create_network_tab()),
            ("Software", self._create_software_tab()),
            sizing_mode='stretch_both'
        )

        return pn.Column(
            pn.pane.Markdown("# 📊 System Data Visualizations"),
            pn.pane.Markdown("""
            This dashboard provides visual analytics for comparing system data across multiple machines.
            Use the charts and graphs to identify patterns, anomalies, and similarities between systems.
            """),
            pn.pane.Alert(
                f"Visualizing data from {len(self.scan_data)} machines.",
                alert_type='success'
            ),
            tabs,
            sizing_mode='stretch_both'
        )


def visualization_page():
    """
    Create and return the visualization page.

    This function is called from the main app to display the visualization page.
    """
    # Try to get scan data from app state
    scan_data = pn.state.cache.get('last_scan_results')

    if not scan_data:
        # Try to load from output_files directory
        output_dir = "output_files"
        if os.path.exists(output_dir):
            json_files = glob.glob(os.path.join(output_dir, "**/*.json"), recursive=True)
            if json_files:
                # Load the most recent file
                json_files.sort(key=os.path.getmtime, reverse=True)
                try:
                    with open(json_files[0], 'r', encoding='utf-8') as f:
                        scan_data = json.load(f)
                        logger.info(f"Loaded visualization data from: {json_files[0]}")
                except Exception as e:
                    logger.error(f"Error loading scan data: {e}", exc_info=True)

    dashboard = VisualizationDashboard(scan_data=scan_data)
    return dashboard


if __name__ == "__main__":
    # For standalone testing
    pn.extension('plotly', 'tabulator')

    # Create sample data for testing
    sample_data = {
        f"host{i}": {
            "timestamp": datetime.now().isoformat(),
            "wmi_data": {
                "Win32_OperatingSystem": {
                    "status": "collected",
                    "count": 1,
                    "data": [{
                        "Caption": f"Windows {10 if i % 2 == 0 else 11}",
                        "Version": "10.0",
                        "BuildNumber": "19045",
                        "OSArchitecture": "64-bit",
                        "TotalVisibleMemorySize": str(16000000 + i * 1000000)
                    }]
                },
                "Win32_Processor": {
                    "status": "collected",
                    "count": 1,
                    "data": [{
                        "Name": f"Intel Core i{5 + (i % 3)}-10400",
                        "Manufacturer": "Intel",
                        "NumberOfCores": 6,
                        "NumberOfLogicalProcessors": 12,
                        "MaxClockSpeed": 2900 + i * 100
                    }]
                },
                "Win32_LogicalDisk": {
                    "status": "collected",
                    "count": 1,
                    "data": [{
                        "DeviceID": "C:",
                        "DriveType": "3",
                        "Size": str(500 * 1024**3),
                        "FreeSpace": str((100 + i * 20) * 1024**3),
                        "VolumeName": "OS",
                        "FileSystem": "NTFS"
                    }]
                }
            }
        } for i in range(1, 6)
    }

    dashboard = VisualizationDashboard(scan_data=sample_data)

    pn.serve(
        dashboard,
        port=5007,
        title='Visualization Dashboard',
        show=True
    )
