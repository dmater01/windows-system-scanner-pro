"""
Search Results Dashboard for Windows System Scanner Pro

This module provides the UI for searching through scan results by hostname or IP address.
"""

import streamlit as st
import os
import json
from datetime import datetime

from src.core_logic.reporting import ReportGenerationService

def search_results_page():
    """
    Display the search interface for finding specific computers in scan results.
    
    This function renders the search UI, allowing users to:
    - Search for specific computers by hostname or IP address
    - View detailed information about matching computers
    - Easily browse through multiple matches if found
    """
    st.header("Search Computer Data")
    
    # First, check if we have scan results to search through
    if "last_scan_results" not in st.session_state or not st.session_state.last_scan_results:
        # Try to load the latest JSON report from file system if available
        try:
            output_dir = "output_files"
            json_files = [f for f in os.listdir(output_dir) if f.endswith(".json")]
            
            if not json_files:
                st.warning("No scan results available. Please run a scan with JSON output format first.")
                return
                
            # Sort by modification time (newest first)
            json_files.sort(key=lambda f: os.path.getmtime(os.path.join(output_dir, f)), reverse=True)
            latest_json = json_files[0]
            
            # Load the latest JSON file
            with open(os.path.join(output_dir, latest_json), 'r') as f:
                st.session_state.last_scan_results = json.load(f)
                
            st.success(f"Loaded scan results from: {latest_json}")
            
        except (FileNotFoundError, IndexError, json.JSONDecodeError) as e:
            st.warning("No scan results available. Please run a scan with JSON output format first.")
            st.error(f"Error loading scan results: {str(e)}")
            return
    
    # Create a search interface
    st.subheader("Search by Hostname or IP Address")
    st.write("Enter a hostname or IP address to search for a specific computer in the scan results.")
    
    # Create search input and button
    col1, col2 = st.columns([3, 1])
    search_term = col1.text_input("Search term:", placeholder="Enter hostname or IP address", key="search_term_input")
    search_clicked = col2.button("Search", key="search_button")
    
    # Process search when button is clicked
    if search_clicked or ("search_term_input" in st.session_state and st.session_state.search_term_input.strip()):
        if not search_term:
            st.warning("Please enter a hostname or IP address to search for.")
        else:
            with st.spinner(f"Searching for '{search_term}'..."):
                # Use the search function to find matching computer data
                search_result = ReportGenerationService.find_computer_data(
                    st.session_state.last_scan_results, 
                    search_term
                )
                
                # Display search results
                if search_result:
                    st.success(f"Found results matching '{search_term}'")
                    
                    # Show a summary first
                    for hostname, data in search_result.items():
                        st.subheader(f"Computer: {hostname}")
                        
                        # Display any errors for this target
                        if data.get("errors"):
                            st.error("Errors encountered during scan:")
                            for err in data["errors"]:
                                st.markdown(f"- {err}")
                        
                        # Show tabs for different data types
                        data_tabs = st.tabs(["Overview", "WMI Data", "Registry Data", "Raw JSON"])
                        
                        # Overview tab
                        with data_tabs[0]:
                            # Display basic information
                            if "timestamp" in data:
                                scan_time = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
                                st.info(f"Scan performed: {scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
                            
                            # Display summary of collected data
                            st.markdown("### Data Collection Summary")
                            
                            # WMI data summary
                            if "wmi_data" in data and data["wmi_data"]:
                                wmi_classes = len(data["wmi_data"])
                                wmi_items = sum(wmi_class.get("count", 0) for wmi_class in data["wmi_data"].values())
                                st.metric("WMI Classes Collected", wmi_classes)
                                st.metric("Total WMI Items", wmi_items)
                            else:
                                st.warning("No WMI data was collected for this computer.")
                            
                            # Registry data summary
                            if "registry_data" in data and data["registry_data"]:
                                reg_keys = len(data["registry_data"])
                                st.metric("Registry Keys Collected", reg_keys)
                            else:
                                st.warning("No Registry data was collected for this computer.")
                        
                        # WMI Data tab
                        with data_tabs[1]:
                            if "wmi_data" in data and data["wmi_data"]:
                                st.markdown("### WMI Classes")
                                
                                # Create a table of WMI data collected
                                wmi_table_data = {"WMI Class": [], "Status": [], "Items": []}
                                for wmi_class, wmi_result in data["wmi_data"].items():
                                    wmi_table_data["WMI Class"].append(wmi_class)
                                    wmi_table_data["Status"].append(wmi_result.get("status", "Unknown"))
                                    wmi_table_data["Items"].append(wmi_result.get("count", 0))
                                
                                st.dataframe(wmi_table_data)
                                
                                # Create expandable sections for each WMI class with detailed data
                                for wmi_class, wmi_result in data["wmi_data"].items():
                                    with st.expander(f"{wmi_class} ({wmi_result.get('count', 0)} items)"):
                                        if "data" in wmi_result and wmi_result["data"]:
                                            st.json(wmi_result["data"])
                                        else:
                                            st.write("No detailed data available")
                            else:
                                st.warning("No WMI data was collected for this computer.")
                        
                        # Registry Data tab
                        with data_tabs[2]:
                            if "registry_data" in data and data["registry_data"]:
                                st.markdown("### Registry Keys")
                                
                                # Create a table of Registry data collected
                                reg_table_data = {"Registry Path": [], "Status": [], "Values": []}
                                for reg_key, reg_result in data["registry_data"].items():
                                    reg_table_data["Registry Path"].append(reg_key)
                                    reg_table_data["Status"].append(reg_result.get("status", "Unknown"))
                                    reg_table_data["Values"].append(len(reg_result.get("values", {})))
                                
                                st.dataframe(reg_table_data)
                                
                                # Create expandable sections for each Registry key with detailed data
                                for reg_key, reg_result in data["registry_data"].items():
                                    with st.expander(f"{reg_key} ({len(reg_result.get('values', {}))} values)"):
                                        if "values" in reg_result and reg_result["values"]:
                                            st.json(reg_result["values"])
                                        else:
                                            st.write("No values available")
                            else:
                                st.warning("No Registry data was collected for this computer.")
                        
                        # Raw JSON tab
                        with data_tabs[3]:
                            st.markdown("### Raw JSON Data")
                            st.json(data)
                            
                        # Add download button for Markdown export
                        st.markdown("---")
                        st.subheader("Export Search Result")
                        st.write("Download the search result for this computer as a Markdown file for easy sharing.")
                        
                        # Generate Markdown content using the convert_to_markdown function
                        markdown_content = ReportGenerationService.convert_to_markdown(
                            {hostname: data}, 
                            header_level=1
                        )
                        
                        # Create download button with appropriate filename
                        st.download_button(
                            label="Download Search Result as Markdown",
                            data=markdown_content,
                            file_name=f"{hostname}_search_result.md",
                            mime="text/markdown",
                            key="download_search_result_btn"
                        )
                else:
                    st.info(f"No matching results found for '{search_term}'.")
                    st.markdown("""
                    **Tips for searching:**
                    - Make sure the hostname or IP address is spelled correctly
                    - Try using partial matches (e.g., just the hostname without domain)
                    - Check if scan results contain data for this computer
                    """)
    
    # Add a section showing the available scan data
    with st.expander("Available Scan Data Information", expanded=False):
        if "last_scan_results" in st.session_state and st.session_state.last_scan_results:
            computers = st.session_state.last_scan_results.keys()
            st.write(f"Scan contains data for {len(computers)} computers:")
            
            # Display the first 10 hostnames to help the user
            for i, hostname in enumerate(list(computers)[:10]):
                st.write(f"{i+1}. {hostname}")
                
            if len(computers) > 10:
                st.write(f"... and {len(computers) - 10} more computers")
                
            # Option to clear loaded data
            if st.button("Clear Loaded Scan Data", key="clear_scan_data_btn"):
                del st.session_state.last_scan_results
                st.rerun()