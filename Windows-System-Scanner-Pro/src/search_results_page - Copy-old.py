"""
Search Results Dashboard for Windows System Scanner Pro with Enhanced Display

This module provides the UI for searching through scan results by hostname or IP address
with comprehensive system information display.
"""

import streamlit as st
import os
import json
from datetime import datetime
import pandas as pd 
import uuid 

from typing import Dict, Any, List, Optional, Union 
from src.core_logic.database import DatabaseService 
from src.core_logic.logger import setup_logger 

logger = setup_logger()

def format_display_timestamp(ts_input: Union[str, datetime, None]) -> str: 
    """Safely formats a timestamp string or datetime object for display."""
    if isinstance(ts_input, datetime):
        return ts_input.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(ts_input, str):
        try:
            return datetime.fromisoformat(ts_input.replace("Z", "+00:00")).strftime('%Y-%m-%d %H:%M:%S')
        except ValueError:
            return ts_input 
    return "N/A"

def extract_system_info(computer_data: Dict[str, Any]) -> Dict[str, str]:
    """Extract key system information from WMI data for display."""
    system_info = {
        "Computer Name": "N/A",
        "Manufacturer": "N/A", 
        "Model": "N/A",
        "Domain": "N/A",
        "Operating System": "N/A",
        "OS Version": "N/A",
        "Architecture": "N/A"
    }
    
    try:
        wmi_data = computer_data.get('data', {}).get('wmi_data', {})
        
        # Extract Win32_ComputerSystem data
        if 'Win32_ComputerSystem' in wmi_data:
            comp_sys = wmi_data['Win32_ComputerSystem']
            if isinstance(comp_sys, dict) and 'data' in comp_sys:
                for entry in comp_sys['data']:
                    if isinstance(entry, dict):
                        system_info["Computer Name"] = entry.get('DNSHostName') or entry.get('Name', 'N/A')
                        system_info["Manufacturer"] = entry.get('Manufacturer', 'N/A')
                        system_info["Model"] = entry.get('Model', 'N/A')
                        system_info["Domain"] = entry.get('Domain', 'N/A')
                        break
        
        # Extract Win32_OperatingSystem data
        if 'Win32_OperatingSystem' in wmi_data:
            os_data = wmi_data['Win32_OperatingSystem']
            if isinstance(os_data, dict) and 'data' in os_data:
                for entry in os_data['data']:
                    if isinstance(entry, dict):
                        system_info["Operating System"] = entry.get('Caption', 'N/A')
                        system_info["OS Version"] = entry.get('Version', 'N/A')
                        system_info["Architecture"] = entry.get('OSArchitecture', 'N/A')
                        break
                        
    except Exception as e:
        logger.debug(f"Error extracting system info: {e}")
    
    return system_info

def extract_network_info(computer_data: Dict[str, Any]) -> List[Dict[str, str]]:
    """Extract network adapter information from WMI data."""
    network_adapters = []
    
    try:
        wmi_data = computer_data.get('data', {}).get('wmi_data', {})
        
        if 'Win32_NetworkAdapterConfiguration' in wmi_data:
            net_config = wmi_data['Win32_NetworkAdapterConfiguration']
            if isinstance(net_config, dict) and 'data' in net_config:
                for entry in net_config['data']:
                    if isinstance(entry, dict) and entry.get('IPEnabled'):
                        adapter_info = {
                            "Description": entry.get('Description', 'N/A'),
                            "IP Address": ', '.join(entry.get('IPAddress', [])) if entry.get('IPAddress') else 'N/A',
                            "MAC Address": entry.get('MACAddress', 'N/A'),
                            "DHCP Enabled": 'Yes' if entry.get('DHCPEnabled') else 'No',
                            "Default Gateway": ', '.join(entry.get('DefaultIPGateway', [])) if entry.get('DefaultIPGateway') else 'N/A'
                        }
                        network_adapters.append(adapter_info)
                        
    except Exception as e:
        logger.debug(f"Error extracting network info: {e}")
    
    return network_adapters

