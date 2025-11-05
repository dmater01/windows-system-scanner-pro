"""
Windows System Scanner Pro - Main GUI Application

This module contains the main Streamlit-based GUI application for the Windows System Scanner Pro.
"""

# --- Step 1: Standard library imports ---
import streamlit as st
import os
import sys
import logging
from datetime import datetime
import json
import pandas as pd
import uuid
from typing import Dict, Any, List, Optional

# --- Step 2: Fix the Python Path BEFORE any project imports ---
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# --- Step 3: Set up the logger ---
try:
    from src.core_logic.logger import setup_logger
    logger = setup_logger()
    logger.info("app_gui.py: Logger initialized.")
except ImportError:
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("windows_scanner_fallback")
    logger.warning("Could not import custom logger. Using basic logging.")

# --- Step 4: Import all project modules ---
try:
    from src.config import WMI_OPTIONS, REG_OPTIONS, DEFAULT_SCAN_CONFIG, MONITORING_CONFIG
    from src.core_logic.targets import parse_target_file
    from src.core_logic.credentials import credential_manager
    from src.core_logic.scan_orchestrator import ScanOrchestrationService
    from src.scan_history_page import scan_history_page
    from src.anomaly_detection_page import anomaly_detection_page
    from src.search_results_page import search_results_page
    from src.visualization_page import visualization_page
    from src.database_page import database_page
    from src.monitoring_page import monitoring_page
    logger.info("Successfully imported all project modules.")
except ImportError as e:
    logger.critical(f"A critical module failed to import: {e}", exc_info=True)
    st.error(f"Fatal Error: A critical application module failed to load: {e}. Please check the logs.")
    st.stop()


