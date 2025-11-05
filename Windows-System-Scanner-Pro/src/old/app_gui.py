"""
Windows System Scanner Pro - Main GUI Application

This module contains the main Streamlit-based GUI application for the Windows System Scanner Pro.
It provides a user interface for configuring, running, and viewing system scans.
"""

import streamlit as st
import os
import sys
import logging
from datetime import datetime

# Add the parent directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import project modules
from src.config import WMI_OPTIONS, REG_OPTIONS, DEFAULT_SCAN_CONFIG
from src.core_logic.logger import setup_logger
from src.core_logic.targets import parse_target_file, get_computers_from_domain
from src.core_logic.ad_targets import get_computers_from_ad
from src.core_logic.credentials import credential_manager
from src.core_logic.scan_orchestrator import ScanOrchestrationService
from src.core_logic.reporting import ReportGenerationService
from src.scan_history_page import scan_history_page
from src.anomaly_detection_page import anomaly_detection_page
from src.search_results_page import search_results_page
from src.visualization_page import visualization_page
from src.database_page import database_page

# Setup logging
logger = setup_logger()

def initialize_session_state():
    """Initialize session state variables if they don't exist."""
    if 'active_target_list' not in st.session_state:
        st.session_state.active_target_list = []
    if 'active_target_source' not in st.session_state:
        st.session_state.active_target_source = None  # Will be 'file', 'domain', or 'ad'
    if 'last_parse_error_message' not in st.session_state:
        st.session_state.last_parse_error_message = None
    if 'last_parse_success_count' not in st.session_state:
        st.session_state.last_parse_success_count = None
    if 'target_source_type' not in st.session_state:
        st.session_state.target_source_type = "Text File"
    if 'scan_local_machine' not in st.session_state:
        st.session_state.scan_local_machine = DEFAULT_SCAN_CONFIG["scan_local_machine"]
    if 'scan_remote_machines' not in st.session_state:
        st.session_state.scan_remote_machines = DEFAULT_SCAN_CONFIG["scan_remote_machines"]

# Removed old display_search_results_page function since we've replaced it
# with our comprehensive search_results_page.py implementation

def main():
    """
    Main function to run the Streamlit application.
    """
    # Set up page config
    st.set_page_config(
        page_title="Windows System Scanner Pro",
        page_icon="📊",
        layout="wide"
    )
    
    # Initialize session state variables
    initialize_session_state()
    
    # Sidebar navigation menu
    st.sidebar.title("Windows System Scanner Pro")
    
    # Create a sidebar menu with scanner, history, search, visualizations, database and anomaly detection options
    app_mode = st.sidebar.selectbox(
        "Navigation",
        ["Scanner", "Scan History", "Search Results", "Visualizations", "Database", "Anomaly Detection"],
        key="app_mode"
    )
    
    # Display the appropriate page based on selection
    if app_mode == "Scanner":
        display_scanner_page()
    elif app_mode == "Scan History":
        scan_history_page()
    elif app_mode == "Search Results":
        search_results_page()
    elif app_mode == "Visualizations":
        visualization_page()
    elif app_mode == "Database":
        database_page()
    elif app_mode == "Anomaly Detection":
        anomaly_detection_page()

def display_scanner_page():
    """Display the main scanner configuration and execution page."""
    
    # Welcome message in main content area
    st.header("Scanner")
    st.write("""
    Configure your scan options in the sidebar, then click 'Run Scan' to begin collecting system information.
    """)
    
    # Sidebar for scan configuration
    st.sidebar.header("Scan Configuration")
    
    # Target Selection
    st.sidebar.subheader("Target Selection")
    
    # Local machine scanning option
    st.session_state.scan_local_machine = st.sidebar.checkbox(
        "Scan Local Machine", 
        value=st.session_state.get('scan_local_machine', DEFAULT_SCAN_CONFIG["scan_local_machine"]),
        key="display_scanner_local_machine_checkbox"
    )

