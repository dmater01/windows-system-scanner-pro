"""
Visualization Dashboard for Windows System Scanner Pro

This module provides charts and graphs for analyzing and comparing system data
across multiple machines.
"""

import streamlit as st
import os
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from typing import Dict, Any, List, Optional

def load_scan_data() -> Optional[Dict[str, Any]]:
    """
    Load the most recent scan data or the data selected by the user.
    
    Returns:
        Dictionary containing scan data if available, None otherwise
    """
    # First check if we have data in session state from a recent scan
    if "last_scan_results" in st.session_state and st.session_state.last_scan_results:
        return st.session_state.last_scan_results
        
    # If not, try to load from file system
    try:
        output_dir = "output_files"
        if not os.path.exists(output_dir):
            return None
            
        json_files = [f for f in os.listdir(output_dir) if f.endswith(".json")]
        
        if not json_files:
            return None
            
        # Sort by modification time (newest first)
        json_files.sort(key=lambda f: os.path.getmtime(os.path.join(output_dir, f)), reverse=True)
        
        # Let user select which file to load (defaulting to most recent)
        selected_file = st.selectbox(
            "Select scan data file to visualize:",
            json_files,
            index=0,
            format_func=lambda f: f"{f} ({datetime.fromtimestamp(os.path.getmtime(os.path.join(output_dir, f))).strftime('%Y-%m-%d %H:%M')})"
        )
        
        # Load the selected file
        if selected_file:
            with open(os.path.join(output_dir, selected_file), 'r') as f:
                return json.load(f)
                
    except Exception as e:
        st.error(f"Error loading scan data: {str(e)}")
        
    return None

def extract_os_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    """
    Extract operating system information from scan results.
    
    Args:
        scan_data: Dictionary containing scan results
        
    Returns:
        DataFrame with OS information across machines
    """
    os_data = []
    
    for hostname, data in scan_data.items():
        if "wmi_data" not in data or not data["wmi_data"]:
            continue
            
        wmi_data = data["wmi_data"]
        
        # Extract OS information if available
        if "Win32_OperatingSystem" in wmi_data and wmi_data["Win32_OperatingSystem"].get("data"):
            os_info = wmi_data["Win32_OperatingSystem"]["data"][0] if wmi_data["Win32_OperatingSystem"]["data"] else {}
            
            os_data.append({
                "Hostname": hostname,
                "OS Name": os_info.get("Caption", "Unknown"),
                "Version": os_info.get("Version", "Unknown"),
                "Build Number": os_info.get("BuildNumber", "Unknown"),
                "Architecture": os_info.get("OSArchitecture", "Unknown"),
                "Install Date": os_info.get("InstallDate", "Unknown"),
                "Last Boot": os_info.get("LastBootUpTime", "Unknown"),
                "Memory (GB)": round(int(os_info.get("TotalVisibleMemorySize", 0)) / (1024 * 1024), 2)
            })
    
    return pd.DataFrame(os_data)

def extract_processor_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    """
    Extract processor information from scan results.
    
    Args:
        scan_data: Dictionary containing scan results
        
    Returns:
        DataFrame with processor information across machines
    """
    cpu_data = []
    
    for hostname, data in scan_data.items():
        if "wmi_data" not in data or not data["wmi_data"]:
            continue
            
        wmi_data = data["wmi_data"]
        
        # Extract processor information if available
        if "Win32_Processor" in wmi_data and wmi_data["Win32_Processor"].get("data"):
            for cpu_info in wmi_data["Win32_Processor"]["data"]:
                cpu_data.append({
                    "Hostname": hostname,
                    "Processor": cpu_info.get("Name", "Unknown"),
                    "Manufacturer": cpu_info.get("Manufacturer", "Unknown"),
                    "Cores": int(cpu_info.get("NumberOfCores", 0)),
                    "Logical Processors": int(cpu_info.get("NumberOfLogicalProcessors", 0)),
                    "Max Clock Speed (MHz)": int(cpu_info.get("MaxClockSpeed", 0)),
                    "L2 Cache (KB)": int(cpu_info.get("L2CacheSize", 0)),
                    "L3 Cache (KB)": int(cpu_info.get("L3CacheSize", 0))
                })
    
    return pd.DataFrame(cpu_data)