def initialize_session_state():
    """Initializes all necessary variables in Streamlit's session state."""
    safe_wmi_options = WMI_OPTIONS if isinstance(WMI_OPTIONS, dict) else {}
    safe_reg_options = REG_OPTIONS if isinstance(REG_OPTIONS, dict) else {}
    
    defaults = {
        'active_target_list': [], 'active_target_source': None,
        'scan_running': False, 'last_scan_results': None, 'current_page': "scanner",
        'export_format_selection': "JSON", 'output_filename_base_input': "scan_report",
        'scan_local_machine': True, 'scan_remote_machines': False, 'using_credentials': False,
        'target_source_type': "Text File", 'domain_name_input': "", 'ad_path_input': "",
        'selected_wmi_options': {k: d.get('default_enabled', False) for k, d in safe_wmi_options.items()},
        'selected_registry_options': {k: d.get('default_enabled', False) for k, d in safe_reg_options.items()},
        'monitoring_target': 'localhost', 'monitoring_use_creds': False,
        'monitoring_domain': '', 'monitoring_user': '', 'monitoring_pass': '',
        'monitoring_interval_seconds': MONITORING_CONFIG.get("collection_interval_seconds", 10)
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

def display_scanner_page():
    """Renders the UI for the main scanner page."""
    st.header("Scanner")
    
    # This logic handles displaying the results after a scan is complete
    if not st.session_state.scan_running and st.session_state.get('last_scan_results'):
        st.success("Scan completed!")
        with st.expander("View Scan Results Summary", expanded=True):
            st.json(st.session_state.last_scan_results)
        # Clear results after displaying once to prepare for the next scan
        st.session_state.last_scan_results = None
    elif st.session_state.scan_running:
        # The detailed progress UI is now created inside the main() function's button logic
        st.info("Scan is in progress... View details below.")
    else:
        st.info("Configure and run a new scan using the controls in the sidebar.")

def main():
    initialize_session_state()
    st.set_page_config(page_title="Windows System Scanner Pro", page_icon="🖥️", layout="wide", initial_sidebar_state="expanded")
    st.title("Windows System Scanner Pro")

    nav_options = ["Scanner", "Monitoring", "Scan History", "Anomaly Detection", "Search Results", "Visualizations", "Database"]
    current_page_title = st.session_state.current_page.replace("_", " ").title()
    nav_idx = nav_options.index(current_page_title) if current_page_title in nav_options else 0
    
    def on_nav_change():
        st.session_state.current_page = st.session_state.nav_radio_widget_main.lower().replace(" ", "_")
        
    st.radio("Navigation", nav_options, index=nav_idx, key="nav_radio_widget_main", horizontal=True, on_change=on_nav_change)

    with st.sidebar:
        if st.session_state.current_page == "scanner":
            st.header("Scan Configuration")
            # --- FULL SCANNER SIDEBAR CONTROLS ---
            st.subheader("Target Selection")
            st.checkbox("Scan Local Machine", key="scan_local_machine")
            st.checkbox("Scan Remote Machines", key="scan_remote_machines")
            if st.session_state.scan_remote_machines:
                st.subheader("Remote Authentication")
                st.checkbox("Use Credentials", key="using_credentials")
                if st.session_state.using_credentials:
                    st.text_input("Domain (opt)", key="domain_name_input")
                    st.text_input("Username", key="scan_user")
                    st.text_input("Password", type="password", key="scan_pass")

                st.radio("Target Source:", ("Text File", "Domain", "Active Directory"), key="target_source_type")
                if st.session_state.target_source_type == "Text File":
                    up_file = st.file_uploader("Upload .txt file", type=["txt"])
                    if up_file:
                        st.session_state.active_target_list = parse_target_file(up_file)
                        st.success(f"{len(st.session_state.active_target_list)} targets loaded.")

            st.subheader("WMI Options")
            wmi_cols = st.columns(2)
            if wmi_cols[0].button("All WMI", key="wmi_all"): st.session_state.selected_wmi_options = {k:True for k in WMI_OPTIONS}
            if wmi_cols[1].button("None WMI", key="wmi_none"): st.session_state.selected_wmi_options = {k:False for k in WMI_OPTIONS}
            with st.expander("WMI Details"):
                for k, opt in WMI_OPTIONS.items():
                    st.checkbox(opt.get('description'), value=st.session_state.selected_wmi_options[k], key=f"wmi_{k}")

            st.subheader("Registry Options")
            reg_cols = st.columns(2)
            if reg_cols[0].button("All Registry", key="reg_all"): st.session_state.selected_registry_options = {k:True for k in REG_OPTIONS}
            if reg_cols[1].button("None Registry", key="reg_none"): st.session_state.selected_registry_options = {k:False for k in REG_OPTIONS}
            with st.expander("Registry Details"):
                for k, opt in REG_OPTIONS.items():
                    st.checkbox(opt.get('description'), value=st.session_state.selected_registry_options[k], key=f"reg_{k}")

            st.subheader("Output Options")
            st.selectbox("Export Format:", ["JSON", "CSV", "Excel"], key="export_format_selection")
            st.text_input("Output Filename Base:", "scan_report", key="output_filename_base_input")
            
            # --- FULL SCAN EXECUTION LOGIC RESTORED ---
            if st.button("Run Scan", type="primary", disabled=st.session_state.scan_running):
                st.session_state.scan_running = True
                st.rerun() # Rerun to show the "Scan in progress..." message immediately

        elif st.session_state.current_page == "monitoring":
            st.header("Monitoring Configuration")
            # --- Monitoring specific controls ---
            st.text_input("Target System", key='monitoring_target', help="Enter 'localhost' or a remote hostname/IP.")
            st.checkbox("Use Credentials for Remote System", key='monitoring_use_creds')
            if st.session_state.monitoring_use_creds:
                st.text_input("Domain (opt)", key='monitoring_domain')
                st.text_input("Username", key='monitoring_user')
                st.text_input("Password", type="password", key='monitoring_pass')
            st.slider("Refresh Interval (seconds)", min_value=MONITORING_CONFIG.get("min_interval", 5), max_value=MONITORING_CONFIG.get("max_interval", 60), key='monitoring_interval_seconds', step=5)
            if not st.session_state.get("monitoring_active", False):
                if st.button("🚀 Start Monitoring", type="primary"):
                    st.session_state.monitoring_active = True; st.rerun()
            else:
                if st.button("🛑 Stop Monitoring"):
                    st.session_state.monitoring_active = False; st.rerun()

    # --- Page Content Area ---
    page_map = { "scanner": display_scanner_page, "monitoring": monitoring_page, "scan_history": scan_history_page, "anomaly_detection": anomaly_detection_page, "search_results": search_results_page, "visualizations": visualization_page, "database": database_page }

    # Logic to run the scan and display progress MUST be in the main script area, not the sidebar
    if st.session_state.current_page == 'scanner' and st.session_state.scan_running:
        with st.spinner("Scan in progress..."):
            # This block now runs the actual scan
            scan_config = {
                "scan_local_machine": st.session_state.get("scan_local_machine", False),
                "scan_remote_machines": st.session_state.get("scan_remote_machines", False),
                "targets": st.session_state.active_target_list,
                "wmi_options": [k for k, v in st.session_state.selected_wmi_options.items() if v],
                "registry_options": [k for k, v in st.session_state.selected_registry_options.items() if v],
                "output_format": st.session_state.get("export_format_selection", "json"),
                "output_filename": st.session_state.get("output_filename_base_input", "scan_report"),
            }
            if st.session_state.get("using_credentials"):
                scan_config["credentials"] = {
                    "username": st.session_state.get("scan_user"),
                    "password": st.session_state.get("scan_pass"),
                    "domain": st.session_state.get("domain_name_input"),
                }
            orchestrator = ScanOrchestrationService()
            orchestrator.configure_scan(scan_config)
            orchestrator.start_scan_batch()
            st.session_state.last_scan_results = orchestrator.get_results()
            st.session_state.scan_running = False
            st.rerun()
    else:
        # Render the selected page if not scanning
        page_function = page_map.get(st.session_state.current_page, display_scanner_page)
        page_function()

if __name__ == "__main__":
    main()