def extract_hardware_info(computer_data: Dict[str, Any]) -> Dict[str, str]:
    """Extract hardware information from WMI data."""
    hardware_info = {
        "Processor": "N/A",
        "Total Memory": "N/A",
        "Number of Processors": "N/A",
        "System Type": "N/A"
    }
    
    try:
        wmi_data = computer_data.get('data', {}).get('wmi_data', {})
        
        # Get processor info
        if 'Win32_Processor' in wmi_data:
            processor_data = wmi_data['Win32_Processor']
            if isinstance(processor_data, dict) and 'data' in processor_data:
                for entry in processor_data['data']:
                    if isinstance(entry, dict):
                        hardware_info["Processor"] = entry.get('Name', 'N/A')
                        break
        
        # Get system info
        if 'Win32_ComputerSystem' in wmi_data:
            comp_sys = wmi_data['Win32_ComputerSystem']
            if isinstance(comp_sys, dict) and 'data' in comp_sys:
                for entry in comp_sys['data']:
                    if isinstance(entry, dict):
                        # Convert memory from bytes to GB
                        total_memory = entry.get('TotalPhysicalMemory')
                        if total_memory:
                            memory_gb = round(int(total_memory) / (1024**3), 2)
                            hardware_info["Total Memory"] = f"{memory_gb} GB"
                        
                        hardware_info["Number of Processors"] = str(entry.get('NumberOfProcessors', 'N/A'))
                        hardware_info["System Type"] = entry.get('SystemType', 'N/A')
                        break
                        
    except Exception as e:
        logger.debug(f"Error extracting hardware info: {e}")
    
    return hardware_info

def display_enhanced_search_results(search_results_list: List[Dict[str, Any]]):
    """Display search results with enhanced information."""
    
    for item_idx, item in enumerate(search_results_list): 
        computer_details = item.get('computer', {})
        session_details = item.get('session', {})
        
        hostname = computer_details.get('hostname', 'N/A')
        scan_name = session_details.get('name', 'N/A')
        scan_date_str = format_display_timestamp(session_details.get('timestamp'))
        
        # Extract enhanced information
        system_info = extract_system_info(computer_details)
        network_info = extract_network_info(computer_details)
        hardware_info = extract_hardware_info(computer_details)
        
        # Create a more informative expander title
        computer_name = system_info.get("Computer Name", hostname)
        manufacturer = system_info.get("Manufacturer", "")
        model = system_info.get("Model", "")
        
        title_parts = [f"Computer: {computer_name}"]
        if manufacturer != "N/A" and model != "N/A":
            title_parts.append(f"({manufacturer} {model})")
        title_parts.append(f"- Scan: {scan_name} ({scan_date_str})")
        
        expander_title = " ".join(title_parts)
        expander_key = f"enhanced_expander_{hostname}_{item_idx}_{session_details.get('id', uuid.uuid4().hex)}"
        
        with st.expander(expander_title, expanded=False):
            # Create tabs for different information categories
            tab1, tab2, tab3, tab4 = st.tabs(["System Info", "Network", "Hardware", "Raw Data"])
            
            with tab1:
                st.subheader("System Information")
                
                col1, col2 = st.columns(2)
                with col1:
                    for key, value in list(system_info.items())[:4]:
                        st.text(f"{key}: {value}")
                with col2:
                    for key, value in list(system_info.items())[4:]:
                        st.text(f"{key}: {value}")
                
                # Show scan metadata
                st.subheader("Scan Details")
                st.text(f"Scan Session ID: {session_details.get('id', 'N/A')}")
                st.text(f"Record Timestamp: {format_display_timestamp(computer_details.get('scan_timestamp'))}")
                st.text(f"Has Errors: {'Yes' if computer_details.get('has_errors') else 'No'}")
                st.text(f"WMI Data Count: {computer_details.get('wmi_data_count', 0)}")
                st.text(f"Registry Data Count: {computer_details.get('registry_data_count', 0)}")
            
            with tab2:
                st.subheader("Network Configuration")
                
                if network_info:
                    for i, adapter in enumerate(network_info):
                        st.write(f"**Network Adapter {i+1}:**")
                        for key, value in adapter.items():
                            st.text(f"  {key}: {value}")
                        st.write("---")
                else:
                    st.info("No network adapter information available.")
            
            with tab3:
                st.subheader("Hardware Specifications")
                
                for key, value in hardware_info.items():
                    st.text(f"{key}: {value}")
                
                # Show additional hardware details if available
                data_to_display = computer_details.get('data', {})
                if data_to_display and isinstance(data_to_display, dict):
                    wmi_data = data_to_display.get('wmi_data', {})
                    
                    # Show disk information if available
                    if 'Win32_LogicalDisk' in wmi_data:
                        st.subheader("Disk Information")
                        disk_data = wmi_data['Win32_LogicalDisk']
                        if isinstance(disk_data, dict) and 'data' in disk_data:
                            for disk in disk_data['data']:
                                if isinstance(disk, dict):
                                    drive_letter = disk.get('DeviceID', 'N/A')
                                    size_bytes = disk.get('Size')
                                    free_bytes = disk.get('FreeSpace')
                                    
                                    if size_bytes:
                                        size_gb = round(int(size_bytes) / (1024**3), 2)
                                        free_gb = round(int(free_bytes) / (1024**3), 2) if free_bytes else 0
                                        used_gb = size_gb - free_gb
                                        
                                        st.text(f"{drive_letter} - Total: {size_gb} GB, Used: {used_gb} GB, Free: {free_gb} GB")
            
            with tab4:
                st.subheader("Complete Raw Data")
                
                data_to_display = computer_details.get('data', {})
                if data_to_display:
                    # Show error information if present
                    if data_to_display.get("errors"):
                        st.error("Errors encountered during scan:")
                        for err_item in data_to_display["errors"]:
                            st.text(f"• {str(err_item)}")
                    
                    # Show raw JSON data
                    st.json(data_to_display)
                else:
                    st.warning("No detailed scan data available for this computer entry.")

