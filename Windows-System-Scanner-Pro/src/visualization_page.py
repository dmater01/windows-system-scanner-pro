"""
Visualization Dashboard for Windows System Scanner Pro

This module provides charts and graphs for analyzing and comparing system data
across multiple machines.
"""

import streamlit as st
import os
import sys # For sys.modules check
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from typing import Dict, Any, List, Optional, Union

# Attempt to import WMI_OPTIONS from config.py and set up logger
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
    # Check if st is available before using it, for cases where this module might be imported without Streamlit fully active
    if 'st' in sys.modules and hasattr(st, 'sidebar') and hasattr(st.sidebar, 'warning'):
        st.sidebar.warning("Could not load WMI_OPTIONS from src.config for visualization page. Visualizations might be incomplete if data is cli_arg keyed.")
    else:
        # This print might not be visible if Streamlit is already running and capturing stdout
        print("WARNING: Could not load WMI_OPTIONS from src.config for visualization_page.py (Streamlit context might be unavailable).")


try:
    from src.core_logic.logger import setup_logger
    logger = setup_logger()
except ImportError:
    import logging
    logger = logging.getLogger("visualization_page_fallback")
    if not logger.handlers: 
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
# End imports and logger setup section

def load_scan_data_from_file_selector() -> Optional[Dict[str, Any]]:
    """Loads scan data from user-selected file if session state is empty."""
    try:
        output_dir = "output_files"
        if not os.path.exists(output_dir):
            logger.warning(f"Output directory '{output_dir}' not found for visualizations.")
            st.info(f"Output directory '{output_dir}' not found. Please ensure scan reports are present.")
            return None

    scan_files = glob.glob(os.path.join(OUTPUT_DIR, "**/*.json"), recursive=True)
        if not json_files:
            logger.info("No JSON files found in output_files for visualization.")
            st.info("No JSON scan report files found in 'output_files' directory.")
            return None

        json_files.sort(key=lambda f: os.path.getmtime(os.path.join(output_dir, f)), reverse=True)
        selected_file = st.selectbox(
            "Select scan data file to visualize:",
            json_files,
            index=0,
            format_func=lambda f: f"{f} ({datetime.fromtimestamp(os.path.getmtime(os.path.join(output_dir, f))).strftime('%Y-%m-%d %H:%M')})",
            key="visualization_file_selector" # Unique key
        )
        if selected_file:
            file_path = os.path.join(output_dir, selected_file)
            with open(file_path, 'r', encoding='utf-8') as f:
                logger.info(f"Visualization page loading data from: {file_path}")
                return json.load(f)
    except Exception as e:
        st.error(f"Error loading scan data from file: {str(e)}")
        logger.error(f"Error loading scan data from file: {e}", exc_info=True)
    return None