def main():
    """
    Main function to run the Streamlit application.
    """
    # Initialize session state
    initialize_session_state()
    
    # Configure the Streamlit page
    st.set_page_config(
        page_title="Windows System Scanner Pro",
        page_icon="🖥️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    
    # Application navigation
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "scanner"
    
    # App title and navigation
    st.title("Windows System Scanner Pro")
    
    # Navigation tabs
    col1, col2 = st.columns([2, 3])
    with col1:
        selected_page = st.radio(
            "Navigation", 
            ["Scanner", "Scan History", "Anomaly Detection"],
            index=0 if st.session_state.current_page == "scanner" 
                  else 1 if st.session_state.current_page == "scan_history" 
                  else 2,
            key="navigation",
            horizontal=True
        )
        st.session_state.current_page = selected_page.lower().replace(" ", "_")
        
        # Add small icons and descriptions for each option
        if selected_page == "Scanner":
            st.caption("📊 Configure and run system scans")
        elif selected_page == "Scan History":
            st.caption("📜 View past scan results and reports")
        elif selected_page == "Anomaly Detection":
            st.caption("🔍 Analyze scan data for unusual configurations")
    
    # Show divider
    st.markdown("---")
    
    # Display the selected page
    if st.session_state.current_page == "scanner":
        display_scanner_page()
    elif st.session_state.current_page == "scan_history":
        # Import here to avoid circular imports
        from src.scan_history_page import scan_history_page
        scan_history_page()
    elif st.session_state.current_page == "anomaly_detection":
        # Import the anomaly detection page
        from src.anomaly_detection_page import anomaly_detection_page
        anomaly_detection_page()
    else:
        st.error("Unknown page selected")
    
    # Target Selection
    st.sidebar.subheader("Target Selection")
    
    # Local machine option
    st.sidebar.checkbox(
        "Scan Local Machine", 
        value=st.session_state.scan_local_machine,
        key="main_scan_local_machine_checkbox",
        on_change=lambda: setattr(st.session_state, 'scan_local_machine', st.session_state.main_scan_local_machine_checkbox)
    )
    
    # Remote machines option
    remote_scan_enabled = st.sidebar.checkbox(
        "Scan Remote Machines",
        value=st.session_state.scan_remote_machines,
        key="scan_remote_machines_checkbox",
        on_change=lambda: setattr(st.session_state, 'scan_remote_machines', st.session_state.scan_remote_machines_checkbox)
    )
    
    # Remote authentication section (only show if remote scanning is enabled)
    if remote_scan_enabled:
        st.sidebar.subheader("Remote Authentication")
        
        use_auth = st.sidebar.checkbox(
            "Use Authentication Credentials",
            key="use_remote_auth",
            value=st.session_state.get("use_remote_auth", True),
            help="Provide credentials for authenticated remote scanning (required for most scans)"
        )
        
        if use_auth:
            # Windows domain input (optional)
            windows_domain = st.sidebar.text_input(
                "Domain (optional):",
                key="windows_domain_input",
                help="Windows domain for authentication (leave empty for local accounts)"
            )
            
            # Username input
            windows_username = st.sidebar.text_input(
                "Username:",
                key="windows_username_input",
                help="Windows account with administrative privileges on target machines"
            )
            
            # Password input (masked)
            windows_password = st.sidebar.text_input(
                "Password:",
                type="password",
                key="windows_password_input",
                help="Password for the specified Windows account"
            )
            
            # Save credentials button
            if st.sidebar.button("Save Credentials", key="save_credentials_button"):
                if windows_username and windows_password:
                    # Store credentials in the credential manager
                    credential_manager.set_credentials(
                        username=windows_username,
                        password=windows_password,
                        domain=windows_domain if windows_domain else None
                    )
                    st.sidebar.success("Credentials saved for this session.")
                    
                    # Store the fact that we're using credentials in session state
                    st.session_state.using_credentials = True
                else:
                    st.sidebar.error("Both username and password are required.")
            
            # Clear credentials button
            if credential_manager.has_credentials() and st.sidebar.button("Clear Credentials", key="clear_credentials_button"):
                credential_manager.clear_credentials()
                st.session_state.using_credentials = False
                st.sidebar.info("Credentials cleared.")
                
            # Display credential status
            if credential_manager.has_credentials():
                creds = credential_manager.get_credentials()
                username_display = creds.get("username", "")
                domain_display = creds.get("domain", "")
                
                if domain_display:
                    credential_display = f"{domain_display}\\{username_display}"
                else:
                    credential_display = username_display
                    
                st.sidebar.success(f"Using credentials for: {credential_display}")
            elif st.session_state.get("scan_remote_machines", False):
                st.sidebar.warning("No credentials set. Remote scans may fail without proper authentication.")
    
    # Remote target sources (only show if remote scanning is enabled)
    if st.session_state.scan_remote_machines:
        target_source = st.sidebar.radio(
            "Select Target Source:",
            ("Text File", "Domain", "Active Directory"),
            key="target_source_type_radio",
            on_change=lambda: setattr(st.session_state, 'target_source_type', st.session_state.target_source_type_radio)
        )
        
        # Text File Upload
        if st.session_state.target_source_type == "Text File":
            uploaded_file = st.sidebar.file_uploader(
                "Upload a .txt file with hostnames/IPs (one per line):",
                type=["txt"],
                key="target_file_uploader",
                help="File should contain one hostname or IP address per line. Empty lines and lines starting with # will be ignored."
            )
            
            if uploaded_file is not None:
                try:
                    parsed_targets = parse_target_file(uploaded_file)
                    st.session_state.targets_from_file = parsed_targets
                    
                    if parsed_targets:
                        st.session_state.active_target_list = parsed_targets
                        st.session_state.active_target_source = "file"
                        st.session_state.last_parse_success_count = len(parsed_targets)
                        st.session_state.last_parse_error_message = None
                    else:  # File was empty or only whitespace/comment lines
                        st.session_state.active_target_list = []
                        st.session_state.active_target_source = "file"
                        st.session_state.last_parse_success_count = 0
                        st.session_state.last_parse_error_message = None
                
                except ValueError as e:
                    st.session_state.targets_from_file = []
                    st.session_state.active_target_list = []
                    st.session_state.active_target_source = "file"
                    st.session_state.last_parse_error_message = str(e)
                    st.session_state.last_parse_success_count = None
                    logger.error(f"Error processing uploaded file {uploaded_file.name}: {e}")
                
                except Exception as e:
                    st.session_state.targets_from_file = []
                    st.session_state.active_target_list = []
                    st.session_state.active_target_source = "file"
                    st.session_state.last_parse_error_message = f"Unexpected error: {str(e)}"
                    st.session_state.last_parse_success_count = None
                    logger.error(f"Unexpected error with file {uploaded_file.name}: {e}", exc_info=True)
            
            # File Upload Status
            with st.sidebar.expander("Target File Status", expanded=True):
                if "target_file_uploader" in st.session_state and st.session_state.target_file_uploader is not None:
                    current_uploaded_file = st.session_state.target_file_uploader
                    
                    if st.session_state.last_parse_error_message:
                        st.error(st.session_state.last_parse_error_message)
                    elif st.session_state.last_parse_success_count is not None:
                        if st.session_state.last_parse_success_count > 0:
                            st.success(f"{st.session_state.last_parse_success_count} computers loaded from {current_uploaded_file.name}.")
                        else:
                            st.warning(f"File {current_uploaded_file.name} is empty or contains no valid targets.")
                else:
                    st.caption("No file uploaded yet.")
        
        # Domain Input
        elif st.session_state.target_source_type == "Domain":
            domain_name = st.sidebar.text_input(
                "Enter Domain Name (e.g., corp.example.com):",
                key="domain_name_input",
                help="Enter the domain name to query for computers"
            )
            
            # Domain authentication options
            use_domain_auth = st.sidebar.checkbox(
                "Use Domain Authentication",
                key="use_domain_auth",
                help="Specify credentials for domain access (required for some domains)"
            )
            
            if use_domain_auth:
                domain_username = st.sidebar.text_input(
                    "Username:",
                    key="domain_username_input",
                    help="Domain username with format: DOMAIN\\username or username@domain.com"
                )
                
                domain_password = st.sidebar.text_input(
                    "Password:",
                    type="password",
                    key="domain_password_input",
                    help="Domain password for authentication"
                )
            
            # Test connection button to validate domain access
            if domain_name and st.sidebar.button("Validate Domain Connection", key="test_domain_connection"):
                try:
                    st.sidebar.info("Connecting to domain...")
                    
                    # Retrieve credentials if provided
                    username = None
                    password = None
                    if use_domain_auth:
                        username = st.session_state.get("domain_username_input", None)
                        password = st.session_state.get("domain_password_input", None)
                    
                    # Use our domain enumeration function to get computers
                    from src.core_logic.targets import get_computers_from_domain
                    computers = get_computers_from_domain(domain_name, username, password)
                    
                    # Update session state
                    st.session_state.targets_from_domain = computers
                    st.session_state.active_target_list = computers
                    st.session_state.active_target_source = "domain"
                    st.session_state.domain_last_query_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    # Show success message with count
                    if computers:
                        st.sidebar.success(f"Successfully connected to domain '{domain_name}' and found {len(computers)} computers.")
                    else:
                        st.sidebar.warning(f"Connected to domain '{domain_name}' but found no computers.")
                
                except ConnectionError as e:
                    st.sidebar.error(f"Connection error: {str(e)}")
                    logger.error(f"Domain connection error: {e}")
                    
                except Exception as e:
                    st.sidebar.error(f"Error: {str(e)}")
                    logger.error(f"Domain enumeration error: {e}", exc_info=True)
            
            # Show domain status if we've already queried
            if 'domain_last_query_time' in st.session_state and 'targets_from_domain' in st.session_state:
                with st.sidebar.expander("Domain Connection Status", expanded=True):
                    st.write(f"Last query: {st.session_state.domain_last_query_time}")
                    st.write(f"Found {len(st.session_state.targets_from_domain)} computers")
                    
                    # Option to clear domain results
                    if st.button("Clear Domain Results", key="clear_domain_results"):
                        if st.session_state.active_target_source == "domain":
                            st.session_state.active_target_list = []
                            st.session_state.active_target_source = None
                        
                        del st.session_state.targets_from_domain
                        del st.session_state.domain_last_query_time
                        st.rerun()
        
        # Active Directory Input
        elif st.session_state.target_source_type == "Active Directory":
            ad_path = st.sidebar.text_input(
                "AD Path (optional, e.g., OU=Servers,DC=corp,DC=example,DC=com):",
                key="ad_path_input",
                placeholder="Default domain context will be used if empty",
                help="Specify an AD path to scan or leave empty to use the default domain"
            )
            
            # AD authentication options
            use_ad_auth = st.sidebar.checkbox(
                "Use AD Authentication",
                key="use_ad_auth",
                help="Specify credentials for Active Directory access (required for some domains)"
            )
            
            if use_ad_auth:
                ad_username = st.sidebar.text_input(
                    "Username:",
                    key="ad_username_input",
                    help="AD username with format: DOMAIN\\username or username@domain.com"
                )
                
                ad_password = st.sidebar.text_input(
                    "Password:",
                    type="password",
                    key="ad_password_input",
                    help="AD password for authentication"
                )
            
            # Test AD connection button
            if st.sidebar.button("Query Active Directory", key="test_ad_connection"):
                try:
                    st.sidebar.info("Querying Active Directory...")
                    
                    # Retrieve credentials if provided
                    username = None
                    password = None
                    if use_ad_auth:
                        username = st.session_state.get("ad_username_input", None)
                        password = st.session_state.get("ad_password_input", None)
                    
                    # Query AD for computers
                    computers = get_computers_from_ad(ad_path, username, password)
                    
                    # Update session state
                    st.session_state.targets_from_ad = computers
                    st.session_state.active_target_list = computers
                    st.session_state.active_target_source = "ad"
                    st.session_state.ad_last_query_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    # Show success message with count
                    if computers:
                        st.sidebar.success(f"Successfully found {len(computers)} active computers in Active Directory.")
                    else:
                        st.sidebar.warning("Query successful but no active computers found in the specified AD path.")
                
                except ConnectionError as e:
                    st.sidebar.error(f"Connection error: {str(e)}")
                    logger.error(f"AD connection error: {e}")
                    
                except Exception as e:
                    st.sidebar.error(f"Error: {str(e)}")
                    logger.error(f"AD enumeration error: {e}", exc_info=True)
            
            # Show AD status if we've already queried
            if 'ad_last_query_time' in st.session_state and 'targets_from_ad' in st.session_state:
                with st.sidebar.expander("AD Query Status", expanded=True):
                    st.write(f"Last query: {st.session_state.ad_last_query_time}")
                    st.write(f"Found {len(st.session_state.targets_from_ad)} active computers")
                    
                    # Option to clear AD results
                    if st.button("Clear AD Results", key="clear_ad_results"):
                        if st.session_state.active_target_source == "ad":
                            st.session_state.active_target_list = []
                            st.session_state.active_target_source = None
                        
                        del st.session_state.targets_from_ad
                        del st.session_state.ad_last_query_time
                        st.rerun()
    
    # WMI Scan Options
    st.sidebar.subheader("WMI Data Collection Options")
    
    # Initialize selected options in session state if not already present
    if 'selected_wmi_options' not in st.session_state:
        st.session_state.selected_wmi_options = {
            opt_key: details['default_enabled'] 
            for opt_key, details in WMI_OPTIONS.items()
        }
    
    # Show select all/none buttons
    col1, col2 = st.sidebar.columns(2)
    if col1.button("Select All", key="select_all_wmi"):
        for key in WMI_OPTIONS.keys():
            st.session_state.selected_wmi_options[key] = True
        st.rerun()
    
    if col2.button("Select None", key="select_none_wmi"):
        for key in WMI_OPTIONS.keys():
            st.session_state.selected_wmi_options[key] = False
        st.rerun()
    
    # Count enabled options
    enabled_count = sum(1 for v in st.session_state.selected_wmi_options.values() if v)
    total_count = len(WMI_OPTIONS)
    st.sidebar.caption(f"Selected {enabled_count}/{total_count} options")
    
    # Create an expander to contain the options (keeps UI cleaner)
    with st.sidebar.expander("WMI Options", expanded=True):
        # Process WMI options in groups for better organization
        option_groups = {
            "System Information": ["computer_system", "operating_system", "bios", "time_zone"],
            "Hardware": ["processor", "physical_memory", "disk_drives", "logical_disks"],
            "Network": ["network_adapters", "network_config", "shared_resources"],
            "Software": ["installed_software", "services", "processes", "startup_commands"],
            "Security & Users": ["user_accounts", "security_settings", "event_logs", "environment_vars"]
        }
        
        # Flatten any options not in groups
        all_grouped_keys = [item for group in option_groups.values() for item in group]
        ungrouped_keys = [key for key in WMI_OPTIONS.keys() if key not in all_grouped_keys]
        
        if ungrouped_keys:
            option_groups["Other"] = ungrouped_keys
        
        # Display options by group
        for group_name, group_keys in option_groups.items():
            # Filter out any keys that don't exist in our WMI_OPTIONS
            valid_keys = [key for key in group_keys if key in WMI_OPTIONS]
            
            if valid_keys:  # Only show group if it has valid options
                st.markdown(f"**{group_name}**")
                
                for key in valid_keys:
                    option = WMI_OPTIONS[key]
                    checkbox_key = f"wmi_{key}"
                    
                    # Update the session state when checkbox is toggled
                    st.session_state.selected_wmi_options[key] = st.checkbox(
                        option['description'],
                        value=st.session_state.selected_wmi_options.get(key, option.get('default_enabled', False)),
                        key=checkbox_key,
                        help=f"CLI Argument: {option.get('cli_arg', '?')} | WMI Class: {option.get('wmi_class', 'Unknown')}"
                    )
    
    # Registry Scan Options
    st.sidebar.subheader("Registry Data Collection Options")
    
    # Initialize selected options in session state if not already present
    if 'selected_registry_options' not in st.session_state:
        st.session_state.selected_registry_options = {
            opt_key: details['default_enabled'] 
            for opt_key, details in REG_OPTIONS.items()
        }
    
    # Show select all/none buttons
    col1, col2 = st.sidebar.columns(2)
    if col1.button("Select All", key="select_all_reg"):
        for key in REG_OPTIONS.keys():
            st.session_state.selected_registry_options[key] = True
        st.rerun()
    
    if col2.button("Select None", key="select_none_reg"):
        for key in REG_OPTIONS.keys():
            st.session_state.selected_registry_options[key] = False
        st.rerun()
    
    # Count enabled options
    enabled_count = sum(1 for v in st.session_state.selected_registry_options.values() if v)
    total_count = len(REG_OPTIONS)
    st.sidebar.caption(f"Selected {enabled_count}/{total_count} options")
    
    # Create an expander to contain the options
    with st.sidebar.expander("Registry Options", expanded=True):
        # Process Registry options in groups for better organization
        option_groups = {
            "System Information": ["windows_version", "hardware_profiles"],
            "Software": ["installed_programs", "installed_components"],
            "Startup & Services": ["startup_items_machine", "startup_items_user", "services"],
            "Network & Internet": ["network_interfaces", "network_settings", "internet_settings"],
            "Security": ["windows_defender", "security_providers"],
            "Configuration": ["environment_vars", "installed_drivers"]
        }
        
        # Flatten any options not in groups
        all_grouped_keys = [item for group in option_groups.values() for item in group]
        ungrouped_keys = [key for key in REG_OPTIONS.keys() if key not in all_grouped_keys]
        
        if ungrouped_keys:
            option_groups["Other"] = ungrouped_keys
        
        # Display options by group
        for group_name, group_keys in option_groups.items():
            # Filter out any keys that don't exist in our REG_OPTIONS
            valid_keys = [key for key in group_keys if key in REG_OPTIONS]
            
            if valid_keys:  # Only show group if it has valid options
                st.markdown(f"**{group_name}**")
                
                for key in valid_keys:
                    option = REG_OPTIONS[key]
                    checkbox_key = f"reg_{key}"
                    
                    base_key = option.get('base_key', 'HKLM')  # Default to HKLM if not specified
                    reg_path = option.get('reg_path', 'Unknown path')
                    
                    # Update the session state when checkbox is toggled
                    st.session_state.selected_registry_options[key] = st.checkbox(
                        option['description'],
                        value=st.session_state.selected_registry_options.get(key, option.get('default_enabled', False)),
                        key=checkbox_key,
                        help=f"CLI Argument: {option.get('cli_arg', '?')} | Registry: {base_key}\\{reg_path}"
                    )
    
    # Output format options (for scan results)
    st.sidebar.subheader("Output Options")
    export_format = st.sidebar.selectbox(
        "Export Format:", 
        ["JSON", "Markdown", "XML", "HTML", "CSV", "Excel"],
        index=0,
        key="export_format_selection"
    )
    
    output_filename = st.sidebar.text_input(
        "Output Filename Base:",
        value="scan_report",
        key="output_filename_base_input",
        help="Base filename for scan reports (without extension)"
    )
    
    # Scan execution button
    if 'scan_running' not in st.session_state:
        st.session_state.scan_running = False
    
    if st.sidebar.button("Run Scan", key="run_scan", disabled=st.session_state.scan_running):
        logger.info("Scan button clicked.")
        
        # Validation: Check if any targets are defined
        has_targets = (
            st.session_state.scan_local_machine or 
            (st.session_state.scan_remote_machines and st.session_state.active_target_list)
        )
        
        if not has_targets:
            st.error("No targets defined. Please enable local machine scanning or configure remote targets.")
            logger.warning("Scan attempted with no targets defined")
        else:
            # Set scan as running to prevent multiple concurrent scans
            st.session_state.scan_running = True
            
            # Display scan initiation message
            st.info("Scan initiated. Please see progress below.")
            
            # Create a placeholder for scan progress/results
            if 'scan_results_area' not in st.session_state:
                st.session_state.scan_results_area = st.empty()
            
            # Gather all scan configuration parameters
            
            # 1. Targets
            target_source = st.session_state.get('active_target_source', None)  # 'file', 'domain', or 'ad'
            targets = st.session_state.get('active_target_list', [])
            
            # 2. Credentials (if provided)
            use_credentials = st.session_state.get('using_credentials', False)
            credentials = {}
            if use_credentials and credential_manager.has_credentials():
                credentials = credential_manager.get_credentials()
            
            # 3. WMI Options
            selected_wmi_options = st.session_state.get('selected_wmi_options', {})
            enabled_wmi_keys = [key for key, enabled in selected_wmi_options.items() if enabled]
            wmi_cli_args = [WMI_OPTIONS[key]['cli_arg'] for key in enabled_wmi_keys if key in WMI_OPTIONS]
            
            # 4. Registry Options
            selected_reg_options = st.session_state.get('selected_registry_options', {})
            enabled_reg_keys = [key for key, enabled in selected_reg_options.items() if enabled]
            reg_cli_args = [REG_OPTIONS[key]['cli_arg'] for key in enabled_reg_keys if key in REG_OPTIONS]
            
            # 5. Output Options
            export_format_code = {
                "JSON": "json",
                "XML": "xml", 
                "HTML": "html",
                "CSV": "csv",
                "Excel": "xlsx"
            }.get(export_format, "json")
            
            # Prepare the scan configuration
            scan_config = {
                "scan_local_machine": st.session_state.get('scan_local_machine', DEFAULT_SCAN_CONFIG["scan_local_machine"]),
                "scan_remote_machines": st.session_state.get('scan_remote_machines', DEFAULT_SCAN_CONFIG["scan_remote_machines"]),
                "target_source": target_source,
                "targets": targets,
                "credentials": credentials,
                "wmi_options": wmi_cli_args,
                "registry_options": reg_cli_args,
                "output_format": export_format_code,
                "output_filename": output_filename,
                "include_timestamp": True
            }
            
            # Extra information based on target source
            if target_source == 'domain':
                scan_config["domain_name"] = st.session_state.get('domain_name_input', '')
            elif target_source == 'ad':
                scan_config["ad_path"] = st.session_state.get('ad_path_input', '')
            
            # Log the configuration (excluding sensitive data)
            log_config = scan_config.copy()
            if 'credentials' in log_config:
                log_config['credentials'] = {
                    'username': log_config['credentials'].get('username', ''),
                    'has_password': bool(log_config['credentials'].get('password', '')),
                    'domain': log_config['credentials'].get('domain', '')
                }
            logger.info(f"Scan configuration prepared: {log_config}")
            
            # Create scan progress area
            scan_progress = st.empty()
            scan_progress.info("Preparing scan...")
            
            # Create scan details tabs for organizing results and logs
            scan_tabs = st.tabs(["Progress", "Logs", "Results", "Search"])
            
            # Progress tab content - will show a progress bar and summary
            with scan_tabs[0]:
                progress_area = st.empty()
                progress_status = st.empty()
                progress_bar = st.progress(0)
                
                # Results summary area (will be populated after scan completion)
                results_summary = st.empty()
            
            # Logs tab content - detailed log messages
            with scan_tabs[1]:
                log_container = st.container()
                with log_container:
                    # Add filters for log level visibility
                    st.caption("Filter log messages:")
                    log_filter_cols = st.columns(4)
                    if 'show_info_logs' not in st.session_state:
                        st.session_state.show_info_logs = True
                    if 'show_success_logs' not in st.session_state:
                        st.session_state.show_success_logs = True
                    if 'show_warning_logs' not in st.session_state:
                        st.session_state.show_warning_logs = True
                    if 'show_error_logs' not in st.session_state:
                        st.session_state.show_error_logs = True
                    
                    st.session_state.show_info_logs = log_filter_cols[0].checkbox("Info", value=st.session_state.show_info_logs, key="show_info_logs_cb")
                    st.session_state.show_success_logs = log_filter_cols[1].checkbox("Success", value=st.session_state.show_success_logs, key="show_success_logs_cb")
                    st.session_state.show_warning_logs = log_filter_cols[2].checkbox("Warning", value=st.session_state.show_warning_logs, key="show_warning_logs_cb")
                    st.session_state.show_error_logs = log_filter_cols[3].checkbox("Error", value=st.session_state.show_error_logs, key="show_error_logs_cb")
                    
                    # Create the log display area
                    log_area = st.empty()
                
                # Initialize log messages storage
                log_messages = []
                
                # Define UI callback for scan progress updates
                def ui_update_callback(message, level="info", target=None):
                    # Handle progress updates
                    if "Processing target " in message and "/" in message:
                        try:
                            # Extract progress information from message format "Processing target X/Y: target_name"
                            progress_parts = message.split("Processing target ")[1].split("/")
                            current = int(progress_parts[0])
                            total = int(progress_parts[1].split(":")[0])
                            target_name = progress_parts[1].split(": ")[1]
                            
                            # Update progress bar
                            progress_bar.progress(current / total)
                            progress_status.text(f"Processing {current} of {total} targets: {target_name}")
                            
                        except (IndexError, ValueError) as e:
                            logger.warning(f"Could not parse progress from message: {message}. Error: {e}")
                    
                    # Update completion status
                    if level == "success" and "completed in" in message:
                        progress_bar.progress(1.0)
                        progress_status.success("Scan completed!")
                    
                    # Format log entry with timestamp and target info
                    target_prefix = f"[{target}] " if target else ""
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    log_entry = f"{timestamp} - {target_prefix}{message}"
                    
                    # Store the log message
                    log_messages.append((log_entry, level, target))
                    
                    # Determine which log levels to display based on filters
                    visible_levels = []
                    if st.session_state.show_info_logs:
                        visible_levels.append("info")
                    if st.session_state.show_success_logs:
                        visible_levels.append("success")
                    if st.session_state.show_warning_logs:
                        visible_levels.append("warning")
                    if st.session_state.show_error_logs:
                        visible_levels.append("error")
                    
                    filtered_messages = [(entry, lvl, tgt) for entry, lvl, tgt in log_messages if lvl in visible_levels]
                    
                    # Build the log display with scrollable area
                    log_html = "<div style='height: 400px; overflow-y: auto; background-color: #0e1117; padding: 10px; border-radius: 5px;'>"
                    
                    # No logs message if empty
                    if not filtered_messages:
                        log_html += "<div style='color: #888; text-align: center; margin-top: 20px;'>No log entries match the current filter settings</div>"
                    
                    # Add each log entry with appropriate styling
                    for entry, entry_level, entry_target in filtered_messages:
                        icon = {
                            "info": "ℹ️",
                            "success": "✅",
                            "warning": "⚠️",
                            "error": "❌"
                        }.get(entry_level, "ℹ️")
                        
                        color = {
                            "info": "#ffffff",  # white
                            "success": "#00ff00",  # green
                            "warning": "#ffaa00",  # orange
                            "error": "#ff5555"    # red
                        }.get(entry_level, "#ffffff")
                        
                        # Highlight target-specific messages with a subtle background
                        bg_color = "#1a1f2d" if entry_target else "transparent"
                        
                        log_html += f"""
                        <div style='color: {color}; margin-bottom: 4px; padding: 4px; 
                                  background-color: {bg_color}; border-radius: 3px;'>
                            {icon} {entry}
                        </div>
                        """
                    log_html += "</div>"
                    
                    # Update the log display
                    log_area.markdown(log_html, unsafe_allow_html=True)
            
            # Results tab will be updated after scan completion
            with scan_tabs[2]:
                detailed_results_area = st.empty()
                st.caption("Scan results will appear here after completion.")
                
                # Initialize the orchestrator and start the scan
                orchestrator = ScanOrchestrationService(ui_update_callback)
                
                # Execute the scan (this will update UI through the callback)
                scan_started = orchestrator.start_scan_batch(scan_config)
                
                if scan_started:
                    # Scan completed
                    scan_progress.success("Scan completed!")
                    
                    # Get scan results
                    results = orchestrator.get_results()
                    stats = orchestrator.get_scan_stats()
                    
                    # Update the progress tab with summary metrics
                    with scan_tabs[0]:
                        results_summary.markdown("### Scan Summary")
                        metric_cols = st.columns(3)
                        metric_cols[0].metric("Targets Scanned", stats.get("target_count", 0))
                        metric_cols[1].metric("Successful", stats.get("success_count", 0))
                        metric_cols[2].metric("Errors", stats.get("error_count", 0))
                        
                        # Display time information
                        if "duration_seconds" in stats:
                            st.info(f"Scan completed in {stats['duration_seconds']:.2f} seconds")
                            
                        # Display report information if available
                        if "report_paths" in stats and stats["report_paths"]:
                            st.subheader("Generated Reports")
                            for report_type, report_path in stats["report_paths"].items():
                                # Special handling for Markdown which may have multiple files
                                if isinstance(report_path, list):
                                    st.success(f"{report_type.upper()} Reports: {len(report_path)} individual files generated")
                                    
                                    # List the first few files
                                    with st.expander("View Generated Files", expanded=False):
                                        for i, path in enumerate(report_path[:10]):  # Show first 10 files
                                            filename = os.path.basename(path)
                                            st.write(f"{i+1}. {filename}")
                                        
                                        if len(report_path) > 10:
                                            st.write(f"... and {len(report_path) - 10} more files")
                                            
                                    st.info(f"Reports saved to output_files/ directory")
                                else:
                                    # Standard handling for single-file reports
                                    filename = os.path.basename(report_path)
                                    st.success(f"{report_type.upper()} Report: {filename}")
                                    
                                    # Create a download button (in a real app with file access)
                                    # Here we just display a message about where to find the file
                                    st.info(f"Report saved to {report_path}")
                                
                        # Add option to export additional results
                        st.button("Export Additional Reports", key="export_results_btn")
                    
                    # Update the results tab with detailed information
                    with scan_tabs[2]:
                        # Clear the placeholder and add real content
                        detailed_results_area.empty()
                        
                        # Summary of collected data by target
                        st.subheader("Collected Data by Target")
                        for target, target_data in results.items():
                            with st.expander(f"Target: {target}", expanded=False):
                                # Display any errors for this target
                                if target_data.get("errors"):
                                    st.error("Errors encountered:")
                                    for err in target_data["errors"]:
                                        st.markdown(f"- {err}")
                                
                                # Display WMI data summary
                                if "wmi_data" in target_data:
                                    st.markdown("#### WMI Data Collected")
                                    wmi_data = target_data["wmi_data"]
                                    if wmi_data:
                                        wmi_table_data = {"WMI Class": [], "Status": [], "Items": []}
                                        for wmi_class, wmi_result in wmi_data.items():
                                            wmi_table_data["WMI Class"].append(wmi_class)
                                            wmi_table_data["Status"].append(wmi_result.get("status", "Unknown"))
                                            wmi_table_data["Items"].append(wmi_result.get("count", 0))
                                        
                                        st.dataframe(wmi_table_data)
                                    else:
                                        st.caption("No WMI data was collected")
                                
                                # Display Registry data summary
                                if "registry_data" in target_data:
                                    st.markdown("#### Registry Data Collected")
                                    reg_data = target_data["registry_data"]
                                    if reg_data:
                                        reg_table_data = {"Registry Key": [], "Status": [], "Items": []}
                                        for reg_key, reg_result in reg_data.items():
                                            reg_table_data["Registry Key"].append(reg_key)
                                            reg_table_data["Status"].append(reg_result.get("status", "Unknown"))
                                            reg_table_data["Items"].append(reg_result.get("count", 0))
                                        
                                        st.dataframe(reg_table_data)
                                    else:
                                        st.caption("No Registry data was collected")
                    
                    # Reset scan running flag
                    st.session_state.scan_running = False
                else:
                    # Scan failed to start
                    scan_progress.error("Failed to start scan. Check logs for details.")
                    st.session_state.scan_running = False
    
    # Main content area
    st.header("Welcome to Windows System Scanner Pro")
    st.write("""
    This application allows you to scan and analyze Windows system configurations.
    Use the sidebar to configure your scan options and click 'Run Scan' to begin.
    
    Scan results will be displayed here and can be exported to various formats.
    """)
    
    # Target Summary in Main Area
    if st.session_state.scan_remote_machines and st.session_state.active_target_list:
        with st.expander("Configured Target Machines", expanded=True):
            st.write(f"Source: {st.session_state.active_target_source}")
            st.write(f"Total targets: {len(st.session_state.active_target_list)}")
            # Display targets in a scrollable area
            st.code("\n".join(st.session_state.active_target_list))
    
    # Information about the application
    with st.expander("About Windows System Scanner Pro"):
        st.write("""
        Windows System Scanner Pro is a comprehensive tool for scanning, analyzing, and reporting
        on Windows system configurations, hardware, software, and security settings.
        
        This tool leverages Windows Management Instrumentation (WMI), the Windows Registry,
        and Active Directory Services Interface (ADSI) to provide detailed system information.
        """)
    
    # Placeholder for future scan results
    st.header("Scan Results")
    st.info("No scan results available. Configure and run a scan to see results here.")
    
    # Footer
    st.markdown("---")
    st.caption(f"Windows System Scanner Pro - © {datetime.now().year}")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        st.error(f"An error occurred: {e}")
