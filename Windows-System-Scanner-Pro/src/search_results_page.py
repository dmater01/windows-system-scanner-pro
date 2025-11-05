"""
Search Results Page for Windows System Scanner Pro

This module provides the UI for searching and displaying detailed scan
results stored in the database.
"""

import streamlit as st
import pandas as pd
import json
from typing import Dict, Any, List, Optional
from datetime import datetime

# Assuming DatabaseService is in a reachable path
try:
    from src.core_logic.database import DatabaseService
    from src.core_logic.logger import setup_logger
    logger = setup_logger()
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    st.error("Could not import core application modules. Page functionality will be limited.")
    DatabaseService = None

def format_timestamp(timestamp_str: Optional[str]) -> str:
    """Safely format an ISO timestamp string."""
    if not timestamp_str:
        return "N/A"
    try:
        return datetime.fromisoformat(timestamp_str).strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return timestamp_str

def extract_system_info(computer_data: Dict[str, Any]) -> Dict[str, str]:
    """
    Directly extracts key system information from WMI data using descriptive keys.
    """
    system_info = {
        "Computer Name": "N/A", "Manufacturer": "N/A", "Model": "N/A",
        "Domain": "N/A", "Operating System": "N/A", "OS Version": "N/A", "Architecture": "N/A"
    }
    
    try:
        wmi_data = computer_data.get('data', {}).get('wmi_data', {})
        
        # Directly access 'computer_system' data if it exists
        if 'computer_system' in wmi_data and wmi_data['computer_system'].get('data'):
            cs_data = wmi_data['computer_system']['data'][0]
            system_info["Computer Name"] = cs_data.get('DNSHostName') or cs_data.get('Name') or 'N/A'
            system_info["Manufacturer"] = cs_data.get('Manufacturer', 'N/A')
            system_info["Model"] = cs_data.get('Model', 'N/A')
            system_info["Domain"] = cs_data.get('Domain', 'N/A')

        # Directly access 'operating_system' data if it exists
        if 'operating_system' in wmi_data and wmi_data['operating_system'].get('data'):
            os_data = wmi_data['operating_system']['data'][0]
            system_info["Operating System"] = os_data.get('Caption', 'N/A')
            system_info["OS Version"] = os_data.get('Version', 'N/A')
            system_info["Architecture"] = os_data.get('OSArchitecture', 'N/A')
        
        logger.info(f"Final system_info after direct extraction: {system_info}")

    except (IndexError, KeyError, TypeError) as e:
        logger.error(f"Error during direct extraction of system info: {e}", exc_info=True)
    
    return system_info

def extract_network_info(computer_data: Dict[str, Any]) -> List[Dict[str, str]]:
    """Extracts network configuration information."""
    network_interfaces = []
    try:
        wmi_data = computer_data.get('data', {}).get('wmi_data', {})
        if 'network_config' in wmi_data and wmi_data['network_config'].get('data'):
            for adapter in wmi_data['network_config']['data']:
                if adapter.get('IPEnabled'):
                    network_interfaces.append({
                        "Description": adapter.get("Description", "N/A"),
                        "IP Address": ", ".join(adapter.get("IPAddress", [])),
                        "MAC Address": adapter.get("MACAddress", "N/A"),
                        "Default Gateway": ", ".join(adapter.get("DefaultIPGateway", [])),
                        "DNS Server": ", ".join(adapter.get("DNSServerSearchOrder", [])),
                    })
    except Exception as e:
        logger.error(f"Error extracting network info: {e}", exc_info=True)
    return network_interfaces

def display_enhanced_search_results(results: List[Dict[str, Any]]):
    """Displays the search results in an enhanced format with expanders and tabs."""
    st.success(f"Found {len(results)} scan record(s).")
    
    for result in results:
        computer_data = result.get("computer", {})
        if not computer_data:
            st.warning("Found a result with no computer data.")
            continue

        system_info = extract_system_info(computer_data)
        hostname = system_info.get("Computer Name", "Unknown Host")
        scan_date = format_timestamp(computer_data.get("scan_timestamp"))

        with st.expander(f"🖥️ **{hostname}** (Scanned on {scan_date})"):
            tab1, tab2, tab3, tab4 = st.tabs(["System Info", "Network", "Hardware", "Raw Data"])

            with tab1:
                st.subheader("System Information")
                for key, value in system_info.items():
                    st.text(f"{key}: {value}")

            with tab2:
                st.subheader("Network Interfaces")
                network_info = extract_network_info(computer_data)
                if network_info:
                    st.dataframe(network_info, use_container_width=True)
                else:
                    st.info("No active network interfaces found.")

            with tab3:
                st.subheader("Hardware Information")
                # This section can be expanded to extract more hardware details
                st.info("Hardware detail extraction is not fully implemented in this view.")

            with tab4:
                st.subheader("Raw Scan Data")
                st.json(computer_data.get("data", {}))

def search_results_page():
    """Renders the search results page."""
    st.title("🔎 Search Scan Database")
    st.write("Search for specific computers across all scan sessions.")
    
    if not DatabaseService:
        st.error("Database service is not available.")
        return

    search_term = st.text_input("Enter a hostname or IP address to search:", key="search_term_main")

    if st.button("Search", key="search_button_main") or search_term:
        if not search_term:
            st.warning("Please enter a search term.")
            return

        try:
            results = DatabaseService.search_computer_data(search_term)
            if results:
                display_enhanced_search_results(results)
            else:
                st.info(f"No results found for '{search_term}'.")
        except Exception as e:
            st.error(f"An error occurred during search: {e}")
            logger.error(f"Database search failed for term '{search_term}': {e}", exc_info=True)