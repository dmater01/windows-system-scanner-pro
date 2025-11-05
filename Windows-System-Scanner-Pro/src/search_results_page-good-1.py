"""
Search Results Dashboard for Windows System Scanner Pro

This module provides the UI for searching through scan results by hostname or IP address.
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

def search_results_page():
    """
    Display the search interface for finding specific computers in scan results.
    """
    st.header("Search Computer Data")
    
    st.subheader("Search by Hostname or IP Address")
    st.write("Enter a hostname or IP address to search for a specific computer in the scan results stored in the database.")
    
    search_term = st.text_input("Search term:", placeholder="Enter hostname or IP address", key="search_term_srp_input_final_v4") 
    
    if st.button("Search", key="search_button_srp_final_v4"): 
        if not search_term or not search_term.strip():
            st.warning("Please enter a hostname or IP address to search for.")
        else:
            with st.spinner(f"Searching database for '{search_term}'..."):
                try:
                    logger.info(f"Search Results Page: Searching database for: '{search_term}'")
                    
                    search_results_list = DatabaseService.search_computer_data(search_term)
                    
                    if search_results_list:
                        st.success(f"Found {len(search_results_list)} matching computer entries in the database.")
                        
                        for item_idx, item in enumerate(search_results_list): 
                            computer_details = item.get('computer', {})
                            session_details = item.get('session', {})
                            
                            hostname = computer_details.get('hostname', 'N/A')
                            scan_name = session_details.get('name', 'N/A')
                            scan_date_str = format_display_timestamp(session_details.get('timestamp'))
                            record_scan_timestamp_str = format_display_timestamp(computer_details.get('scan_timestamp'))

                            expander_key = f"expander_{hostname}_{item_idx}_{session_details.get('id', uuid.uuid4().hex)}" 
                            
                            with st.expander(f"Host: {hostname} (From Scan: '{scan_name}' on {scan_date_str})", expanded=False):
                                st.markdown(f"**IP Address:** {computer_details.get('ip_address', 'N/A')}")
                                st.markdown(f"**Scan Timestamp (this record):** {record_scan_timestamp_str}")
                                st.markdown(f"**Session ID:** {session_details.get('id', 'N/A')}")
                                st.markdown(f"**Contained Errors During Scan:** {'Yes' if computer_details.get('has_errors') else 'No'}")
                                
                                data_to_display = computer_details.get('data') 
                                
                                if data_to_display and isinstance(data_to_display, dict):
                                    if data_to_display.get("errors"):
                                        st.error("Errors logged for this target during its scan:")
                                        for err_idx, err_item in enumerate(data_to_display["errors"]):
                                            # --- MODIFIED: Removed key argument ---
                                            st.markdown(f"- {str(err_item)}")
                                            # --- END MODIFIED ---

                                    tab_keys_prefix = f"tabs_{expander_key}"
                                    data_tabs = st.tabs([f"WMI Summary##{tab_keys_prefix}", f"Registry Summary##{tab_keys_prefix}", f"Raw Data JSON##{tab_keys_prefix}"])

                                    with data_tabs[0]: 
                                        if "wmi_data" in data_to_display and isinstance(data_to_display["wmi_data"], dict) and data_to_display["wmi_data"]:
                                            st.markdown("##### WMI Data")
                                            wmi_summary_list = []
                                            for cli_arg, wmi_result in data_to_display["wmi_data"].items():
                                                wmi_summary_list.append({
                                                    "WMI CLI Arg": cli_arg, 
                                                    "Status": wmi_result.get("status", "Unknown"), 
                                                    "Items": wmi_result.get("count", 0),
                                                    "Error": wmi_result.get("error", "None")
                                                })
                                            if wmi_summary_list:
                                                st.dataframe(pd.DataFrame(wmi_summary_list), use_container_width=True)
                                            else:
                                                st.info("No WMI data entries structured for summary.")
                                        else:
                                            st.info("No WMI data recorded for this target or data is not in expected format.")

                                    with data_tabs[1]: 
                                        if "registry_data" in data_to_display and isinstance(data_to_display["registry_data"], dict) and data_to_display["registry_data"]:
                                            st.markdown("##### Registry Data")
                                            reg_summary_list = []
                                            for cli_arg, reg_result in data_to_display["registry_data"].items():
                                                reg_summary_list.append({
                                                    "Registry CLI Arg": cli_arg, 
                                                    "Status": reg_result.get("status", "Unknown"), 
                                                    "Values (approx)": len(reg_result.get("values", {})) if isinstance(reg_result.get("values"), dict) and "Error" not in reg_result.get("values", {}) else 0,
                                                    "Error": reg_result.get("error", "None")
                                                })
                                            if reg_summary_list:
                                                st.dataframe(pd.DataFrame(reg_summary_list), use_container_width=True)
                                            else:
                                                st.info("No Registry data entries structured for summary.")
                                        else:
                                            st.info("No Registry data recorded for this target or data is not in expected format.")

                                    with data_tabs[2]: 
                                        st.json(data_to_display)
                                else:
                                    st.warning("No detailed scan data (raw_data) available for this computer entry in the database.")
                    else:
                        st.info(f"No matching results found for '{search_term}'.")
                        st.markdown("""
                        **Tips for searching:**
                        - Ensure the hostname or IP address is spelled correctly.
                        - Try using partial matches.
                        - Verify that scans have been completed and data is stored in the database.
                        """)
                except Exception as e:
                    logger.error(f"Error during database search on search page for '{search_term}': {e}", exc_info=True)
                    st.error(f"An error occurred during search: {str(e)}")
    else:
        if "search_term_srp_input_final_v4" not in st.session_state or not st.session_state.search_term_srp_input_final_v4:
            st.info("Enter a search term above to find computer data in the scan database.")

if __name__ == "__main__":
    try:
        if 'active_target_list' not in st.session_state: st.session_state.active_target_list = [] 
        search_results_page()
    except Exception as e_main:
        if 'logger' in globals() and logger is not None:
            logger.error(f"Error running search_results_page directly: {e_main}", exc_info=True)
        else:
            print(f"ERROR running search_results_page directly: {e_main}")
        print(f"CRITICAL ERROR running search_results_page directly: {e_main}")