def extract_disk_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    """
    Extract disk information from scan results.
    
    Args:
        scan_data: Dictionary containing scan results
        
    Returns:
        DataFrame with disk information across machines
    """
    disk_data = []
    
    for hostname, data in scan_data.items():
        if "wmi_data" not in data or not data["wmi_data"]:
            continue
            
        wmi_data = data["wmi_data"]
        
        # Extract disk information if available
        if "Win32_LogicalDisk" in wmi_data and wmi_data["Win32_LogicalDisk"].get("data"):
            for disk_info in wmi_data["Win32_LogicalDisk"]["data"]:
                # Only include fixed disks with valid size info
                if disk_info.get("DriveType") == "3" and disk_info.get("Size"):
                    size_gb = int(disk_info.get("Size", 0)) / (1024 * 1024 * 1024)
                    free_gb = int(disk_info.get("FreeSpace", 0)) / (1024 * 1024 * 1024)
                    used_gb = size_gb - free_gb
                    
                    disk_data.append({
                        "Hostname": hostname,
                        "Drive": disk_info.get("DeviceID", "Unknown"),
                        "Volume Name": disk_info.get("VolumeName", ""),
                        "File System": disk_info.get("FileSystem", "Unknown"),
                        "Size (GB)": round(size_gb, 2),
                        "Used (GB)": round(used_gb, 2),
                        "Free (GB)": round(free_gb, 2),
                        "Free (%)": round((free_gb / size_gb) * 100, 2) if size_gb > 0 else 0
                    })
    
    return pd.DataFrame(disk_data)

def extract_network_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    """
    Extract network adapter information from scan results.
    
    Args:
        scan_data: Dictionary containing scan results
        
    Returns:
        DataFrame with network adapter information across machines
    """
    network_data = []
    
    for hostname, data in scan_data.items():
        if "wmi_data" not in data or not data["wmi_data"]:
            continue
            
        wmi_data = data["wmi_data"]
        
        # Extract network adapter information if available
        if "Win32_NetworkAdapter" in wmi_data and wmi_data["Win32_NetworkAdapter"].get("data"):
            for adapter_info in wmi_data["Win32_NetworkAdapter"]["data"]:
                # Only include physical adapters that aren't disabled
                if adapter_info.get("PhysicalAdapter") == "True" and adapter_info.get("NetEnabled") == "True":
                    network_data.append({
                        "Hostname": hostname,
                        "Adapter Name": adapter_info.get("Name", "Unknown"),
                        "Manufacturer": adapter_info.get("Manufacturer", "Unknown"),
                        "MAC Address": adapter_info.get("MACAddress", "Unknown"),
                        "Speed (Mbps)": int(adapter_info.get("Speed", 0)) / 1000000 if adapter_info.get("Speed") else 0,
                        "Adapter Type": adapter_info.get("AdapterType", "Unknown")
                    })
    
    return pd.DataFrame(network_data)

def extract_software_data(scan_data: Dict[str, Any]) -> pd.DataFrame:
    """
    Extract installed software information from scan results.
    
    Args:
        scan_data: Dictionary containing scan results
        
    Returns:
        DataFrame with software information across machines
    """
    software_data = []
    
    for hostname, data in scan_data.items():
        if "wmi_data" not in data or not data["wmi_data"]:
            continue
            
        wmi_data = data["wmi_data"]
        
        # Extract software information if available
        if "Win32_Product" in wmi_data and wmi_data["Win32_Product"].get("data"):
            for product in wmi_data["Win32_Product"]["data"]:
                software_data.append({
                    "Hostname": hostname,
                    "Name": product.get("Name", "Unknown"),
                    "Vendor": product.get("Vendor", "Unknown"),
                    "Version": product.get("Version", "Unknown"),
                    "Install Date": product.get("InstallDate", "Unknown")
                })
    
    return pd.DataFrame(software_data)

def create_os_visualizations(os_data: pd.DataFrame):
    """
    Create visualizations for operating system data.
    
    Args:
        os_data: DataFrame containing OS information
    """
    if os_data.empty:
        st.warning("No operating system data available in the scan results.")
        return
        
    # OS Distribution pie chart
    st.subheader("Operating System Distribution")
    os_counts = os_data['OS Name'].value_counts().reset_index()
    os_counts.columns = ['OS Name', 'Count']
    
    fig = px.pie(os_counts, values='Count', names='OS Name', 
                title="OS Distribution Across Machines",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Plotly)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Memory comparison bar chart
    st.subheader("Memory Comparison")
    fig = px.bar(os_data, x='Hostname', y='Memory (GB)', 
                title="Total Memory by Machine",
                color='OS Name',
                labels={'Memory (GB)': 'Memory (GB)', 'Hostname': 'Machine'},
                color_discrete_sequence=px.colors.qualitative.Plotly)
    
    fig.update_layout(xaxis={'categoryorder':'total descending'})
    st.plotly_chart(fig, use_container_width=True)
    
    # OS Version information as a table
    st.subheader("Operating System Details")
    st.dataframe(os_data[['Hostname', 'OS Name', 'Version', 'Build Number', 'Architecture', 'Install Date']])