def search_results_page():
    """
    Display the enhanced search interface for finding specific computers in scan results.
    """
    st.header("Search Computer Data")
    
    st.subheader("Search by Hostname or IP Address")
    st.write("Enter a hostname, IP address, computer name, manufacturer, model, or domain to search for specific computers in the scan results.")
    
    search_term = st.text_input("Search term:", placeholder="Enter search criteria (e.g., computer name, Dell, Precision, domain)", key="search_term_srp_input_enhanced_v1") 
    
    if st.button("Search", key="search_button_srp_enhanced_v1"): 
        if not search_term or not search_term.strip():
            st.warning("Please enter a search term to find computer data.")
        else:
            with st.spinner(f"Searching database for '{search_term}'..."):
                try:
                    logger.info(f"Enhanced Search: Searching database for: '{search_term}'")
                    
                    search_results_list = DatabaseService.search_computer_data(search_term)
                    
                    if search_results_list:
                        st.success(f"Found {len(search_results_list)} matching computer entries in the database.")
                        
                        # Use the enhanced display function
                        display_enhanced_search_results(search_results_list)
                        
                    else:
                        st.info(f"No matching results found for '{search_term}'.")
                        st.markdown("""
                        **Enhanced search tips:**
                        - Search by **computer name** (e.g., BHISC23RKSW3L)
                        - Search by **manufacturer** (e.g., Dell, HP, Lenovo)
                        - Search by **model** (e.g., Precision, ThinkPad)
                        - Search by **domain name** (e.g., mydomain.com)
                        - Search by **IP address** (e.g., 192.168.1.100)
                        - Search by **partial matches** (e.g., "Dell" will find all Dell computers)
                        - Verify that scans have been completed and data is stored in the database
                        """)
                except Exception as e:
                    logger.error(f"Error during enhanced database search for '{search_term}': {e}", exc_info=True)
                    st.error(f"An error occurred during search: {str(e)}")
    else:
        if "search_term_srp_input_enhanced_v1" not in st.session_state or not st.session_state.search_term_srp_input_enhanced_v1:
            st.info("Enter a search term above to find computer data. The enhanced search can find computers by name, manufacturer, model, domain, IP address, and more.")
            
            # Show some example searches
            st.markdown("""
            **Example searches you can try:**
            - Computer names from your scans
            - Manufacturer names (Dell, HP, etc.)
            - Computer models (Precision, ThinkPad, etc.)
            - Domain names
            - IP addresses
            """)

if __name__ == "__main__":
    try:
        if 'active_target_list' not in st.session_state: 
            st.session_state.active_target_list = [] 
        search_results_page()
    except Exception as e_main:
        if 'logger' in globals() and logger is not None:
            logger.error(f"Error running enhanced search_results_page: {e_main}", exc_info=True)
        else:
            print(f"ERROR running enhanced search_results_page: {e_main}")
        print(f"CRITICAL ERROR running enhanced search_results_page: {e_main}")