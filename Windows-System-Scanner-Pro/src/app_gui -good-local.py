"""
Windows System Scanner Pro - Main GUI Application

This module contains the main Streamlit-based GUI application for the Windows System Scanner Pro.
It provides a user interface for configuring, running, and viewing system scans.
"""

import streamlit as st
import os
import sys
import logging # Standard logging
from datetime import datetime
import json
import pandas as pd
import uuid # For unique keys in UI
from typing import Dict, Any, List, Optional, Callable, Union # ENSURED THIS IS PRESENT

# Calculate the project root directory (which is two levels up from src/app_gui.py)
# and add it to sys.path if not already there.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
    print(f"DEBUG: Added to sys.path for app_gui.py: {PROJECT_ROOT}") # For debugging

# --- Attempt to import setup_logger and initialize, with fallback ---
logger = None
try:
    from src.core_logic.logger import setup_logger
    logger = setup_logger()
    logger.info("app_gui.py: Successfully initialized logger from src.core_logic.logger")
except ImportError as e_logger_import:
    logger = logging.getLogger("windows_scanner_gui_fallback")
    if not logger.handlers:
        logger.setLevel(logging.DEBUG)
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.DEBUG)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(module)s - %(funcName)s - %(lineno)d - %(message)s')
        ch.setFormatter(formatter)
        logger.addHandler(ch)
    logger.error(f"app_gui.py: Could not import setup_logger from src.core_logic.logger: {e_logger_import}. Using fallback basic logger.", exc_info=True)
    logger.warning("app_gui.py: Please CREATE or FIX src/core_logic/logger.py and its setup_logger function. Ensure it configures the 'windows_scanner' logger to DEBUG level with appropriate handlers for full diagnostics.")
except Exception as e_setup_logger_general:
    if logger is None: logger = logging.getLogger("windows_scanner_gui_critical_fallback")
    if not logger.handlers:
        logger.setLevel(logging.ERROR)
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.ERROR)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        ch.setFormatter(formatter)
        logger.addHandler(ch)
    logger.critical(f"app_gui.py: CRITICAL ERROR during setup_logger() call: {e_setup_logger_general}. Logging may be incomplete.", exc_info=True)
# --- End Logger Setup ---


# --- Import project modules with robust fallbacks ---
WMI_OPTIONS, REG_OPTIONS, DEFAULT_SCAN_CONFIG = {}, {}, {"output_dir":"output_files_placeholder_gui"}
ScanOrchestrationService = None
parse_target_file, get_computers_from_domain, get_computers_from_ad, credential_manager = None, None, None, None
scan_history_page, anomaly_detection_page, search_results_page, visualization_page, database_page = None, None, None, None, None

try:
    from src.config import WMI_OPTIONS as WMI_FROM_CONFIG, REG_OPTIONS as REG_FROM_CONFIG, DEFAULT_SCAN_CONFIG as DEF_SCAN_CFG_FROM_CONFIG
    WMI_OPTIONS, REG_OPTIONS, DEFAULT_SCAN_CONFIG = WMI_FROM_CONFIG, REG_FROM_CONFIG, DEF_SCAN_CFG_FROM_CONFIG
    logger.info("app_gui.py: Successfully imported WMI_OPTIONS, REG_OPTIONS, DEFAULT_SCAN_CONFIG from src.config")
except ImportError as e_conf:
    logger.error(f"app_gui.py: Failed to import from src.config: {e_conf}. Using minimal placeholders for WMI/REG_OPTIONS.", exc_info=True)

try:
    from src.core_logic.targets import parse_target_file as ptf, get_computers_from_domain as gcfd
    from src.core_logic.ad_targets import get_computers_from_ad as gcfad
    from src.core_logic.credentials import credential_manager as cm
    parse_target_file, get_computers_from_domain, get_computers_from_ad, credential_manager = ptf, gcfd, gcfad, cm
    logger.info("app_gui.py: Successfully imported target and credential management modules.")
except ImportError as e_targets_creds:
    logger.error(f"app_gui.py: Failed to import target/credential modules: {e_targets_creds}. Using placeholders.", exc_info=True)
    if 'credential_manager' not in globals() or credential_manager is None:
        class CredentialManagerPlaceholder:
            def get_credentials(self): return {}
            def set_credentials(self, username, password, domain=None): pass
            def has_credentials(self): return False
            def clear_credentials(self): pass
            def get_credential_tuple(self): return ("", "", None)
        credential_manager = CredentialManagerPlaceholder()
        logger.warning("app_gui.py: Using placeholder for credential_manager.")
    if 'parse_target_file' not in globals() or parse_target_file is None:
        def parse_target_file(uploaded_file): logger.warning("Using placeholder parse_target_file."); return []
    if 'get_computers_from_domain' not in globals() or get_computers_from_domain is None:
        def get_computers_from_domain(domain_name, username=None, password=None): logger.warning("Using placeholder get_computers_from_domain."); return []
    if 'get_computers_from_ad' not in globals() or get_computers_from_ad is None:
        def get_computers_from_ad(ad_path=None, username=None, password=None): logger.warning("Using placeholder get_computers_from_ad."); return []