def create_processor_visualizations(cpu_data: pd.DataFrame):
    """
    Create visualizations for processor data.
    
    Args:
        cpu_data: DataFrame containing processor information
    """
    if cpu_data.empty:
        st.warning("No processor data available in the scan results.")
        return
        
    # Processor cores by machine
    st.subheader("CPU Cores by Machine")
    fig = px.bar(cpu_data, x='Hostname', y=['Cores', 'Logical Processors'],
                title="CPU Core Count Comparison",
                barmode='group',
                labels={'value': 'Count', 'variable': 'Type'},
                color_discrete_sequence=px.colors.qualitative.Plotly)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Processor clock speed comparison
    st.subheader("CPU Clock Speed Comparison")
    fig = px.bar(cpu_data, x='Hostname', y='Max Clock Speed (MHz)',
                title="Maximum CPU Clock Speed by Machine",
                color='Processor',
                labels={'Max Clock Speed (MHz)': 'Clock Speed (MHz)', 'Hostname': 'Machine'},
                color_discrete_sequence=px.colors.qualitative.Set2)
    
    fig.update_layout(xaxis={'categoryorder':'total descending'})
    st.plotly_chart(fig, use_container_width=True)
    
    # Processor distribution pie chart
    st.subheader("Processor Distribution")
    cpu_counts = cpu_data['Processor'].value_counts().reset_index()
    cpu_counts.columns = ['Processor', 'Count']
    
    fig = px.pie(cpu_counts, values='Count', names='Processor', 
                title="Processor Distribution Across Machines",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Plotly)
    
    st.plotly_chart(fig, use_container_width=True)

def create_disk_visualizations(disk_data: pd.DataFrame):
    """
    Create visualizations for disk data.
    
    Args:
        disk_data: DataFrame containing disk information
    """
    if disk_data.empty:
        st.warning("No disk data available in the scan results.")
        return
        
    # Disk space usage stacked bar chart
    st.subheader("Disk Space Usage")
    
    # Create a custom dataframe for the stacked bar chart
    disk_usage_df = disk_data.copy()
    disk_usage_df['Drive Label'] = disk_usage_df['Hostname'] + ' - ' + disk_usage_df['Drive']
    
    fig = px.bar(disk_usage_df, x='Drive Label', y=['Used (GB)', 'Free (GB)'],
                title="Disk Space Usage by Drive",
                barmode='stack',
                labels={'value': 'Size (GB)', 'variable': 'Type'},
                color_discrete_map={'Used (GB)': '#ff7f0e', 'Free (GB)': '#2ca02c'})
    
    fig.update_layout(xaxis={'categoryorder':'total descending'})
    st.plotly_chart(fig, use_container_width=True)
    
    # Disk free space percentage gauge charts
    st.subheader("Free Space Percentage by Drive")
    
    # Create multi-column layout for gauge charts
    columns = st.columns(3)
    
    # Create a gauge chart for each drive
    for i, (_, row) in enumerate(disk_usage_df.iterrows()):
        col_idx = i % 3
        
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=row['Free (%)'],
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': f"{row['Hostname']} - {row['Drive']}"},
            gauge={
                'axis': {'range': [0, 100]},
                'bar': {'color': "darkgreen" if row['Free (%)'] > 20 else "darkorange" if row['Free (%)'] > 10 else "darkred"},
                'steps': [
                    {'range': [0, 10], 'color': "lightgray"},
                    {'range': [10, 20], 'color': "lightgray"},
                    {'range': [20, 100], 'color': "lightgray"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 10
                }
            }
        ))
        
        fig.update_layout(height=200)
        columns[col_idx].plotly_chart(fig, use_container_width=True)

