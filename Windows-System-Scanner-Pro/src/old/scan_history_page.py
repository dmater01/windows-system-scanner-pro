"""
Scan History Dashboard for Windows System Scanner Pro

This module provides the UI for viewing and managing scan history records.
"""

import streamlit as st
import os
import json
from datetime import datetime
from typing import Dict, List, Any, Optional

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

def scan_history_page():
    """
    Display and manage scan history.
    
    This function renders the scan history dashboard UI, allowing users to:
    - View a list of past scans
    - Filter and search through scan history
    - View detailed information about specific scans
    - Open scan reports
    """
    st.title("Scan History Dashboard")
    
    # Initialize history manager
    history_manager = ScanHistoryManager()
    
    # Display page description
    st.write("""
    View and manage your scan history. Select a scan to view detailed information, or use the
    filters to narrow down your search.
    """)
    
    # Add filtering options in a sidebar
    with st.sidebar:
        st.subheader("Filter Options")
        
        # Date range filter
        st.write("Date Range Filter (Coming Soon)")
        # start_date = st.date_input("Start Date")
        # end_date = st.date_input("End Date")
        
        # Output format filter
        format_options = ["All Formats", "JSON", "XML", "HTML", "CSV", "Excel"]
        selected_format = st.selectbox(
            "Filter by Output Format:",
            format_options,
            index=0
        )
        
        # Target count filter
        st.write("Target Count Range")
        min_targets = st.number_input("Minimum Targets", min_value=0, value=0, step=1)
        max_targets = st.number_input("Maximum Targets", min_value=0, value=100, step=1)
        
        # Status filter
        status_options = ["All Statuses", "Success", "Partial Success", "Failed"]
        selected_status = st.selectbox(
            "Filter by Status:",
            status_options,
            index=0
        )
        
        # Apply filters button
        apply_filter = st.button("Apply Filters")
    
    # Load scan history data
    all_history = history_manager.get_scan_history(limit=50)  # Limit to most recent 50 scans by default
    
    if not all_history:
        st.info("No scan history records found. Complete a scan to see it in your history.")
        return
    
    # Apply filters (basic implementation)
    filtered_history = all_history.copy()
    if selected_format != "All Formats":
        filtered_history = [
            scan for scan in filtered_history 
            if scan.get("output_format", "").lower() == selected_format.lower()
        ]
    
    if min_targets > 0 or max_targets < 100:
        filtered_history = [
            scan for scan in filtered_history
            if scan.get("targets", {}).get("total", 0) >= min_targets and
            scan.get("targets", {}).get("total", 0) <= max_targets
        ]
    
    if selected_status != "All Statuses":
        # Simple status mapping logic
        if selected_status == "Success":
            filtered_history = [
                scan for scan in filtered_history
                if scan.get("targets", {}).get("failed", 0) == 0
            ]
        elif selected_status == "Partial Success":
            filtered_history = [
                scan for scan in filtered_history
                if scan.get("targets", {}).get("successful", 0) > 0 and
                scan.get("targets", {}).get("failed", 0) > 0
            ]
        elif selected_status == "Failed":
            filtered_history = [
                scan for scan in filtered_history
                if scan.get("targets", {}).get("successful", 0) == 0 and
                scan.get("targets", {}).get("total", 0) > 0
            ]
    
    # Display count of filtered records
    st.caption(f"Showing {len(filtered_history)} of {len(all_history)} scan records")
    
    # Create a table view of scan history
    if filtered_history:
        # Use containers for better organization
        history_container = st.container()
        
        with history_container:
            # Create a tabular display of scan history
            cols = st.columns([2, 1, 1, 1, 1, 1])
            headers = ["Timestamp", "Duration", "Targets", "Success", "Failed", "Format"]
            
            # Column headers
            for i, header in enumerate(headers):
                cols[i].markdown(f"**{header}**")
            
            # Add a separator line
            st.markdown("---")
            
            # Display each scan record as a row
            for scan in filtered_history:
                # Prepare data for this row
                scan_timestamp = format_timestamp(scan.get("timestamp", ""))
                duration = format_duration(scan.get("duration_seconds", 0))
                target_total = scan.get("targets", {}).get("total", 0)
                target_success = scan.get("targets", {}).get("successful", 0)
                target_failed = scan.get("targets", {}).get("failed", 0)
                output_format = scan.get("output_format", "").upper()
                
                # Create a clickable row
                row_cols = st.columns([2, 1, 1, 1, 1, 1])
                
                # Make the timestamp a button that expands details
                if row_cols[0].button(scan_timestamp, key=f"scan_{scan.get('scan_id', '')}"):
                    st.session_state.selected_scan_id = scan.get("scan_id")
                
                # Fill in the rest of the row
                row_cols[1].write(duration)
                row_cols[2].write(str(target_total))
                row_cols[3].write(str(target_success))
                row_cols[4].write(str(target_failed))
                row_cols[5].write(output_format)
                
                # Add a light separator between rows
                st.markdown("<hr style='margin: 0; padding: 0; opacity: 0.3;'>", unsafe_allow_html=True)
            
        # Display detailed information for the selected scan
        if "selected_scan_id" in st.session_state:
            # Find the selected scan
            selected_scan = next(
                (scan for scan in all_history if scan.get("scan_id") == st.session_state.selected_scan_id),
                None
            )
            
            if selected_scan:
                st.markdown("---")
                st.subheader(f"Scan Details: {format_timestamp(selected_scan.get('timestamp', ''))}")
                
                # Create tabs for different sections of scan details
                detail_tabs = st.tabs(["Summary", "Configuration", "Targets", "Reports"])
                
                # Summary tab
                with detail_tabs[0]:
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Total Targets", selected_scan.get("targets", {}).get("total", 0))
                    col1.metric("Output Format", selected_scan.get("output_format", "").upper())
                    
                    col2.metric("Successful", selected_scan.get("targets", {}).get("successful", 0))
                    col2.metric("Duration", format_duration(selected_scan.get("duration_seconds", 0)))
                    
                    col3.metric("Failed", selected_scan.get("targets", {}).get("failed", 0))
                    
                    # Add scan timestamp details
                    st.markdown("#### Timestamps")
                    st.write(f"Started: {format_timestamp(selected_scan.get('timestamp', ''))}")
                    if "duration_seconds" in selected_scan:
                        timestamp = selected_scan.get("timestamp", "")
                        if timestamp:
                            try:
                                start_time = datetime.fromisoformat(timestamp)
                                end_time = start_time.timestamp() + selected_scan.get("duration_seconds", 0)
                                end_time_str = datetime.fromtimestamp(end_time).isoformat()
                                st.write(f"Completed: {format_timestamp(end_time_str)}")
                            except (ValueError, TypeError):
                                st.write("Completed: Unknown")
                
                # Configuration tab
                with detail_tabs[1]:
                    # Display sanitized configuration
                    config = selected_scan.get("config", {})
                    
                    # Selected WMI options
                    if "wmi_options" in config and config["wmi_options"]:
                        st.markdown("#### WMI Data Collection Options")
                        st.write(", ".join(config["wmi_options"]))
                    
                    # Selected Registry options
                    if "registry_options" in config and config["registry_options"]:
                        st.markdown("#### Registry Data Collection Options")
                        st.write(", ".join(config["registry_options"]))
                    
                    # Target sources
                    st.markdown("#### Target Sources")
                    if config.get("scan_local_machine"):
                        st.write("✅ Local Machine")
                    else:
                        st.write("❌ Local Machine")
                        
                    if config.get("scan_remote_machines"):
                        st.write("✅ Remote Machines")
                        st.write(f"Source: {config.get('target_source', 'Unknown')}")
                        
                        if config.get("target_source") == "domain":
                            st.write(f"Domain: {config.get('domain_name', 'Unknown')}")
                        elif config.get("target_source") == "ad":
                            st.write(f"AD Path: {config.get('ad_path', 'Default')}")
                    else:
                        st.write("❌ Remote Machines")
                
                # Targets tab
                with detail_tabs[2]:
                    target_list = selected_scan.get("targets", {}).get("target_list", [])
                    if target_list:
                        st.markdown(f"#### Target Computers ({len(target_list)})")
                        
                        # Show targets in a table with their status
                        results_summary = selected_scan.get("results_summary", {})
                        
                        target_data = {
                            "Target": [],
                            "Status": [],
                            "Data Collected": []
                        }
                        
                        for target in target_list:
                            target_info = results_summary.get(target, {})
                            status = target_info.get("status", "unknown")
                            
                            # Clean up data types collected
                            data_types = target_info.get("data_types_collected", [])
                            data_types = [t for t in data_types if t]  # Remove None values
                            data_types_str = ", ".join(data_types) if data_types else "None"
                            
                            target_data["Target"].append(target)
                            target_data["Status"].append(
                                "✅ Success" if status == "success" else "❌ Failed"
                            )
                            target_data["Data Collected"].append(data_types_str)
                        
                        # Display as a table
                        st.dataframe(target_data)
                    else:
                        st.info("No target information available.")
                
                # Reports tab
                with detail_tabs[3]:
                    report_paths = selected_scan.get("report_paths", {})
                    if report_paths:
                        st.markdown("#### Generated Reports")
                        
                        for report_format, report_path in report_paths.items():
                            # Check if the file exists
                            if os.path.exists(report_path):
                                st.success(f"{report_format.upper()} Report: {os.path.basename(report_path)}")
                                st.write(f"Path: {report_path}")
                                
                                # Option to view file content for text-based formats
                                if report_format.lower() in ["json", "xml", "html", "csv"]:
                                    if st.button(f"View {report_format.upper()} Content", key=f"view_{report_format}_{selected_scan.get('scan_id')}"):
                                        try:
                                            with open(report_path, 'r') as f:
                                                content = f.read()
                                                st.code(content)
                                        except Exception as e:
                                            st.error(f"Error reading file: {str(e)}")
                            else:
                                st.warning(f"{report_format.upper()} Report file not found: {report_path}")
                    else:
                        st.info("No report files were generated for this scan.")
                
                # Add option to clear selection
                if st.button("Close Details", key="close_details"):
                    del st.session_state.selected_scan_id
                    st.rerun()
    else:
        st.warning("No scan records match the applied filters.")

if __name__ == "__main__":
    scan_history_page()