try:
    from src.core_logic.scan_orchestrator import ScanOrchestrationService as SOS_actual
    ScanOrchestrationService = SOS_actual
    logger.info("app_gui.py: Successfully imported ScanOrchestrationService.")
except ImportError as e_sos:
    logger.error(f"app_gui.py: Core logic module 'scan_orchestrator' not found or failed to import: {e_sos}. Using placeholder. Scan functionality will be limited.", exc_info=True)
    if 'ScanOrchestrationService' not in globals() or ScanOrchestrationService is None:
        class ScanOrchestrationService:
            def __init__(self, ui_update_callback=None):
                self.ui_update_callback = ui_update_callback
                self.scan_config = {}
                self.report_paths_dict = {}
                self.simulated_report_path = ""
                logger.error("Using PLACEHOLDER ScanOrchestrationService in app_gui.py")

            def configure_scan(self, config: Dict[str, Any]):
                self.scan_config = config
                logger.debug(f"Placeholder ScanOrchestrationService: configure_scan called with: {config.get('output_filename', 'N/A')}")

            def start_scan_batch(self, scan_config_arg: Optional[Dict[str, Any]] = None) -> bool:
                config_to_use = scan_config_arg if scan_config_arg is not None else self.scan_config

                if not config_to_use:
                    if self.ui_update_callback:
                        self.ui_update_callback("Placeholder: Scan configuration missing.", "error")
                    logger.error("Placeholder ScanOrchestrationService: Scan configuration missing.")
                    return False

                if self.ui_update_callback:
                    self.ui_update_callback("Placeholder: Scan started (actual orchestrator missing).", "info")

                ts_for_filename = datetime.now().strftime('%Y%m%d_%H%M%S')
                output_dir = config_to_use.get("output_dir", DEFAULT_SCAN_CONFIG.get("output_dir", "output_files_placeholder"))
                output_filename = config_to_use.get('output_filename', 'scan_report_placeholder')
                output_format = config_to_use.get('output_format', 'json')

                self.simulated_report_path = os.path.join(
                    output_dir,
                    f"{output_filename}_{ts_for_filename}.{output_format}"
                )
                self.report_paths_dict = {output_format: self.simulated_report_path}

                if output_format == 'json':
                    try:
                        os.makedirs(os.path.dirname(self.simulated_report_path), exist_ok=True)
                        with open(self.simulated_report_path, 'w') as f_dummy_init:
                            json.dump({"placeholder_gui_init": "dummy scan data for placeholder orchestrator", "config_used": config_to_use}, f_dummy_init)
                        logger.info(f"Placeholder orchestrator created dummy report: {self.simulated_report_path}")
                    except Exception as e_dummy_report:
                        logger.error(f"Placeholder orchestrator failed to create dummy report: {e_dummy_report}")
                return True

            def get_results(self):
                return {"localhost": {"target":"localhost", "timestamp": datetime.now().isoformat(), "wmi_data": {}, "registry_data":{}, "errors":["Placeholder orchestrator used."]}}

            def get_scan_stats(self):
                return {"target_count": 0, "success_count":0, "error_count":0, "duration_seconds":0.1, "report_paths": self.report_paths_dict}

        ScanOrchestrationService = ScanOrchestrationService # type: ignore

page_modules_loaded = True
try:
    from src.scan_history_page import scan_history_page
    from src.anomaly_detection_page import anomaly_detection_page
    from src.search_results_page import search_results_page
    from src.visualization_page import visualization_page
    from src.database_page import database_page
    from src.monitoring_page import monitoring_page
    logger.info("app_gui.py: Successfully imported page modules.")
except ImportError as e_page_import:
    logger.error(f"app_gui.py: Failed to import one or more page modules: {e_page_import}. Some navigation options may not work.", exc_info=True)
    page_modules_loaded = False
    def scan_history_page(): st.error("Scan History page module failed to load. Check logs.")
    def anomaly_detection_page(): st.error("Anomaly Detection page module failed to load. Check logs.")
    def search_results_page(): st.error("Search Results page module failed to load. Check logs.")
    def visualization_page(): st.error("Visualizations page module failed to load. Check logs.")
    def database_page(): st.error("Database page module failed to load. Check logs.")
    def monitoring_page(): st.error("Monitoring page module failed to load. Check logs.")


def get_wmi_options_map():
    current_wmi_options = WMI_OPTIONS if isinstance(WMI_OPTIONS, dict) else {}
    the_map = {}
    for key, details in current_wmi_options.items():
        if isinstance(details, dict) and 'cli_arg' in details:
            the_map[details['cli_arg']] = {'name': key, **details}
    return the_map

def get_reg_options_map():
    current_reg_options = REG_OPTIONS if isinstance(REG_OPTIONS, dict) else {}
    the_map = {}
    for key, details in current_reg_options.items():
        if isinstance(details, dict) and 'cli_arg' in details:
            the_map[details['cli_arg']] = {'name': key, **details}
    return the_map