def create_network_visualizations(network_data: pd.DataFrame):
    """
    Create visualizations for network adapter data.
    
    Args:
        network_data: DataFrame containing network adapter information
    """
    if network_data.empty:
        st.warning("No network adapter data available in the scan results.")
        return
        
    # Network adapter speed comparison
    st.subheader("Network Adapter Speed Comparison")
    fig = px.bar(network_data, x='Hostname', y='Speed (Mbps)',
                title="Network Adapter Speeds by Machine",
                color='Adapter Name',
                labels={'Speed (Mbps)': 'Speed (Mbps)', 'Hostname': 'Machine'},
                color_discrete_sequence=px.colors.qualitative.Plotly)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Network adapter manufacturer distribution
    st.subheader("Network Adapter Manufacturer Distribution")
    manufacturer_counts = network_data['Manufacturer'].value_counts().reset_index()
    manufacturer_counts.columns = ['Manufacturer', 'Count']
    
    fig = px.pie(manufacturer_counts, values='Count', names='Manufacturer', 
                title="Network Adapter Manufacturers",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Set3)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Network adapter details table
    st.subheader("Network Adapter Details")
    st.dataframe(network_data[['Hostname', 'Adapter Name', 'MAC Address', 'Speed (Mbps)', 'Adapter Type']])

def create_software_visualizations(software_data: pd.DataFrame):
    """
    Create visualizations for installed software data.
    
    Args:
        software_data: DataFrame containing installed software information
    """
    if software_data.empty:
        st.warning("No software data available in the scan results.")
        return
        
    # Most common software across machines
    st.subheader("Most Common Software")
    
    # Get the 20 most common software
    top_software = software_data['Name'].value_counts().reset_index().head(20)
    top_software.columns = ['Software', 'Count']
    
    fig = px.bar(top_software, x='Software', y='Count',
                title="Top 20 Most Common Software Across Machines",
                color='Count',
                labels={'Count': 'Number of Machines', 'Software': 'Software Name'},
                color_continuous_scale=px.colors.sequential.Viridis)
    
    fig.update_layout(xaxis={'categoryorder':'total descending'})
    fig.update_xaxes(tickangle=45)
    st.plotly_chart(fig, use_container_width=True)
    
    # Software count by machine
    st.subheader("Software Count by Machine")
    software_by_machine = software_data.groupby('Hostname').size().reset_index()
    software_by_machine.columns = ['Hostname', 'Software Count']
    
    fig = px.bar(software_by_machine, x='Hostname', y='Software Count',
                title="Number of Installed Software by Machine",
                color='Software Count',
                labels={'Software Count': 'Count', 'Hostname': 'Machine'},
                color_continuous_scale=px.colors.sequential.Viridis)
    
    fig.update_layout(xaxis={'categoryorder':'total descending'})
    st.plotly_chart(fig, use_container_width=True)
    
    # Software vendor distribution
    st.subheader("Software Vendor Distribution")
    vendor_counts = software_data['Vendor'].value_counts().reset_index().head(10)
    vendor_counts.columns = ['Vendor', 'Count']
    
    fig = px.pie(vendor_counts, values='Count', names='Vendor', 
                title="Top 10 Software Vendors",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Bold)
    
    st.plotly_chart(fig, use_container_width=True)

def visualization_page():
    """
    Display the visualization dashboard for system data analysis.
    """
    st.header("System Data Visualizations")
    st.markdown("""
    This dashboard provides visual analytics for comparing system data across multiple machines.
    Use the charts and graphs to identify patterns, anomalies, and similarities between systems.
    """)
    
    # Load scan data
    scan_data = load_scan_data()
    
    if not scan_data:
        st.warning("No scan data available. Please run a scan with JSON output format first.")
        return
    
    # Show basic scan info
    st.info(f"Loaded scan data with {len(scan_data)} machines")
    
    # Create tabs for different visualization categories
    viz_tabs = st.tabs([
        "Operating Systems", 
        "Processors", 
        "Disk Storage", 
        "Network", 
        "Software"
    ])
    
    # Extract and prepare data for each category
    with st.spinner("Preparing visualization data..."):
        os_data = extract_os_data(scan_data)
        cpu_data = extract_processor_data(scan_data)
        disk_data = extract_disk_data(scan_data)
        network_data = extract_network_data(scan_data)
        software_data = extract_software_data(scan_data)
    
    # Create visualizations for each category
    with viz_tabs[0]:
        create_os_visualizations(os_data)
        
    with viz_tabs[1]:
        create_processor_visualizations(cpu_data)
        
    with viz_tabs[2]:
        create_disk_visualizations(disk_data)
        
    with viz_tabs[3]:
        create_network_visualizations(network_data)
        
    with viz_tabs[4]:
        create_software_visualizations(software_data)