def get_wmi_class_data_from_host(host_wmi_data: Dict[str, Any], target_wmi_class_name: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves specific WMI class data from a host's WMI data,
    trying descriptive name first, then cli_arg.
    """
    if not isinstance(host_wmi_data, dict): return None
    if target_wmi_class_name in host_wmi_data: return host_wmi_data[target_wmi_class_name]
    cli_arg = WMI_CLASS_TO_CLI_ARG_MAP.get(target_wmi_class_name)
    if cli_arg and cli_arg in host_wmi_data: return host_wmi_data[cli_arg]
    return None

def extract_os_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    os_data_list = []
    target_wmi_class = "Win32_OperatingSystem"
    for hostname, data in scan_data.items():
        if not isinstance(data, dict) or "wmi_data" not in data or not data["wmi_data"]: continue
        os_wmi_entry = get_wmi_class_data_from_host(data["wmi_data"], target_wmi_class)
        if os_wmi_entry and os_wmi_entry.get("status") == "collected" and isinstance(os_wmi_entry.get("data"), list) and os_wmi_entry["data"]:
            os_info = os_wmi_entry["data"][0]
            if isinstance(os_info, dict):
                try: memory_gb = int(os_info.get("TotalVisibleMemorySize", 0)) / (1024**2)
                except (ValueError, TypeError): memory_gb = 0.0
                os_data_list.append({
                    "Hostname": hostname, "OS Name": os_info.get("Caption", "N/A"),
                    "Version": os_info.get("Version", "N/A"), "Build Number": os_info.get("BuildNumber", "N/A"),
                    "Architecture": os_info.get("OSArchitecture", "N/A"),
                    "Install Date": os_info.get("InstallDate", "N/A"),
                    "Last Boot": os_info.get("LastBootUpTime", "N/A"),
                    "Memory (GB)": round(memory_gb, 2)})
    return pd.DataFrame(os_data_list)

def extract_processor_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    cpu_data_list = []
    target_wmi_class = "Win32_Processor"
    for hostname, data in scan_data.items():
        if not isinstance(data, dict) or "wmi_data" not in data or not data["wmi_data"]: continue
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
                    except (ValueError, TypeError): cores, logical_processors, max_clock, l2_cache, l3_cache = 0,0,0,0,0
                    cpu_data_list.append({
                        "Hostname": hostname, "Processor": cpu_info.get("Name", "N/A"),
                        "Manufacturer": cpu_info.get("Manufacturer", "N/A"), "Cores": cores,
                        "Logical Processors": logical_processors, "Max Clock Speed (MHz)": max_clock,
                        "L2 Cache (KB)": l2_cache, "L3 Cache (KB)": l3_cache})
    return pd.DataFrame(cpu_data_list)

def extract_disk_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    disk_data_list = []
    target_wmi_class = "Win32_LogicalDisk"
    for hostname, data in scan_data.items():
        if not isinstance(data, dict) or "wmi_data" not in data or not data["wmi_data"]: continue
        logical_disk_wmi_entry = get_wmi_class_data_from_host(data["wmi_data"], target_wmi_class)
        if logical_disk_wmi_entry and logical_disk_wmi_entry.get("status") == "collected" and isinstance(logical_disk_wmi_entry.get("data"), list):
            for disk_info in logical_disk_wmi_entry["data"]:
                if not isinstance(disk_info, dict): continue
                drive_type_val = disk_info.get("DriveType")
                is_fixed_disk = str(drive_type_val) == "3" if isinstance(drive_type_val, (str, int)) else False
                if is_fixed_disk and disk_info.get("Size") is not None:
                    try:
                        size_gb = int(str(disk_info.get("Size", "0"))) / (1024**3)
                        free_gb = int(str(disk_info.get("FreeSpace", "0"))) / (1024**3)
                        if size_gb > 0: # Avoid division by zero for Free (%)
                            disk_data_list.append({
                                "Hostname": hostname, "Drive": disk_info.get("DeviceID", "N/A"),
                                "Volume Name": disk_info.get("VolumeName", ""), "File System": disk_info.get("FileSystem", "N/A"),
                                "Size (GB)": round(size_gb, 2), "Used (GB)": round(size_gb - free_gb, 2),
                                "Free (GB)": round(free_gb, 2), "Free (%)": round((free_gb / size_gb) * 100, 2)})
                        elif size_gb == 0: # Handle zero size disks if they are fixed type
                             disk_data_list.append({
                                "Hostname": hostname, "Drive": disk_info.get("DeviceID", "N/A"),
                                "Volume Name": disk_info.get("VolumeName", ""), "File System": disk_info.get("FileSystem", "N/A"),
                                "Size (GB)": 0.0, "Used (GB)": 0.0, "Free (GB)": 0.0, "Free (%)": 0.0})
                    except (ValueError, TypeError, ZeroDivisionError) as e:
                        logger.warning(f"Could not parse disk data for {hostname} - {disk_info.get('DeviceID', 'N/A')}: {e}. Data: {disk_info}")
    return pd.DataFrame(disk_data_list)

def extract_network_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    network_data_list = []
    target_wmi_class = "Win32_NetworkAdapter"
    for hostname, data in scan_data.items():
        if not isinstance(data, dict) or "wmi_data" not in data or not data["wmi_data"]: continue
        adapter_wmi_entry = get_wmi_class_data_from_host(data["wmi_data"], target_wmi_class)
        if adapter_wmi_entry and adapter_wmi_entry.get("status") == "collected" and isinstance(adapter_wmi_entry.get("data"), list):
            for adapter_info in adapter_wmi_entry["data"]:
                if not isinstance(adapter_info, dict): continue
                
                is_physical = str(adapter_info.get("PhysicalAdapter", "False")).lower() == 'true'
                is_enabled = str(adapter_info.get("NetEnabled", "False")).lower() == 'true'
                mac_address = adapter_info.get("MACAddress")

                if is_physical and is_enabled and mac_address: # Added check for MACAddress to filter out some virtual/non-configured adapters
                    try:
                        speed_val = adapter_info.get("Speed")
                        speed_mbps = int(str(speed_val)) / 1000000 if speed_val is not None else 0.0
                    except (ValueError, TypeError): speed_mbps = 0.0
                    network_data_list.append({
                        "Hostname": hostname, "Adapter Name": adapter_info.get("Name", "N/A"),
                        "Manufacturer": adapter_info.get("Manufacturer", "N/A"),
                        "MAC Address": mac_address,
                        "Speed (Mbps)": speed_mbps, "Adapter Type": adapter_info.get("AdapterType", "N/A")})
    return pd.DataFrame(network_data_list)

def extract_software_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    software_data_list = []
    target_wmi_class = "Win32_Product"
    for hostname, data in scan_data.items():
        if not isinstance(data, dict) or "wmi_data" not in data or not data["wmi_data"]: continue
        software_wmi_entry = get_wmi_class_data_from_host(data["wmi_data"], target_wmi_class)
        if software_wmi_entry and software_wmi_entry.get("status") == "collected" and isinstance(software_wmi_entry.get("data"), list):
            for product in software_wmi_entry["data"]:
                if isinstance(product, dict):
                    software_data_list.append({
                        "Hostname": hostname, "Name": product.get("Name", "N/A"),
                        "Vendor": product.get("Vendor", "N/A"), "Version": product.get("Version", "N/A"),
                        "Install Date": product.get("InstallDate", "N/A")})
    return pd.DataFrame(software_data_list)

def create_os_visualizations(os_data: pd.DataFrame):
    if os_data.empty: st.warning("No operating system data available to visualize."); return
    try:
        st.subheader("Operating System Distribution")
        os_counts = os_data['OS Name'].value_counts().reset_index()
        os_counts.columns = ['OS Name', 'Count']
        fig_os_dist = px.pie(os_counts, values='Count', names='OS Name', title="OS Distribution Across Machines", hole=0.4, color_discrete_sequence=px.colors.qualitative.Plotly)
        st.plotly_chart(fig_os_dist, use_container_width=True)
    except Exception as e: st.error(f"OS Dist Chart Error: {e}"); logger.error("OS Dist Chart Error", exc_info=True)
    try:
        st.subheader("Memory Comparison (GB)")
        fig_mem = px.bar(os_data.sort_values("Memory (GB)", ascending=False), x='Hostname', y='Memory (GB)', title="Total Memory by Machine", color='OS Name', labels={'Memory (GB)': 'Memory (GB)', 'Hostname': 'Machine'}, color_discrete_sequence=px.colors.qualitative.Plotly)
        st.plotly_chart(fig_mem, use_container_width=True)
    except Exception as e: st.error(f"Memory Chart Error: {e}"); logger.error("Memory Chart Error", exc_info=True)
    st.subheader("Operating System Details")
    st.dataframe(os_data[['Hostname', 'OS Name', 'Version', 'Build Number', 'Architecture', 'Install Date', 'Last Boot']], use_container_width=True)

def create_processor_visualizations(cpu_data: pd.DataFrame):
    if not isinstance(cpu_data, pd.DataFrame) or cpu_data.empty:
        st.warning("No valid processor data available to visualize.")
        return

    st.subheader("CPU Core Count by Machine")
    required_initial_cpu_cols = ['Hostname', 'Cores', 'Logical Processors', 'Processor']
    if not all(col in cpu_data.columns for col in required_initial_cpu_cols):
        missing_cols = [col for col in required_initial_cpu_cols if col not in cpu_data.columns]
        st.warning(f"Initial CPU data is missing required column(s): {', '.join(missing_cols)}. Cannot generate core count chart.")
        if 'Hostname' not in cpu_data.columns: return
    else:
        try:
            cpu_core_data = cpu_data.groupby('Hostname', as_index=False).agg(
                Cores_sum=('Cores', 'sum'),
                LogicalProcessors_sum=('Logical Processors', 'sum'),
                ProcessorName_first=('Processor', 'first')
            ).rename(columns={'Cores_sum': 'Cores', 'LogicalProcessors_sum': 'Logical Processors', 'ProcessorName_first': 'ProcessorName'})

            required_plot_cols = ['Hostname', 'Cores', 'LogicalProcessors']
            if not all(col in cpu_core_data.columns for col in required_plot_cols):
                st.warning("CPU core count chart cannot be generated: Missing 'Hostname', 'Cores', or 'LogicalProcessors' after aggregation.")
                logger.warning(f"CPU core count chart: Missing columns after aggregation. Available: {cpu_core_data.columns.tolist()}")
            elif cpu_core_data.empty:
                st.info("No data to display for CPU Core Count chart after aggregation.")
            else:
                cpu_core_data['Cores'] = pd.to_numeric(cpu_core_data['Cores'], errors='coerce').fillna(0)
                cpu_core_data['LogicalProcessors'] = pd.to_numeric(cpu_core_data['LogicalProcessors'], errors='coerce').fillna(0)
                
                fig_cores = px.bar(cpu_core_data.sort_values("LogicalProcessors", ascending=False),
                                   x='Hostname', y=['Cores', 'LogicalProcessors'],
                                   title="CPU Core & Logical Processor Count Comparison",
                                   barmode='group', labels={'value': 'Count', 'variable': 'Type'},
                                   color_discrete_sequence=px.colors.qualitative.Plotly)
                st.plotly_chart(fig_cores, use_container_width=True)
        except Exception as e_agg_plot:
            st.error(f"An error occurred while generating the CPU core count chart: {str(e_agg_plot)}")
            logger.error(f"Error in CPU core count chart generation: {e_agg_plot}", exc_info=True)

    st.subheader("CPU Max Clock Speed (MHz) by Machine")
    required_speed_cols = ['Hostname', 'Max Clock Speed (MHz)', 'Processor']
    if not all(col in cpu_data.columns for col in required_speed_cols) and not cpu_data.empty:
        missing_cols = [col for col in required_speed_cols if col not in cpu_data.columns]
        st.warning(f"CPU data missing columns for Max Clock Speed: {', '.join(missing_cols)}.")
    elif cpu_data.empty:
        st.info("No data for CPU Max Clock Speed chart (original data empty).")
    else:
        try:
            cpu_speed_data = cpu_data.sort_values('Max Clock Speed (MHz)', ascending=False).drop_duplicates(subset=['Hostname'], keep='first').copy()
            cpu_speed_data['Max Clock Speed (MHz)'] = pd.to_numeric(cpu_speed_data['Max Clock Speed (MHz)'], errors='coerce').fillna(0)
            if not cpu_speed_data.empty:
                fig_speed = px.bar(cpu_speed_data.sort_values("Max Clock Speed (MHz)", ascending=False), x='Hostname', y='Max Clock Speed (MHz)', title="Maximum CPU Clock Speed by Machine", color='Processor', labels={'Max Clock Speed (MHz)': 'Clock Speed (MHz)', 'Hostname': 'Machine'}, color_discrete_sequence=px.colors.qualitative.Set2)
                st.plotly_chart(fig_speed, use_container_width=True)
            else: st.info("No data to display for CPU Max Clock Speed chart after processing.")
        except Exception as e_speed_plot: st.error(f"CPU Speed Chart Error: {e_speed_plot}"); logger.error("CPU Speed Chart Error", exc_info=True)

    st.subheader("Processor Type Distribution")
    if 'Processor' not in cpu_data.columns and not cpu_data.empty: st.warning("CPU data missing 'Processor' column.")
    elif cpu_data.empty: st.info("No data for Processor Type Distribution chart (original data empty).")
    else:
        try:
            cpu_counts = cpu_data['Processor'].value_counts().reset_index(); cpu_counts.columns = ['Processor', 'Count']
            if not cpu_counts.empty:
                fig_cpu_dist = px.pie(cpu_counts, values='Count', names='Processor', title="Processor Type Distribution", hole=0.4, color_discrete_sequence=px.colors.qualitative.Pastel)
                st.plotly_chart(fig_cpu_dist, use_container_width=True)
            else: st.info("No data for Processor Type Distribution chart.")
        except Exception as e: st.error(f"CPU Dist Chart Error: {e}"); logger.error("CPU Dist Chart Error", exc_info=True)

def create_disk_visualizations(disk_data: pd.DataFrame):
    if disk_data.empty: st.warning("No disk data available in the scan results."); return
    try:
        st.subheader("Disk Space Usage (GB)")
        disk_usage_df = disk_data.copy()
        disk_usage_df['Drive Label'] = disk_usage_df['Hostname'] + ' - ' + disk_usage_df['Drive']
        fig_disk_usage = px.bar(disk_usage_df.sort_values("Size (GB)", ascending=False), x='Drive Label', y=['Used (GB)', 'Free (GB)'], title="Disk Space Usage by Drive", barmode='stack', labels={'value': 'Size (GB)', 'variable': 'Space Type'}, color_discrete_map={'Used (GB)': px.colors.qualitative.Plotly[0], 'Free (GB)': px.colors.qualitative.Plotly[1]})
        fig_disk_usage.update_xaxes(tickangle=45); st.plotly_chart(fig_disk_usage, use_container_width=True)
    except Exception as e: st.error(f"Disk Usage Chart Error: {e}"); logger.error("Disk Usage Chart Error", exc_info=True)
    try:
        st.subheader("Free Space Percentage by Drive")
        if not disk_data.empty:
            cols = st.columns(min(3, len(disk_data)))
            for i, (_, row) in enumerate(disk_data.iterrows()):
                with cols[i % len(cols)]:
                    fig_gauge = go.Figure(go.Indicator(
                        mode="gauge+number", value=row['Free (%)'],
                        title={'text': f"{row['Hostname']}<br>{row['Drive']} ({row['Volume Name']})", 'font': {'size': 12}},
                        gauge={'axis': {'range': [0, 100]}, 'bar': {'color': "green" if row['Free (%)'] > 20 else ("orange" if row['Free (%)'] > 10 else "red")},
                               'steps': [{'range': [0, 10], 'color': "rgba(255,0,0,0.2)"}, {'range': [10, 20], 'color': "rgba(255,165,0,0.2)"}],
                               'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': 10}}))
                    fig_gauge.update_layout(height=250, margin=dict(l=20, r=20, t=50, b=20)); st.plotly_chart(fig_gauge, use_container_width=True)
    except Exception as e: st.error(f"Disk Gauge Chart Error: {e}"); logger.error("Disk Gauge Chart Error", exc_info=True)

def create_network_visualizations(network_data: pd.DataFrame):
    if network_data.empty: st.warning("No network adapter data available to visualize."); return
    try:
        st.subheader("Network Adapter Speed (Mbps) Comparison")
        fig_net_speed = px.bar(network_data.sort_values("Speed (Mbps)", ascending=False), x='Hostname', y='Speed (Mbps)', color='Adapter Name', title="Network Adapter Speeds by Machine", labels={'Speed (Mbps)': 'Speed (Mbps)', 'Hostname': 'Machine'}, color_discrete_sequence=px.colors.qualitative.Plotly)
        st.plotly_chart(fig_net_speed, use_container_width=True)
    except Exception as e: st.error(f"Net Speed Chart Error: {e}"); logger.error("Net Speed Chart Error", exc_info=True)
    
    if 'Manufacturer' in network_data.columns:
        try:
            st.subheader("Network Adapter Manufacturer Distribution")
            manufacturer_counts = network_data['Manufacturer'].value_counts().reset_index()
            manufacturer_counts.columns = ['Manufacturer', 'Count']
            if not manufacturer_counts.empty:
                fig_mfg_dist = px.pie(manufacturer_counts, values='Count', names='Manufacturer', title="Network Adapter Manufacturers", hole=0.4, color_discrete_sequence=px.colors.qualitative.Set3)
                st.plotly_chart(fig_mfg_dist, use_container_width=True)
            else: st.info("No data for manufacturer distribution.")
        except Exception as e: st.error(f"Net Mfg Dist Chart Error: {e}"); logger.error("Net Mfg Dist Chart Error", exc_info=True)
    else: st.warning("Missing 'Manufacturer' column for network data to create distribution chart.")
    st.subheader("Network Adapter Details")
    st.dataframe(network_data[['Hostname', 'Adapter Name', 'MAC Address', 'Speed (Mbps)', 'Adapter Type']], use_container_width=True)

def create_software_visualizations(software_data: pd.DataFrame):
    if software_data.empty: st.warning("No installed software data available. (Note: Win32_Product query can be slow)."); return
    if 'Name' in software_data.columns:
        try:
            st.subheader("Most Common Software (Top 20)")
            top_software = software_data['Name'].value_counts().reset_index().head(20); top_software.columns = ['Software', 'Count']
            if not top_software.empty:
                fig_common_sw = px.bar(top_software, x='Software', y='Count', title="Top 20 Most Common Software", color='Count', labels={'Count': '# Machines', 'Software': 'Software Name'}, color_continuous_scale=px.colors.sequential.Viridis)
                fig_common_sw.update_xaxes(tickangle=45); st.plotly_chart(fig_common_sw, use_container_width=True)
            else: st.info("No common software data to plot.")
        except Exception as e: st.error(f"Top Software Chart Error: {e}"); logger.error("Top Software Chart Error", exc_info=True)
    else: st.warning("Missing 'Name' column for software data to create Top Software chart.")

    if 'Hostname' in software_data.columns:
        try:
            st.subheader("Software Count by Machine")
            software_by_machine = software_data.groupby('Hostname').size().reset_index(); software_by_machine.columns = ['Hostname', 'Software Count']
            if not software_by_machine.empty:
                fig_sw_count = px.bar(software_by_machine.sort_values("Software Count", ascending=False), x='Hostname', y='Software Count', title="# Installed Software by Machine", color='Software Count', labels={'Software Count': 'Count', 'Hostname': 'Machine'}, color_continuous_scale=px.colors.sequential.Plasma)
                st.plotly_chart(fig_sw_count, use_container_width=True)
            else: st.info("No software count data by machine.")
        except Exception as e: st.error(f"Software Count Chart Error: {e}"); logger.error("Software Count Chart Error", exc_info=True)
    else: st.warning("Missing 'Hostname' column for software data to create Software Count chart.")

    if 'Vendor' in software_data.columns:
        try:
            st.subheader("Software Vendor Distribution (Top 10)")
            vendor_counts = software_data['Vendor'].value_counts().reset_index().head(10); vendor_counts.columns = ['Vendor', 'Count']
            if not vendor_counts.empty:
                fig_vendor_dist = px.pie(vendor_counts, values='Count', names='Vendor', title="Top 10 Software Vendors by Installation Count", hole=0.4, color_discrete_sequence=px.colors.qualitative.Bold)
                st.plotly_chart(fig_vendor_dist, use_container_width=True)
            else: st.info("No vendor data for distribution chart.")
        except Exception as e: st.error(f"Vendor Dist Chart Error: {e}"); logger.error("Vendor Dist Chart Error", exc_info=True)
    else: st.warning("Missing 'Vendor' column for software data to create Vendor Distribution chart.")

def visualization_page(): # This is the function app_gui.py tries to import
    st.header("System Data Visualizations")
    st.markdown("""
    This dashboard provides visual analytics for comparing system data across multiple machines.
    Use the charts and graphs to identify patterns, anomalies, and similarities between systems.
    """)

    scan_data: Optional[Dict[str, Any]] = None
    if "last_scan_results" in st.session_state and st.session_state.last_scan_results:
        scan_data = st.session_state.last_scan_results
        st.info(f"Visualizing data from the last executed scan ({len(scan_data)} machines).")
    else:
        st.markdown("Data is loaded from the most recent scan by default, or you can select a specific JSON report file.")
        scan_data = load_scan_data_from_file_selector()

    if not scan_data:
        st.warning("No scan data available to visualize. Please run a scan or ensure JSON reports are in the 'output_files' directory.")
        return

    if not isinstance(scan_data, dict) or not any(isinstance(val, dict) and ("wmi_data" in val or "registry_data" in val) for val in scan_data.values()):
        st.error("Loaded data is not in the expected format. It should be a dictionary of host data, with each host having 'wmi_data' and/or 'registry_data'.")
        logger.error(f"Visualization: Loaded data not in expected format. Top-level keys: {list(scan_data.keys()) if isinstance(scan_data,dict) else 'Not a dict'}")
        return
        
    st.success(f"Successfully loaded data for {len(scan_data)} machines.")

    viz_tabs = st.tabs(["Operating Systems", "Processors", "Disk Storage", "Network", "Software"])

    with st.spinner("Preparing visualization data..."):
        try:
            os_df = extract_os_data(scan_data)
            cpu_df = extract_processor_data(scan_data)
            disk_df = extract_disk_data(scan_data)
            network_df = extract_network_data(scan_data)
            software_df = extract_software_data(scan_data)
        except Exception as e_extract:
            st.error(f"Error during data extraction for visualizations: {e_extract}")
            logger.error("Error during data extraction for visualizations:", exc_info=True)
            return

    with viz_tabs[0]: create_os_visualizations(os_df)
    with viz_tabs[1]: create_processor_visualizations(cpu_df)
    with viz_tabs[2]: create_disk_visualizations(disk_df)
    with viz_tabs[3]: create_network_visualizations(network_df)
    with viz_tabs[4]: create_software_visualizations(software_df)

if __name__ == "__main__":
    class DummyStreamlitForViz: # Renamed to avoid conflict if app_gui also has a dummy
        session_state = {}
        def header(self, *args, **kwargs): print(f"ST.HEADER: {args}")
        def markdown(self, *args, **kwargs): print(f"ST.MARKDOWN: {args[0][:100]}...")
        def warning(self, *args, **kwargs): print(f"ST.WARNING: {args[0]}")
        def info(self, *args, **kwargs): print(f"ST.INFO: {args[0]}")
        def error(self, *args, **kwargs): print(f"ST.ERROR: {args[0]}")
        def success(self, *args, **kwargs): print(f"ST.SUCCESS: {args[0]}")
        def tabs(self, tab_list):
            print(f"ST.TABS: {tab_list}")
            class DummyTab:
                def __enter__(self): return self
                def __exit__(self, type, value, traceback): pass
                def warning(self, *args, **kwargs): print(f"  TAB.WARNING: {args[0]}")
                def info(self, *args, **kwargs): print(f"  TAB.INFO: {args[0]}")
                def subheader(self, *args, **kwargs): print(f"  TAB.SUBHEADER: {args[0]}")
                def plotly_chart(self, *args, **kwargs): print(f"  TAB.PLOTLY_CHART: Plotly chart shown for {args[0].layout.title.text if args[0].layout.title else 'Unknown Chart'}.")
                def dataframe(self, *args, **kwargs): print(f"  TAB.DATAFRAME: DF with shape {args[0].shape if hasattr(args[0], 'shape') else 'N/A'} shown.")
                def columns(self, *args_cols, **kwargs_cols): return [self] * (args_cols[0] if isinstance(args_cols[0],int) else len(args_cols[0]))
                def error(self, *args, **kwargs): print(f"  TAB.ERROR: {args[0]}")


            return [DummyTab() for _ in tab_list]
        def spinner(self, *args, **kwargs):
            print(f"ST.SPINNER: {args}")
            class DummySpinner:
                def __enter__(self): return self
                def __exit__(self, type, value, traceback): pass
            return DummySpinner()
        def selectbox(self, *args, **kwargs): print(f"ST.SELECTBOX: {args[0]}"); return kwargs.get("options",[None])[0]
        def sidebar(self): return self # For st.sidebar.warning
        def button(self, *args, **kwargs): print(f"ST.BUTTON: {args[0]}"); return False

    if 'st' not in sys.modules or not hasattr(st, 'tabs'):
        st = DummyStreamlitForViz() # type: ignore

    sample_wmi_options_for_test_viz = {
        "os": {"wmi_class": "Win32_OperatingSystem", "cli_arg": "o"},
        "cpu": {"wmi_class": "Win32_Processor", "cli_arg": "p"},
        "disk": {"wmi_class": "Win32_LogicalDisk", "cli_arg": "l"},
        "netadapter": {"wmi_class": "Win32_NetworkAdapter", "cli_arg": "n"}, # Note: cli_arg might differ
        "software": {"wmi_class": "Win32_Product", "cli_arg": "a"}
    }
    if not WMI_OPTIONS:
        WMI_OPTIONS.update(sample_wmi_options_for_test_viz)
        WMI_CLASS_TO_CLI_ARG_MAP.update({v['wmi_class']: v['cli_arg'] for k,v in WMI_OPTIONS.items() if isinstance(v,dict) and 'wmi_class' in v and 'cli_arg' in v})

    dummy_scan_data_for_viz_test = {
        f"host{i}": {
            "timestamp": datetime.now().isoformat(),
            "wmi_data": {
                "Win32_OperatingSystem": {"status": "collected", "count": 1, "data": [{"Caption": f"OS {i}", "Version": "10.0", "OSArchitecture": "64-bit", "TotalVisibleMemorySize": str(16000000 + i*1000)}]},
                "Win32_Processor": {"status": "collected", "count": 1, "data": [{"Name": f"CPU Type {i%2}", "NumberOfCores": 2+i%3, "NumberOfLogicalProcessors": 4+ (i%3)*2, "MaxClockSpeed": 2000 + i*100}]},
                "Win32_LogicalDisk": {"status": "collected", "count": 1, "data": [{"DeviceID": "C:", "DriveType": "3", "Size": str(500*1024**3 + i*10*1024**3), "FreeSpace": str(100*1024**3 + i*5*1024**3), "VolumeName": "OS", "FileSystem": "NTFS"}]},
                "Win32_NetworkAdapter": {"status": "collected", "count": 1, "data": [{"Name": f"Adapter {i}", "PhysicalAdapter": "True", "NetEnabled": "True", "Speed": str(1000000000 + i*100000), "MACAddress": f"00:11:22:33:44:{i:02X}"}]},
                "Win32_Product": {"status": "collected", "count": 1, "data": [{"Name": f"Software {(i%5)+1}", "Vendor": f"Vendor {(i%3)+1}"}]}
            }
        } for i in range(1, 9)
    }
    st.session_state["last_scan_results"] = dummy_scan_data_for_viz_test
    visualization_page()