def transform_orchestrator_results_to_detailed_format(orchestrator_results: dict) -> dict:
    logger.debug(f"GUI Transform: Starting transformation. Input orchestrator_results keys: {list(orchestrator_results.keys())}")
    final_detailed_results = {}
    wmi_options_map_by_cli_arg = get_wmi_options_map()
    reg_options_map_by_cli_arg = get_reg_options_map()

    for target, target_data_from_orchestrator in orchestrator_results.items():
        logger.debug(f"GUI Transform: Processing target '{target}'")
        transformed_target_data = {
            "target": target_data_from_orchestrator.get("target", target),
            "timestamp": target_data_from_orchestrator.get("timestamp", datetime.now().isoformat()),
            "wmi_data": {},
            "registry_data": {},
            "errors": target_data_from_orchestrator.get("errors", [])
        }

        if "wmi_data" in target_data_from_orchestrator and isinstance(target_data_from_orchestrator["wmi_data"], dict) :
            for cli_arg, wmi_item_from_orchestrator in target_data_from_orchestrator["wmi_data"].items():
                stripped_cli_arg = str(cli_arg).strip()
                option_details = wmi_options_map_by_cli_arg.get(stripped_cli_arg)
                if option_details:
                    wmi_class_name = option_details.get("wmi_class", f"Unknown_WMI_Class_for_cli_arg_{stripped_cli_arg}")
                    collected_data = wmi_item_from_orchestrator.get("data", [])
                    transformed_target_data["wmi_data"][wmi_class_name] = {
                        "status": wmi_item_from_orchestrator.get("status", "unknown"),
                        "count": wmi_item_from_orchestrator.get("count", len(collected_data) if isinstance(collected_data, list) else 0),
                        "data": collected_data,
                        "error": wmi_item_from_orchestrator.get("error")
                    }
                else:
                    logger.warning(f"GUI Transform: Unrecognized WMI cli_arg '{stripped_cli_arg}' for target '{target}'. Storing as unmapped.")
                    transformed_target_data["wmi_data"][f"unmapped_wmi_{stripped_cli_arg}"] = wmi_item_from_orchestrator

        if "registry_data" in target_data_from_orchestrator and isinstance(target_data_from_orchestrator["registry_data"], dict):
            for cli_arg, reg_item_from_orchestrator in target_data_from_orchestrator["registry_data"].items():
                stripped_cli_arg = str(cli_arg).strip()
                option_details = reg_options_map_by_cli_arg.get(stripped_cli_arg)
                if option_details:
                    reg_path = option_details.get("reg_path", f"Unknown_Reg_Path_for_cli_arg_{stripped_cli_arg}")
                    base_key = option_details.get("base_key_str", "HKLM")
                    full_reg_path = f"{base_key}\\{reg_path}" if base_key and reg_path else (base_key or reg_path or f"Unknown_Reg_Path_for_cli_arg_{stripped_cli_arg}")

                    actual_values = reg_item_from_orchestrator.get("values", {})
                    status_from_orchestrator = reg_item_from_orchestrator.get("status", "unknown")
                    is_error_dict = isinstance(actual_values, dict) and "Error" in actual_values

                    transformed_target_data["registry_data"][full_reg_path] = {
                        "status": status_from_orchestrator,
                        "count": len(actual_values) if isinstance(actual_values, dict) and not is_error_dict else 0,
                        "values": actual_values,
                        "error": reg_item_from_orchestrator.get("error")
                    }
                else:
                    logger.warning(f"GUI Transform: Unrecognized Registry cli_arg '{stripped_cli_arg}' for target '{target}'. Storing as unmapped.")
                    transformed_target_data["registry_data"][f"unmapped_reg_{stripped_cli_arg}"] = reg_item_from_orchestrator

        final_detailed_results[target] = transformed_target_data

    logger.info("Transformed orchestrator results to final detailed format for JSON report and UI.")
    return final_detailed_results


def initialize_session_state():
    safe_default_scan_config = DEFAULT_SCAN_CONFIG if isinstance(DEFAULT_SCAN_CONFIG, dict) else {}
    safe_wmi_options = WMI_OPTIONS if isinstance(WMI_OPTIONS, dict) else {}
    safe_reg_options = REG_OPTIONS if isinstance(REG_OPTIONS, dict) else {}

    defaults = {
        'active_target_list': [], 'active_target_source': None,
        'last_parse_error_message': None, 'last_parse_success_count': None,
        'target_source_type': "Text File",
        'scan_local_machine': safe_default_scan_config.get("scan_local_machine", True),
        'scan_remote_machines': safe_default_scan_config.get("scan_remote_machines", False),
        'last_scan_results': None, 'log_area_placeholder': None,
        'show_info_logs': True, 'show_success_logs': True,
        'show_warning_logs': True, 'show_error_logs': True,
        'current_page': "scanner", 'scan_running': False, 'using_credentials': False,
        'domain_name_input':"", 'ad_path_input':"",
        'export_format_selection': "JSON", 'output_filename_base_input': "scan_report",
        'last_scan_results_displayed_once': False,
        'selected_wmi_options': {k: d.get('default_enabled',False) for k, d in safe_wmi_options.items() if isinstance(d, dict)},
        'selected_registry_options': {k: d.get('default_enabled',False) for k, d in safe_reg_options.items() if isinstance(d, dict)},
        'ti_domain_main': safe_default_scan_config.get("domain", ""),
        'ti_user_main': safe_default_scan_config.get("username", ""),
        'ti_pass_main': ""
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def display_scanner_page():
    st.header("Scanner")
    st.write("Configure scan options in the sidebar, then click 'Run Scan'.")

    if st.sidebar.button("Run Scan", key="run_scan_button_main", disabled=st.session_state.scan_running):
        logger.info("Run Scan button clicked (from sidebar).")

        if st.session_state.get("using_credentials"):
            current_sidebar_domain = st.session_state.get("ti_domain_main", "")
            current_sidebar_username = st.session_state.get("ti_user_main", "")
            current_sidebar_password = st.session_state.get("ti_pass_main", "")

            if current_sidebar_username and current_sidebar_password:
                logger.info(f"Run Scan: Updating credential_manager with current sidebar inputs: User='{current_sidebar_username}', Domain='{current_sidebar_domain}'")
                if credential_manager:
                    credential_manager.set_credentials(
                        username=current_sidebar_username,
                        password=current_sidebar_password,
                        domain=current_sidebar_domain or None
                    )
                else:
                    logger.error("Run Scan: credential_manager is None. Cannot set credentials.")
                    st.error("Credential manager not available. Cannot set credentials.")
            elif credential_manager and credential_manager.has_credentials():
                 logger.warning("Run Scan: 'Use Credentials' checked, but current sidebar username/password fields are empty. Using previously saved credentials (if any).")
            else:
                logger.error("Run Scan: 'Use Credentials' checked, but sidebar username/password fields are empty and no credentials were previously saved. Remote scan requiring auth may fail.")
                st.error("Username and Password must be filled in the sidebar when 'Use Credentials' is active and no credentials are saved.")

        has_targets = st.session_state.scan_local_machine or \
                      (st.session_state.scan_remote_machines and st.session_state.active_target_list)

        if not has_targets:
            st.error("No targets defined. Enable local scan or configure remote targets.")
        else:
            st.session_state.scan_running = True
            st.info("Scan initiated. View progress below.")

            wmi_options_for_scan = WMI_OPTIONS if isinstance(WMI_OPTIONS, dict) else {}
            reg_options_for_scan = REG_OPTIONS if isinstance(REG_OPTIONS, dict) else {}
            safe_default_scan_config = DEFAULT_SCAN_CONFIG if isinstance(DEFAULT_SCAN_CONFIG, dict) else {}
            default_output_dir = safe_default_scan_config.get("output_dir", "output_files")

            scan_config = {
                "scan_local_machine": st.session_state.scan_local_machine,
                "scan_remote_machines": st.session_state.scan_remote_machines,
                "target_source": st.session_state.active_target_source,
                "targets": st.session_state.active_target_list,
                "credentials": credential_manager.get_credentials() if st.session_state.using_credentials and credential_manager else {},
                "wmi_options": [wmi_options_for_scan[k]['cli_arg'] for k, v in st.session_state.selected_wmi_options.items() if v and k in wmi_options_for_scan and isinstance(wmi_options_for_scan.get(k), dict) and 'cli_arg' in wmi_options_for_scan[k]],
                "registry_options": [reg_options_for_scan[k]['cli_arg'] for k, v in st.session_state.selected_registry_options.items() if v and k in reg_options_for_scan and isinstance(reg_options_for_scan.get(k), dict) and 'cli_arg' in reg_options_for_scan[k]],
                "output_format": {"JSON": "json", "XML": "xml", "HTML": "html", "CSV": "csv", "Excel": "xlsx", "Markdown": "md"}.get(st.session_state.export_format_selection, "json"),
                "output_filename": st.session_state.output_filename_base_input,
                "include_timestamp": True,
                "output_dir": default_output_dir
            }
            if scan_config["target_source"] == 'domain': scan_config["domain_name"] = st.session_state.domain_name_input
            elif scan_config["target_source"] == 'ad': scan_config["ad_path"] = st.session_state.ad_path_input

            logger.info(f"Scan config for orchestrator: {json.dumps(scan_config, default=str)}")

            scan_progress_ui_area = st.empty()
            scan_progress_ui_area.info("Preparing scan...")
            scan_tabs_ui = st.tabs(["Progress", "Logs", "Results"])

            log_messages_list_local = []

            with scan_tabs_ui[0]:
                progress_status_display = st.empty()
                progress_bar_display = st.progress(0)
                scan_summary_metrics_display = st.empty()

            with scan_tabs_ui[1]:
                st.caption("Filter log messages:")
                log_cols = st.columns(4)
                st.session_state.show_info_logs = log_cols[0].checkbox("Info", value=st.session_state.show_info_logs, key="log_info_cb_dsp_scanner_page")
                st.session_state.show_success_logs = log_cols[1].checkbox("Success", value=st.session_state.show_success_logs, key="log_success_cb_dsp_scanner_page")
                st.session_state.show_warning_logs = log_cols[2].checkbox("Warning", value=st.session_state.show_warning_logs, key="log_warning_cb_dsp_scanner_page")
                st.session_state.show_error_logs = log_cols[3].checkbox("Error", value=st.session_state.show_error_logs, key="log_error_cb_dsp_scanner_page")
                st.session_state.log_area_placeholder = st.empty()

                def ui_update_callback_func(message, level="info", target=None):
                    nonlocal log_messages_list_local
                    if "Processing target " in message and "/" in message:
                        try:
                            parts = message.split("Processing target ")[1].split("/")
                            current = int(parts[0]); total = int(parts[1].split(":")[0])
                            target_name = parts[1].split(": ")[1] if ": " in parts[1] else "N/A"
                            progress_bar_display.progress(current/total if total > 0 else 0)
                            progress_status_display.text(f"Processing {current}/{total}: {target_name}")
                        except: progress_status_display.text(message)
                    elif "Scan batch completed in" in message and level == "success":
                        progress_bar_display.progress(1.0)
                        progress_status_display.success("Scan completed!")
                    else:
                        progress_status_display.text(message)

                    log_ts = datetime.now().strftime("%H:%M:%S")
                    log_msg_entry = f"{log_ts} - {f'[{target}] ' if target else ''}{message}"
                    log_messages_list_local.append((log_msg_entry, level, target))

                    active_levels = []
                    if st.session_state.show_info_logs: active_levels.append("info")
                    if st.session_state.show_success_logs: active_levels.append("success")
                    if st.session_state.show_warning_logs: active_levels.append("warning")
                    if st.session_state.show_error_logs: active_levels.append("error")

                    filtered_logs = [m for m in log_messages_list_local if m[1] in active_levels]
                    html_logs = "<div style='height:300px; overflow-y:auto; background-color:#0E1117; padding:10px; border-radius:5px; font-family:monospace;'>"
                    if not filtered_logs: html_logs += "<div style='color:#888; text-align:center;'>No logs match filter.</div>"
                    for msg_text, msg_level, msg_target in filtered_logs:
                        icon = {"info":"ℹ️", "success":"✅", "warning":"⚠️", "error":"❌"}.get(msg_level, "▪️")
                        color = {"info":"#FFF", "success":"#2E7D32", "warning":"#FF8F00", "error":"#D32F2F"}.get(msg_level, "#AAA")
                        html_logs += f"<div style='color:{color}; margin-bottom:3px;'>{icon} {msg_text}</div>"
                    html_logs += "</div>"
                    if st.session_state.log_area_placeholder: st.session_state.log_area_placeholder.markdown(html_logs, unsafe_allow_html=True)

            with scan_tabs_ui[2]:
                scan_results_display_area = st.empty()
                scan_results_display_area.caption("Results will appear here post-scan.")

            if ScanOrchestrationService is None:
                logger.critical("ScanOrchestrationService is None (placeholder active). Cannot proceed with scan.")
                st.error("Critical error: ScanOrchestrationService not loaded. Scan aborted.")
                st.session_state.scan_running = False
                return

            orchestration_service = ScanOrchestrationService(ui_update_callback_func)
            orchestration_service.configure_scan(scan_config)
            scan_ok = orchestration_service.start_scan_batch()

            if scan_ok:
                results_from_orchestrator = orchestration_service.get_results()
                stats_from_orchestrator = orchestration_service.get_scan_stats()

                st.session_state.last_scan_results = transform_orchestrator_results_to_detailed_format(
                    results_from_orchestrator
                )

                if scan_config.get("output_format") == "json":
                    gui_transformed_json_filename_base = scan_config.get('output_filename', 'scan_report')
                    ts_for_gui_filename = datetime.now().strftime('%Y%m%d_%H%M%S')
                    gui_transformed_json_filename = f"{gui_transformed_json_filename_base}_{ts_for_gui_filename}_gui_transformed.json"

                    output_dir_for_gui = scan_config.get("output_dir", DEFAULT_SCAN_CONFIG.get("output_dir", "output_files"))
                    if not output_dir_for_gui:
                        output_dir_for_gui = "output_files"
                        logger.warning(f"Output directory for GUI JSON was not determined, defaulting to '{output_dir_for_gui}'")

                    gui_json_path = os.path.join(output_dir_for_gui, gui_transformed_json_filename)

                    logger.info(f"Attempting to save GUI's transformed JSON report to: {gui_json_path}")
                    try:
                        os.makedirs(os.path.dirname(gui_json_path), exist_ok=True)
                        with open(gui_json_path, 'w', encoding='utf-8') as f_json_out:
                            json.dump(st.session_state.last_scan_results, f_json_out, indent=4, default=str)
                        logger.info(f"GUI successfully saved its transformed JSON report to: {gui_json_path}")
                        ui_update_callback_func(f"GUI transformed JSON report saved: {os.path.basename(gui_json_path)}", "info")
                        if "report_paths" not in stats_from_orchestrator: stats_from_orchestrator["report_paths"] = {}
                        stats_from_orchestrator["report_paths"]["json_gui_transformed"] = gui_json_path
                    except TypeError as e_type:
                        logger.error(f"TypeError saving GUI's transformed JSON to {gui_json_path}: {e_type}. Data: {str(st.session_state.last_scan_results)[:500]}", exc_info=True)
                        st.error(f"TypeError saving GUI JSON report: {e_type}. Check logs for data structure.")
                    except Exception as e_save_final:
                        logger.error(f"Error saving GUI's transformed JSON to {gui_json_path}: {e_save_final}", exc_info=True)
                        st.error(f"Error saving GUI JSON report: {e_save_final}")


                with scan_tabs_ui[0]:
                    scan_summary_metrics_display.markdown("### Scan Summary")
                    metric_cols = scan_summary_metrics_display.columns(3)
                    metric_cols[0].metric("Targets", stats_from_orchestrator.get("target_count",0))
                    metric_cols[1].metric("Successful", stats_from_orchestrator.get("success_count",0))
                    metric_cols[2].metric("Errors", stats_from_orchestrator.get("error_count",0))
                    if "duration_seconds" in stats_from_orchestrator:
                        scan_summary_metrics_display.info(f"Completed in {stats_from_orchestrator['duration_seconds']:.2f}s")

                    if stats_from_orchestrator.get("report_paths"):
                        scan_summary_metrics_display.subheader("Generated Reports")
                        for r_type, r_path_info in stats_from_orchestrator["report_paths"].items():
                            disp_type = r_type.replace("_consolidated_raw", " (Consolidated Raw)").replace("_gui_transformed"," (GUI Transformed)").upper()
                            if isinstance(r_path_info, list):
                                scan_summary_metrics_display.success(f"{disp_type}: {len(r_path_info)} files generated.")
                                with scan_summary_metrics_display.expander("View individual file paths"):
                                    for pth_idx, pth in enumerate(r_path_info):
                                        if isinstance(pth, str) and os.path.exists(pth):
                                            st.caption(f"- {os.path.basename(pth)}")
                                        elif isinstance(pth, str):
                                            st.caption(f"- {pth}")
                                        else:
                                            st.caption(f"- Invalid path entry {pth_idx+1}")
                            elif isinstance(r_path_info, str) and os.path.exists(r_path_info):
                                scan_summary_metrics_display.success(f"{disp_type} Report: {os.path.basename(r_path_info)}")
                                scan_summary_metrics_display.caption(f"Path: {r_path_info}")
                            elif isinstance(r_path_info, str):
                                scan_summary_metrics_display.info(f"{disp_type}: {r_path_info}")

                with scan_tabs_ui[2]:
                    scan_results_display_area.empty()
                    st.subheader("Collected Data by Target (View)")
                    if not st.session_state.last_scan_results:
                        scan_results_display_area.warning("No scan results to display.")
                    else:
                        for target_name, target_data in st.session_state.last_scan_results.items():
                            with scan_results_display_area.expander(f"Target: {target_name}", expanded=False):
                                if target_data.get("errors"):
                                    st.error("Errors for this target:")
                                    for err_item in target_data["errors"]: st.markdown(f"- {str(err_item)}")

                                if target_data.get("wmi_data"):
                                    st.markdown("##### WMI Data")
                                    wmi_summary_list = []
                                    for w_class, w_details in target_data["wmi_data"].items():
                                        wmi_summary_list.append({
                                            "WMI Class": w_class, "Status": w_details.get("status"),
                                            "Items Found": w_details.get("count"),
                                            "View Data": "Expand below" if w_details.get("data") else "No data/Error"
                                        })
                                    if wmi_summary_list: st.dataframe(pd.DataFrame(wmi_summary_list), use_container_width=True)
                                    if st.checkbox(f"Show Raw WMI JSON for {target_name}", key=f"show_wmi_json_{target_name}_{uuid.uuid4().hex[:4]}"):
                                        st.json(target_data["wmi_data"])

                                if target_data.get("registry_data"):
                                    st.markdown("##### Registry Data")
                                    reg_summary_list = []
                                    for r_path, r_details in target_data["registry_data"].items():
                                         reg_summary_list.append({
                                            "Registry Path": r_path, "Status": r_details.get("status"),
                                            "Values Found": r_details.get("count"),
                                            "View Values": "Expand below" if r_details.get("values") and not (isinstance(r_details["values"], dict) and "Error" in r_details["values"]) else "No values/Error"
                                        })
                                    if reg_summary_list: st.dataframe(pd.DataFrame(reg_summary_list), use_container_width=True)
                                    if st.checkbox(f"Show Raw Registry JSON for {target_name}", key=f"show_reg_json_{target_name}_{uuid.uuid4().hex[:4]}"):
                                        st.json(target_data["registry_data"])
            else:
                scan_progress_ui_area.error("Failed to start scan. Check logs for details.")
                ui_update_callback_func("Failed to start scan.", "error")
            st.session_state.scan_running = False
            st.session_state.last_scan_results_displayed_once = True
            st.rerun()

    if st.session_state.current_page == "scanner" and not st.session_state.scan_running and not st.session_state.last_scan_results_displayed_once:
        st.header("Welcome to Windows System Scanner Pro")
        st.write("Configure scan options, then click 'Run Scan'. Results appear in the 'Results' tab.")
        if st.session_state.scan_remote_machines and st.session_state.active_target_list:
            with st.expander("Configured Targets", expanded=True):
                st.write(f"Source: {st.session_state.active_target_source}, Targets: {len(st.session_state.active_target_list)}")
                st.code("\n".join(st.session_state.active_target_list))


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

    captions = {"scanner": "📊 Configure & run scans", "monitoring": "🔍 Real-time monitoring", "scan_history": "📜 View past results", "anomaly_detection": "🔍 Detect anomalies",
                "search_results": "📄 Search data", "visualizations": "📈 Visualize data", "database": "🗄️ Manage data"}
    st.caption(captions.get(st.session_state.current_page, ""))
    st.markdown("---")

    wmi_options_for_sidebar = WMI_OPTIONS if isinstance(WMI_OPTIONS, dict) else {}
    reg_options_for_sidebar = REG_OPTIONS if isinstance(REG_OPTIONS, dict) else {}

    with st.sidebar:
        st.header("Scan Configuration")
        st.subheader("Target Selection")
        st.session_state.scan_local_machine = st.checkbox("Scan Local Machine", value=st.session_state.scan_local_machine, key="cb_local_main")
        st.session_state.scan_remote_machines = st.checkbox("Scan Remote Machines", value=st.session_state.scan_remote_machines, key="cb_remote_main")

        if st.session_state.scan_remote_machines:
            st.subheader("Remote Authentication")
            st.session_state.using_credentials = st.checkbox("Use Credentials", value=st.session_state.using_credentials, key="cb_auth_main")
            if st.session_state.using_credentials:
                st.text_input("Domain (opt):", value=st.session_state.get("ti_domain_main", ""), key="ti_domain_main")
                st.text_input("Username:", value=st.session_state.get("ti_user_main", ""), key="ti_user_main")
                st.text_input("Password:", type="password", key="ti_pass_main")

                if st.button("Save Credentials", key="btn_save_cred_main"):
                    current_username = st.session_state.get("ti_user_main", "")
                    current_password = st.session_state.get("ti_pass_main", "")
                    current_domain = st.session_state.get("ti_domain_main", "")

                    if current_username and current_password:
                        if credential_manager:
                            credential_manager.set_credentials(
                                username=current_username,
                                password=current_password,
                                domain=current_domain or None
                            )
                            st.success("Credentials saved to manager.")
                        else:
                            st.error("Credential manager not available.")
                    else:
                        st.error("Username & Password required to save.")

                if credential_manager and credential_manager.has_credentials() and st.button("Clear Credentials", key="btn_clear_cred_main"):
                    credential_manager.clear_credentials()
                    st.session_state.ti_domain_main = ""
                    st.session_state.ti_user_main = ""
                    st.session_state.ti_pass_main = ""
                    st.session_state.using_credentials = False
                    st.info("Credentials cleared from manager and input fields.")
                    st.rerun()

                if credential_manager and credential_manager.has_credentials():
                    creds = credential_manager.get_credentials()
                    display_user = f"{creds.get('domain', '')}\\{creds.get('username', '')}" if creds.get('domain') else creds.get('username', '')
                    st.success(f"Manager has: {display_user}")
                elif st.session_state.using_credentials:
                    st.warning("Credentials not saved to manager. Fill and click 'Save Credentials' or ensure fields are filled when 'Run Scan' is clicked.")

            target_src_idx = ("Text File", "Domain", "Active Directory").index(st.session_state.target_source_type)
            st.session_state.target_source_type = st.radio("Target Source:", ("Text File", "Domain", "Active Directory"), index=target_src_idx, key="rad_target_src_main")
            if st.session_state.target_source_type == "Text File":
                up_file = st.file_uploader("Upload .txt file", type=["txt"], key="fu_targets_main")
                if up_file:
                    try:
                        st.session_state.active_target_list = parse_target_file(up_file) if parse_target_file else []
                        st.session_state.active_target_source = "file"
                        st.session_state.last_parse_success_count = len(st.session_state.active_target_list)
                        st.session_state.last_parse_error_message = None
                        if not st.session_state.active_target_list: st.warning(f"{up_file.name} empty/invalid.")
                        else: st.success(f"{st.session_state.last_parse_success_count} targets loaded.")
                    except Exception as e_file: st.session_state.last_parse_error_message = str(e_file); st.error(str(e_file))
                elif st.session_state.last_parse_error_message: st.error(st.session_state.last_parse_error_message)
            elif st.session_state.target_source_type == "Domain": st.session_state.domain_name_input = st.text_input("Domain Name:", value=st.session_state.domain_name_input, key="ti_domain_src_main")
            elif st.session_state.target_source_type == "Active Directory": st.session_state.ad_path_input = st.text_input("AD Path (opt):", value=st.session_state.ad_path_input, key="ti_ad_src_main")

        st.subheader("WMI Options")
        wmi_cols = st.columns(2)
        if wmi_options_for_sidebar:
            if wmi_cols[0].button("All", key="btn_wmi_all_main"): st.session_state.selected_wmi_options = {k:True for k in wmi_options_for_sidebar}; st.rerun()
            if wmi_cols[1].button("None", key="btn_wmi_none_main"): st.session_state.selected_wmi_options = {k:False for k in wmi_options_for_sidebar}; st.rerun()
            st.caption(f"{sum(1 for v in st.session_state.selected_wmi_options.values() if v)}/{len(wmi_options_for_sidebar)} selected")
            with st.expander("WMI Details", expanded=False):
                for k, opt in wmi_options_for_sidebar.items():
                    if isinstance(opt, dict):
                        st.session_state.selected_wmi_options[k] = st.checkbox(opt.get('description',"Unknown WMI Option"), value=st.session_state.selected_wmi_options.get(k, opt.get('default_enabled', False)), key=f"cb_wmi_main_{k}", help=f"Class: {opt.get('wmi_class')}")
        else:
            st.caption("WMI options not loaded from config.")

        st.subheader("Registry Options")
        reg_cols = st.columns(2)
        if reg_options_for_sidebar:
            if reg_cols[0].button("All", key="btn_reg_all_main"): st.session_state.selected_registry_options = {k:True for k in reg_options_for_sidebar}; st.rerun()
            if reg_cols[1].button("None", key="btn_reg_none_main"): st.session_state.selected_registry_options = {k:False for k in reg_options_for_sidebar}; st.rerun()
            st.caption(f"{sum(1 for v in st.session_state.selected_registry_options.values() if v)}/{len(reg_options_for_sidebar)} selected")
            with st.expander("Registry Details", expanded=False):
                for k, opt in reg_options_for_sidebar.items():
                    if isinstance(opt, dict):
                        st.session_state.selected_registry_options[k] = st.checkbox(opt.get('description', "Unknown Registry Option"), value=st.session_state.selected_registry_options.get(k, opt.get('default_enabled', False)), key=f"cb_reg_main_{k}", help=f"Path: {opt.get('base_key_str','HKLM')}\\{opt.get('reg_path')}")
        else:
            st.caption("Registry options not loaded from config.")


        st.subheader("Output Options")
        export_list = ["JSON", "Markdown", "XML", "HTML", "CSV", "Excel"]
        st.session_state.export_format_selection = st.selectbox("Export Format:", export_list, index=export_list.index(st.session_state.export_format_selection), key="sel_export_main")
        st.session_state.output_filename_base_input = st.text_input("Output Filename Base:", value=st.session_state.output_filename_base_input, key="ti_fname_base_main")

    page_map = {
        "scanner": display_scanner_page, "monitoring": monitoring_page, "scan_history": scan_history_page,
        "anomaly_detection": anomaly_detection_page, "search_results": search_results_page,
        "visualizations": visualization_page, "database": database_page
    }
    page_function = page_map.get(st.session_state.current_page)
    if page_function:
        try:
            page_function()
        except NameError as e_page_name:
            logger.error(f"Failed to execute page '{st.session_state.current_page}': {e_page_name}", exc_info=True)
            st.error(f"Error loading page: {st.session_state.current_page.replace('_',' ').title()}. The page module might have failed to import. Check logs.")
    else:
        st.session_state.current_page = "scanner"
        display_scanner_page()
        st.error("Invalid page selected, defaulting to Scanner page.")

    with st.expander("About Windows System Scanner Pro", expanded=False):
        st.write("Comprehensive tool for Windows system configuration scanning and analysis.")
    st.markdown("---"); st.caption(f"Windows System Scanner Pro - © {datetime.now().year}")

if __name__ == "__main__":
    try:
        main()
    except NameError as e_name:
        logger.critical(f"A NameError occurred during main() execution: {e_name}. This often means a class or function was not imported or defined correctly, possibly due to an earlier import error for its module (e.g., src.core_logic.scan_history, or even ScanOrchestrationService if its import failed). Check logs for 'CRITICAL IMPORT ERROR' or other import failures.", exc_info=True)
        try:
            st.error(f"Critical NameError: {e_name}. A core component might be missing or failed to load. Check application logs for details, especially for 'CRITICAL IMPORT ERROR' or module import failures.")
        except Exception as e_streamlit_fail:
            print(f"CRITICAL NameError (cannot display in Streamlit - {e_streamlit_fail}): {e_name}")
    except Exception as e_main_global:
        logger.critical(f"Unhandled application error in main: {e_main_global}", exc_info=True)
        try:
            st.error(f"Critical application error: {e_main_global}. Check application logs for detailed trace.")
        except Exception as e_streamlit_fail_global:
             print(f"CRITICAL Global Error (cannot display in Streamlit - {e_streamlit_fail_global}): {e_main_global}")