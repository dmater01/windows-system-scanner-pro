"""
Scan Orchestration Module for Windows System Scanner Pro

This module provides the orchestration for executing system scans, handling
target selection, credential management, and scan option configuration.
"""

import logging
import time
import os
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable, Union
import sys # For platform check
import json # For robust JSON dumping


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# --- Initial System Path and Config Import Logging ---
logger_sys_path = logging.getLogger("windows_scanner_system_check")
if not logger_sys_path.handlers:
    _ch_sys = logging.StreamHandler(sys.stdout)
    _ch_sys.setLevel(logging.INFO)
    _formatter_sys = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    _ch_sys.setFormatter(_formatter_sys)
    logger_sys_path.addHandler(_ch_sys)
    logger_sys_path.propagate = False

logger_sys_path.info(f"Python Executable: {sys.executable}")
logger_sys_path.info(f"sys.path: {sys.path}")
logger_sys_path.info(f"Current Working Directory: {os.getcwd()}")
logger_sys_path.info(f"Absolute path of this file (scan_orchestrator.py): {os.path.abspath(__file__)}")

# --- Configuration Import ---
WMI_OPTIONS_FROM_CONFIG = {}
REG_OPTIONS_FROM_CONFIG = {}
DEFAULT_SCAN_CONFIG_FROM_CONFIG = {"output_dir": "output_files_placeholder_orchestrator", "delay_between_targets_seconds": 0}
USING_FALLBACK_CONFIG_OPTIONS = True

try:
    import src.config as cfg_module
    logger_sys_path.info(f"Attempted to import src.config. Module object: {cfg_module}")

    if hasattr(cfg_module, '__file__'):
        logger_sys_path.info(f"Successfully located src.config module at: {cfg_module.__file__}")
    else:
        logger_sys_path.warning("src.config module was imported, but has no __file__ attribute (might be a namespace package or unusual setup).")

    if hasattr(cfg_module, 'WMI_OPTIONS') and isinstance(cfg_module.WMI_OPTIONS, dict):
        WMI_OPTIONS_FROM_CONFIG = cfg_module.WMI_OPTIONS
        logger_sys_path.info(f"Successfully imported WMI_OPTIONS from src.config (Keys: {list(WMI_OPTIONS_FROM_CONFIG.keys())[:5]}...).")
    else:
        logger_sys_path.error("WMI_OPTIONS not found in src.config or is not a dictionary.")

    if hasattr(cfg_module, 'REG_OPTIONS') and isinstance(cfg_module.REG_OPTIONS, dict):
        REG_OPTIONS_FROM_CONFIG = cfg_module.REG_OPTIONS
        logger_sys_path.info(f"Successfully imported REG_OPTIONS from src.config (Keys: {list(REG_OPTIONS_FROM_CONFIG.keys())[:5]}...).")
    else:
        logger_sys_path.error("REG_OPTIONS not found in src.config or is not a dictionary.")

    if hasattr(cfg_module, 'DEFAULT_SCAN_CONFIG') and isinstance(cfg_module.DEFAULT_SCAN_CONFIG, dict):
        DEFAULT_SCAN_CONFIG_FROM_CONFIG = cfg_module.DEFAULT_SCAN_CONFIG
        if "delay_between_targets_seconds" not in DEFAULT_SCAN_CONFIG_FROM_CONFIG:
            DEFAULT_SCAN_CONFIG_FROM_CONFIG["delay_between_targets_seconds"] = 0
        logger_sys_path.info(f"Successfully imported DEFAULT_SCAN_CONFIG from src.config.")
    else:
        logger_sys_path.error("DEFAULT_SCAN_CONFIG not found in src.config or is not a dictionary.")

    if WMI_OPTIONS_FROM_CONFIG and REG_OPTIONS_FROM_CONFIG:
        USING_FALLBACK_CONFIG_OPTIONS = False
        logger_sys_path.info("ScanOrchestrator confirmed using WMI/REG_OPTIONS imported from src.config.")
    else:
        logger_sys_path.critical("CRITICAL IMPORT ERROR: ScanOrchestrator FAILED to load WMI_OPTIONS or REG_OPTIONS from src.config. Will use EMPTY placeholders. Scan functionality will be SEVERELY impaired.")
        WMI_OPTIONS_FROM_CONFIG = {}
        REG_OPTIONS_FROM_CONFIG = {}

except ImportError as e_cfg_import:
    logger_sys_path.critical(f"CRITICAL IMPORT ERROR: Failed to import 'src.config' module: {e_cfg_import}. ScanOrchestrator will use EMPTY WMI/REG_OPTIONS. Ensure 'src/config.py' exists and is importable from project root.", exc_info=True)
    WMI_OPTIONS_FROM_CONFIG = {}
    REG_OPTIONS_FROM_CONFIG = {}
except Exception as e_cfg_general:
    logger_sys_path.critical(f"CRITICAL UNEXPECTED ERROR during src.config import: {e_cfg_general}. ScanOrchestrator will use EMPTY WMI/REG_OPTIONS.", exc_info=True)
    WMI_OPTIONS_FROM_CONFIG = {}
    REG_OPTIONS_FROM_CONFIG = {}


# Main application logger
logger = logging.getLogger("windows_scanner")

# --- Module Imports ---
credential_manager_imported = False
ReportGenerationService_imported = False
ScanHistoryManager_imported = False
DatabaseService_imported = False

class PlaceholderCM_Orch:
    def get_credential_tuple(self): return ("", "", None)
    def has_credentials(self): return False
    def get_credentials(self): return {}
    def set_credentials(self, u,p,d=None): pass
credential_manager = PlaceholderCM_Orch()

class PlaceholderRGS_Orch:
    @staticmethod
    def generate_consolidated_report(*args, **kwargs): logger.error("PlaceholderRGS_Orch: generate_consolidated_report called."); return None
ReportGenerationService = PlaceholderRGS_Orch

class PlaceholderSHM_Orch:
    def record_scan(self, *args, **kwargs): logger.error("PlaceholderSHM_Orch: record_scan called."); return None
    def get_scan_details(self, scan_id): return None
    def get_scan_history(self, limit=10): return []
ScanHistoryManager = PlaceholderSHM_Orch

class PlaceholderDBS_Orch:
    def store_scan_results(self, *args, **kwargs): logger.error("PlaceholderDBS_Orch: store_scan_results called."); return None
    def add_scan_session(self, *args, **kwargs): logger.error("PlaceholderDBS_Orch: add_scan_session called (should ideally use store_scan_results)."); return None
    def add_computer_data(self, *args, **kwargs): logger.error("PlaceholderDBS_Orch: add_computer_data called."); return None
    def get_scan_session(self, *args, **kwargs): logger.error("PlaceholderDBS_Orch: get_scan_session called."); return None
DatabaseService = PlaceholderDBS_Orch # type: ignore


try:
    from .credentials import credential_manager as cm_actual
    credential_manager = cm_actual # type: ignore
    credential_manager_imported = True
    logger.info("Successfully imported credential_manager from core_logic.")
except ImportError: logger.error("Failed to import credential_manager from core_logic. Using placeholder.", exc_info=True)

try:
    from .reporting import ReportGenerationService as rgs_actual
    ReportGenerationService = rgs_actual # type: ignore
    ReportGenerationService_imported = True
    logger.info("Successfully imported ReportGenerationService from core_logic.")
except ImportError: logger.error("Failed to import ReportGenerationService from core_logic. Using placeholder.", exc_info=True)

try:
    from .scan_history import ScanHistoryManager as shm_actual
    ScanHistoryManager = shm_actual # type: ignore
    ScanHistoryManager_imported = True
    logger.info("Successfully imported ScanHistoryManager from core_logic.")
except ImportError: logger.error("Failed to import ScanHistoryManager from core_logic. Using placeholder.", exc_info=True)

try:
    from .database import DatabaseService as dbs_actual, ScanSession as DbScanSession_actual, ComputerData as DbComputerData_actual
    DatabaseService = dbs_actual # type: ignore
    DbScanSession = DbScanSession_actual # type: ignore
    DbComputerData = DbComputerData_actual # type: ignore
    DatabaseService_imported = True
    logger.info("Successfully imported DatabaseService, DbScanSession, DbComputerData from core_logic.")
except ImportError:
    logger.error("Failed to import DatabaseService or DB models from core_logic. Using placeholder.", exc_info=True)
    if 'DbScanSession' not in globals():
        class DbScanSession: # type: ignore
            pass
    if 'DbComputerData' not in globals():
        class DbComputerData: # type: ignore
            pass


# --- COM and WMI/Registry specific imports ---
WIN_APIS_AVAILABLE = False
pythoncom = None
win32com_client = None
winreg = None

if sys.platform == "win32":
    try:
        import pythoncom as pc
        import win32com.client as w32c
        import winreg as wr
        pythoncom = pc
        win32com_client = w32c
        winreg = wr
        WIN_APIS_AVAILABLE = True
        logger.info("Successfully imported pythoncom, win32com.client, and winreg for Windows operations.")
    except ImportError as e_win_import:
        WIN_APIS_AVAILABLE = False
        logger.error(f"Failed to import Windows-specific COM/registry modules (pythoncom, pywin32, winreg): {e_win_import}. Live WMI/Registry scanning will be disabled. SIMULATED DATA WILL BE USED FOR REMOTE SCANS.", exc_info=True)
        if "pywintypes" in str(e_win_import) or "DLL load failed" in str(e_win_import):
            logger.error("This often means the PyWin32 extensions are not installed correctly or are missing. Try: pip install pywin32")
        elif "winreg" in str(e_win_import):
             logger.error("The 'winreg' module (standard library) could not be imported. This is highly unusual on Windows.")

else:
    WIN_APIS_AVAILABLE = False
    logger.warning(f"Non-Windows platform ('{sys.platform}') detected. Live WMI/Registry scanning will be disabled. SIMULATED DATA WILL BE USED FOR REMOTE SCANS.")
    # Define dummy/placeholder objects for non-Windows environments if needed by type hints or structure
    if 'pythoncom' not in sys.modules:
        pythoncom = type('module', (), {'com_error': type('com_error', (Exception,), {}), 'CoInitialize': lambda: None, 'CoUninitialize': lambda: None})() # type: ignore
    if 'win32com' not in sys.modules or not hasattr(sys.modules['win32com'], 'client'):
        class DummySWbemLocator:
            def ConnectServer(self, *args, **kwargs):
                logger.warning("DummySWbemLocator.ConnectServer called on non-Windows. Returning simulated connection.")
                return None
        win32com_client = type('module', (), {'Dispatch': DummySWbemLocator})() # type: ignore
    if 'winreg' not in sys.modules:
        class DummyWinreg:
            HKEY_LOCAL_MACHINE = 0x80000002 # Placeholder value
            HKEY_CURRENT_USER = 0x80000001 # Placeholder value
            KEY_READ = 0x20019 # Placeholder value
            KEY_WOW64_64KEY = 0x0100 # Placeholder value
            def OpenKeyEx(self, *args, **kwargs): raise OSError("winreg.OpenKeyEx not available on this platform")
            def QueryValueEx(self, *args, **kwargs): raise OSError("winreg.QueryValueEx not available on this platform")
            def CloseKey(self, *args, **kwargs): pass
            def EnumKey(self, *args, **kwargs): raise OSError("winreg.EnumKey not available on this platform")
            def EnumValue(self, *args, **kwargs): raise OSError("winreg.EnumValue not available on this platform")
        winreg = DummyWinreg() # type: ignore


# --- Constants ---
SIMULATE_REMOTE_WMI_IF_NO_WIN_APIS = True
FORCE_SIMULATE_ALL_WMI = False
FORCE_SIMULATE_ALL_REGISTRY = False

# --- BEGIN Transformation functions (adapted from app_gui.py) ---
def _transform_single_target_results_to_detailed_format(target_name: str, descriptive_keyed_data: dict) -> dict:
    """Transforms a single target's results (keyed by descriptive name) to the detailed format for reporting."""
    logger.debug(f"Orchestrator Transform: Starting transformation for target '{target_name}'.")
    final_detailed_results_for_target = {
        "target": target_name,
        "timestamp": descriptive_keyed_data.get("timestamp", datetime.now().isoformat()),
        "wmi_data": {},
        "registry_data": {},
        "errors": descriptive_keyed_data.get("errors", [])
    }

    if "wmi_data" in descriptive_keyed_data and isinstance(descriptive_keyed_data["wmi_data"], dict):
        for option_key, wmi_item_from_orchestrator in descriptive_keyed_data["wmi_data"].items():
            option_details = WMI_OPTIONS_FROM_CONFIG.get(option_key)
            if option_details:
                wmi_class_name = option_details.get("wmi_class", f"Unknown_WMI_Class_for_key_{option_key}")
                collected_data = wmi_item_from_orchestrator.get("data", [])
                final_detailed_results_for_target["wmi_data"][wmi_class_name] = {
                    "status": wmi_item_from_orchestrator.get("status", "unknown"),
                    "count": wmi_item_from_orchestrator.get("count", len(collected_data) if isinstance(collected_data, list) else 0),
                    "data": collected_data,
                    "error": wmi_item_from_orchestrator.get("error")
                }
            else:
                logger.warning(f"Orchestrator Transform: Unrecognized WMI key '{option_key}' for target '{target_name}'. Storing as unmapped.")
                final_detailed_results_for_target["wmi_data"][f"unmapped_wmi_{option_key}"] = wmi_item_from_orchestrator

    if "registry_data" in descriptive_keyed_data and isinstance(descriptive_keyed_data["registry_data"], dict):
        for option_key, reg_item_from_orchestrator in descriptive_keyed_data["registry_data"].items():
            option_details = REG_OPTIONS_FROM_CONFIG.get(option_key)
            if option_details:
                reg_path = option_details.get("reg_path", f"Unknown_Reg_Path_for_key_{option_key}")
                base_key = option_details.get("base_key_str", "HKLM")
                full_reg_path = f"{base_key}\\{reg_path}" if base_key and reg_path else (base_key or reg_path or f"Unknown_Reg_Path_for_key_{option_key}")

                actual_values = reg_item_from_orchestrator.get("values", {})
                status_from_orchestrator = reg_item_from_orchestrator.get("status", "unknown")
                is_error_dict = isinstance(actual_values, dict) and "Error" in actual_values

                final_detailed_results_for_target["registry_data"][full_reg_path] = {
                    "status": status_from_orchestrator,
                    "count": len(actual_values) if isinstance(actual_values, dict) and not is_error_dict else 0,
                    "values": actual_values,
                    "error": reg_item_from_orchestrator.get("error")
                }
            else:
                logger.warning(f"Orchestrator Transform: Unrecognized Registry key '{option_key}' for target '{target_name}'. Storing as unmapped.")
                final_detailed_results_for_target["registry_data"][f"unmapped_reg_{option_key}"] = reg_item_from_orchestrator

    logger.debug(f"Orchestrator Transform: Finished transformation for target '{target_name}'.")
    return {target_name: final_detailed_results_for_target}
# --- END Transformation functions ---


class WMIConnectionWrapper:
    """Manages WMI connection for a single target system."""
    def __init__(self, target_system: str, cred_manager: Any, config_wmi_options: Dict, force_simulate: bool = False):
        self.target_system = target_system
        self.credentials_manager = cred_manager
        self.wmi_service = None # This will be for root\cimv2
        self.connection_error = None
        self.is_local = target_system.lower() in ["localhost", "127.0.0.1", os.environ.get('COMPUTERNAME', '').lower()]
        self.config_wmi_options = config_wmi_options
        self.force_simulate_this_target = force_simulate
        self.com_initialized = False

        self.raw_username: Optional[str] = None
        self.password: Optional[str] = None
        self.domain: Optional[str] = None
        self.username: Optional[str] = None

        if not self.is_local and self.credentials_manager and self.credentials_manager.has_credentials():
            creds_tuple = self.credentials_manager.get_credential_tuple()
            self.raw_username = creds_tuple[0]
            self.password = creds_tuple[1]
            if self.raw_username:
                if '\\' in self.raw_username:
                    self.domain, self.username = self.raw_username.split('\\', 1)
                elif '@' in self.raw_username:
                    parts = self.raw_username.split('@', 1)
                    self.username = parts[0]
                    self.domain = parts[1]
                else:
                    self.domain = creds_tuple[2]
                    self.username = self.raw_username
            else:
                self.username = ""
                self.domain = creds_tuple[2]
            logger.debug(f"WMIWrapper Init: Target={target_system}, RawUser='{self.raw_username}', ParsedUser='{self.username}', ParsedDomain='{self.domain}', HasPassword={'Yes' if self.password else 'No'}")

        if WIN_APIS_AVAILABLE and pythoncom:
            try:
                pythoncom.CoInitialize()
                self.com_initialized = True
                logger.debug(f"COM Initialized for WMIConnectionWrapper of {self.target_system}.")
            except Exception as e_coinit:
                self.connection_error = f"COM CoInitialize failed for {self.target_system}: {e_coinit}"
                logger.error(self.connection_error, exc_info=True)
                return # Cannot proceed if COM cannot be initialized

        self._connect_wmi_namespace() # Connects to root\cimv2 by default

    def _connect_wmi_namespace(self, namespace_to_connect: str = r"root\cimv2", service_attr_name: str = "wmi_service", error_attr_name: str = "connection_error"):
        """Helper to connect to a specific WMI namespace."""
        if not WIN_APIS_AVAILABLE or not self.com_initialized:
            setattr(self, error_attr_name, "WMI/COM components not available or COM not initialized.")
            logger.warning(f"{getattr(self, error_attr_name)} Cannot connect to {self.target_system} namespace {namespace_to_connect}.")
            return

        logger.debug(f"Attempting WMI connection to {self.target_system} (namespace: {namespace_to_connect}).")
        current_user_for_connection = self.username
        current_password_for_connection = self.password
        current_authority = f"ntlmdomain:{self.domain}" if self.domain and '\\' not in self.raw_username else None # NTLM only if domain specified and not UPN-like

        # If UPN-style (user@domain), username for ConnectServer is the full UPN, password, and authority is None
        if self.raw_username and '@' in self.raw_username:
            current_user_for_connection = self.raw_username
            current_authority = None # Authority is not used for UPNs
            logger.debug(f"Using UPN style for ConnectServer: User='{current_user_for_connection}'")
        elif self.domain and self.username: # DOMAIN\user style
             current_user_for_connection = self.username # Just the username part
             logger.debug(f"Using NTLM style for ConnectServer: User='{current_user_for_connection}', Authority='{current_authority}'")
        # else: local or implicit remote connection

        try:
            if win32com_client:
                locator = win32com_client.Dispatch("WbemScripting.SWbemLocator")
                service = None
                if self.is_local:
                    service = locator.ConnectServer(self.target_system, namespace_to_connect)
                elif current_user_for_connection and current_password_for_connection:
                    service = locator.ConnectServer(
                        self.target_system, namespace_to_connect,
                        current_user_for_connection, current_password_for_connection,
                        None, current_authority, 0, None
                    )
                else: # Remote, no explicit credentials
                    service = locator.ConnectServer(self.target_system, namespace_to_connect)

                setattr(self, service_attr_name, service)
                logger.info(f"Successfully connected to WMI service on {self.target_system} (namespace: {namespace_to_connect}).")
            else:
                raise ImportError("win32com.client not available.")
        except pythoncom.com_error as e: # type: ignore
            err_hresult = getattr(e, 'hresult', 'N/A')
            excepinfo = getattr(e, 'excepinfo', None)
            err_source = excepinfo[1] if excepinfo and len(excepinfo) > 1 else 'N/A'
            err_desc = excepinfo[2] if excepinfo and len(excepinfo) > 2 else str(e)
            err_msg_detail = err_desc
            if err_hresult == -2147024891: err_msg_detail = "Access is denied."
            elif err_hresult == -2147023174: err_msg_detail = "The RPC server is unavailable."
            setattr(self, error_attr_name, f"WMI Connection COM Error to {namespace_to_connect}: HRESULT: {hex(err_hresult) if isinstance(err_hresult, int) else err_hresult}, Source: {err_source}, Detail: {err_msg_detail}")
            logger.error(f"{getattr(self, error_attr_name)} for {self.target_system}", exc_info=True)
        except Exception as e:
            setattr(self, error_attr_name, f"Unexpected error during WMI connection to {namespace_to_connect}: {str(e)}")
            logger.error(getattr(self, error_attr_name), exc_info=True)

    def query_wmi_class(self, wmi_class_name: str, properties: Optional[List[str]] = None) -> Dict[str, Any]:
        r"""Queries a WMI class (from root\cimv2) and returns collected data or error information."""
        # Simulation logic
        should_simulate = FORCE_SIMULATE_ALL_WMI or self.force_simulate_this_target
        if not self.is_local and SIMULATE_REMOTE_WMI_IF_NO_WIN_APIS and not WIN_APIS_AVAILABLE:
            should_simulate = True
        if self.connection_error and not self.is_local: # Check main cimv2 connection error
             should_simulate = True
             logger.warning(f"WMI (cimv2) Connection Error previously occurred for {self.target_system} ('{self.connection_error}'), will simulate WMI class {wmi_class_name}.")

        if should_simulate:
            logger.warning(f"WMI Query: Simulating for {wmi_class_name} on {self.target_system}.")
            sim_data = {}
            if wmi_class_name == "Win32_ComputerSystem": sim_data = {"Name": self.target_system, "Manufacturer": "SimuCorp", "Model": "VirtualSystem"}
            elif wmi_class_name == "Win32_OperatingSystem": sim_data = {"Caption": f"Simulated OS for {self.target_system}", "Version": "10.0.SIMULATED", "OSArchitecture": "64-bit (Simulated)"}
            else: sim_data = {f"SimulatedProperty": f"SimulatedValue for {wmi_class_name}"}
            return {"status": "collected", "count": 1, "data": [sim_data]}

        if not self.wmi_service:
            logger.error(f"WMI service (root\\cimv2) not connected for {self.target_system}. Cannot query {wmi_class_name}. Connection Error: {self.connection_error}")
            return {"status": "error_connection", "count": 0, "error": self.connection_error or "WMI service (root\\cimv2) not available."}

        logger.debug(f"Querying WMI class '{wmi_class_name}' on {self.target_system}")
        collected_data = []
        try:
            prop_selector = ", ".join(properties) if properties else "*"
            query_string = f"SELECT {prop_selector} FROM {wmi_class_name}"
            logger.debug(f"Executing WMI query: {query_string}")

            wmi_objects = self.wmi_service.ExecQuery(query_string, "WQL", 32 | 16) # wbemFlagReturnImmediately | wbemFlagForwardOnly

            item_count = 0
            start_time = time.time()
            timeout_seconds = 120  # 120-second timeout for the whole query

            try:
                for item_obj in wmi_objects:
                    if time.time() - start_time > timeout_seconds:
                        logger.warning(f"WMI query for {wmi_class_name} on {self.target_system} timed out after {timeout_seconds} seconds.")
                        # The loop will be broken by the outer exception handler
                        raise StopIteration("WMI query timeout")

                    item_count += 1
                    obj_data = {}
                    
                    try:
                        if hasattr(item_obj, 'Properties_'):
                            prop_set = item_obj.Properties_
                            for prop in prop_set:
                                prop_name = prop.Name
                                try:
                                    prop_value = prop.Value
                                    if hasattr(prop_value, 'SystemTime') or type(prop_value).__name__ == ' OD': 
                                        try:
                                            dt_str = f"{prop_value.Year}-{prop_value.Month:02d}-{prop_value.Day:02d}T{prop_value.Hours:02d}:{prop_value.Minutes:02d}:{prop_value.Seconds:02d}"
                                            obj_data[prop_name] = dt_str
                                        except Exception:
                                            obj_data[prop_name] = str(prop_value) 
                                    elif isinstance(prop_value, (list, tuple)) and len(prop_value) > 0 and hasattr(prop_value[0], 'SystemTime'):
                                        obj_data[prop_name] = [str(pv_item) for pv_item in prop_value]
                                    elif prop_value is None:
                                        obj_data[prop_name] = None 
                                    else:
                                        obj_data[prop_name] = prop_value
                                except pythoncom.com_error as e_prop: # type: ignore
                                    obj_data[prop_name] = f"Error accessing property: {e_prop.args[0]}"
                                except Exception as e_prop_generic:
                                    # **FIX IS HERE**
                                    logger.warning(f"      Generic error accessing property '{prop_name}' for {wmi_class_name}: {e_prop_generic}", exc_info=False)
                                    obj_data[prop_name] = f"Error accessing property (generic)"
                            collected_data.append(obj_data)
                        else: 
                            collected_data.append({"value": str(item_obj)}) 
                    except pythoncom.com_error as e_item_access: # type: ignore
                        logger.error(f"    COM error processing WMI item for {wmi_class_name}: {e_item_access}", exc_info=True)
                        collected_data.append({"error_processing_item": str(e_item_access)})
                        continue
            except (pythoncom.com_error, StopIteration) as e:
                if isinstance(e, StopIteration):
                    # This is our timeout
                    return {"status": "error_timeout", "count": 0, "error": f"WMI query for {wmi_class_name} timed out after {timeout_seconds} seconds.", "data": []}
                else:
                    if hasattr(e, 'hresult') and e.hresult == -2147217372: # WBEM_E_PROVIDER_NOT_CAPABLE
                        logger.warning(f"WMI provider for {wmi_class_name} is not capable of fulfilling the request. This is common for some classes like Win32_SecuritySetting.")
                        return {"status": "collected", "count": 0, "data": [], "warning": "Provider not capable"}
                    logger.error(f"Error iterating WMI results for {wmi_class_name}: {e}", exc_info=True)
                    return {"status": "error_iteration", "count": 0, "error": f"Error iterating WMI results for {wmi_class_name}: {e}", "data": []}
            
            logger.info(f"Successfully queried {wmi_class_name} on {self.target_system}, found {len(collected_data)} items.")
            return {"status": "collected", "count": len(collected_data), "data": collected_data}

        except pythoncom.com_error as e: # type: ignore
            err_hresult = getattr(e, 'hresult', 'N/A')
            err_source = getattr(e, 'excepinfo', [None,None,None,None,None,None])[1] if getattr(e, 'excepinfo', None) else 'N/A'
            err_desc = getattr(e, 'excepinfo', [None,None,None,None,None,None])[2] if getattr(e, 'excepinfo', None) else str(e)
            error_msg = f"WMI query COM Error for {wmi_class_name} on {self.target_system}: HRESULT: {hex(err_hresult) if isinstance(err_hresult, int) else err_hresult}, Source: {err_source}, Description: {err_desc}"
            logger.error(error_msg, exc_info=True)
            return {"status": "error_query", "count": 0, "error": error_msg, "data": []}
        except Exception as e:
            error_msg = f"Unexpected error querying WMI class {wmi_class_name} on {self.target_system}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {"status": "error_unexpected", "count": 0, "error": error_msg, "data": []}

    def close(self):
        self.wmi_service = None
        if self.com_initialized and WIN_APIS_AVAILABLE and pythoncom:
            try:
                pythoncom.CoUninitialize()
                self.com_initialized = False
                logger.debug(f"COM Uninitialized for WMIConnectionWrapper of {self.target_system}.")
            except Exception as e_couninit:
                 logger.error(f"Error during CoUninitialize for {self.target_system}: {e_couninit}", exc_info=True)
        logger.debug(f"WMIConnectionWrapper for {self.target_system} closed.")


class RegistryScanner:
    """Handles registry scanning operations for a target system."""
    def __init__(self, target_system: str, wmi_wrapper: Optional[WMIConnectionWrapper], config_reg_options: Dict, force_simulate: bool = False):
        self.target_system = target_system
        self.wmi_wrapper = wmi_wrapper
        self.is_local = target_system.lower() in ["localhost", "127.0.0.1", os.environ.get('COMPUTERNAME', '').lower()]
        self.config_reg_options = config_reg_options
        self.force_simulate_this_target = force_simulate

        if not WIN_APIS_AVAILABLE and not self.is_local:
            logger.warning(f"RegistryScanner: WinAPIs not available for remote target {self.target_system}. Registry scans will be simulated or fail.")

    def _get_simulated_registry_value(self, reg_path_info: Dict) -> Dict:
        key_name = reg_path_info.get("description", "Simulated Registry Key")
        return {
            "SimulatedValueName": f"Simulated Value for {key_name} on {self.target_system}"
        }

    def scan_registry_key(self, reg_path_info: Dict) -> Dict[str, Any]:
        base_key_str = reg_path_info.get("base_key_str", "HKEY_LOCAL_MACHINE")
        reg_path = reg_path_info.get("reg_path")
        value_name_to_query = reg_path_info.get("value_name")
        description = reg_path_info.get("description", reg_path)

        should_simulate = FORCE_SIMULATE_ALL_REGISTRY or self.force_simulate_this_target
        if not self.is_local and SIMULATE_REMOTE_WMI_IF_NO_WIN_APIS and not WIN_APIS_AVAILABLE:
            should_simulate = True
        
        # If main WMI connection had an error, likely StdRegProv will too, so simulate.
        if self.wmi_wrapper and self.wmi_wrapper.connection_error and not self.is_local:
             should_simulate = True
             logger.warning(f"Registry Scan: Main WMI (cimv2) Connection Error for {self.target_system} ('{self.wmi_wrapper.connection_error}'), will simulate registry key '{description}'.")

        if should_simulate:
            logger.warning(f"Registry Scan: Simulating for '{description}' on {self.target_system}.")
            return {"status": "collected", "count": 1, "values": self._get_simulated_registry_value(reg_path_info)}

        if not WIN_APIS_AVAILABLE and self.is_local: # Should not happen if local, winreg is standard
             err_msg = "Registry 'winreg' module not available on this platform (local scan)."
             logger.error(f"{err_msg} Cannot scan '{description}' on {self.target_system}.")
             return {"status": "error_platform", "count": 0, "error": err_msg}
        elif not WIN_APIS_AVAILABLE and not self.is_local: # For remote, we depend on WMI COM
             err_msg = "WMI/COM components for remote registry not available on this platform."
             logger.error(f"{err_msg} Cannot scan '{description}' on {self.target_system}.")
             return {"status": "error_platform_remote", "count": 0, "error": err_msg}


        if not reg_path:
            logger.error(f"Registry path not defined for option '{description}'. Skipping.")
            return {"status": "error_config", "count": 0, "error": "Registry path not defined in config."}

        logger.debug(f"Scanning registry: '{base_key_str}\\{reg_path}' for '{description}' on {self.target_system}")

        base_key_map_local = {
            "HKEY_CLASSES_ROOT": winreg.HKEY_CLASSES_ROOT, "HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER,
            "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE, "HKEY_USERS": winreg.HKEY_USERS,
            "HKEY_CURRENT_CONFIG": winreg.HKEY_CURRENT_CONFIG,
        }
        hkey_map_stdregprov = { # For remote WMI StdRegProv
            "HKEY_CLASSES_ROOT": 0x80000000, "HKEY_CURRENT_USER": 0x80000001,
            "HKEY_LOCAL_MACHINE": 0x80000002, "HKEY_USERS": 0x80000003,
            "HKEY_CURRENT_CONFIG": 0x80000005,
        }

        key_handle = None # For local
        std_reg_prov_conn = None # For remote
        com_initialized_for_stdregprov = False

        try:
            if self.is_local:
                base_key_val = base_key_map_local.get(base_key_str.upper())
                if base_key_val is None: raise ValueError(f"Invalid local base key: {base_key_str}")
                access_flags = winreg.KEY_READ | getattr(winreg, 'KEY_WOW64_64KEY', 0) # Prefer 64-bit view if available
                key_handle = winreg.OpenKeyEx(base_key_val, reg_path, 0, access_flags)
                logger.debug(f"  Successfully opened local key: {base_key_str}\\{reg_path}")
                
                values_data = {}
                if value_name_to_query:
                    try:
                        value, value_type = winreg.QueryValueEx(key_handle, value_name_to_query)
                        values_data[value_name_to_query] = value
                        logger.debug(f"    Read value '{value_name_to_query}': {str(value)[:100]}")
                    except FileNotFoundError:
                        logger.warning(f"    Registry value '{value_name_to_query}' not found in '{base_key_str}\\{reg_path}'.")
                        values_data[value_name_to_query] = {"Error": "Value not found"}
                    except Exception as e_qv: 
                        logger.error(f"    Error reading specific value '{value_name_to_query}' from '{base_key_str}\\{reg_path}': {e_qv}", exc_info=True)
                        values_data[value_name_to_query] = {"Error": str(e_qv)}

                else:
                    i = 0
                    while True:
                        try:
                            name, value, value_type = winreg.EnumValue(key_handle, i)
                            if isinstance(value, bytes): value = value.hex() # Handle bytes
                            elif not isinstance(value, (str, int, float, bool, type(None), list)): value = str(value)
                            values_data[name] = value
                            i += 1
                        except OSError: break # No more values
                        except Exception as e_ev:
                            logger.error(f"    Error enumerating local value at index {i} for '{base_key_str}\\{reg_path}': {e_ev}", exc_info=True)
                            values_data[f"Error_Enum_Index_{i}"] = str(e_ev)
                            i+=1 # Try next
                return {"status": "collected", "count": len(values_data), "values": values_data}
            else: # Remote registry scan via WMI StdRegProv
                if not self.wmi_wrapper:
                    return {"status": "error_internal_config", "count": 0, "error": "WMI wrapper not available for remote registry."}

                pythoncom.CoInitialize() # Initialize COM for this thread/operation
                com_initialized_for_stdregprov = True
                
                locator = win32com_client.Dispatch("WbemScripting.SWbemLocator")
                
                username_for_reg = self.wmi_wrapper.username
                password_for_reg = self.wmi_wrapper.password
                domain_for_reg = self.wmi_wrapper.domain
                raw_username_for_reg = self.wmi_wrapper.raw_username

                user_to_connect = username_for_reg
                authority_to_connect = f"ntlmdomain:{domain_for_reg}" if domain_for_reg else None
                
                if raw_username_for_reg and '@' in raw_username_for_reg: # UPN
                    user_to_connect = raw_username_for_reg
                    authority_to_connect = None
                elif domain_for_reg and username_for_reg: # DOMAIN\User
                    user_to_connect = username_for_reg # Just username part

                logger.debug(f"RegistryScanner: Attempting WMI connection to {self.target_system} (root\\default) for StdRegProv. User='{user_to_connect}', Authority='{authority_to_connect}'")

                if user_to_connect and password_for_reg:
                    std_reg_prov_conn = locator.ConnectServer(self.target_system, r"root\default", user_to_connect, password_for_reg, None, authority_to_connect)
                else:
                    std_reg_prov_conn = locator.ConnectServer(self.target_system, r"root\default")
                
                logger.info(f"RegistryScanner: Successfully connected to WMI namespace root\\default on {self.target_system} for StdRegProv.")
                std_reg_prov = std_reg_prov_conn.Get("StdRegProv=@")
                logger.debug(f"  Successfully got StdRegProv object for remote target {self.target_system}")

                hDefKey = hkey_map_stdregprov.get(base_key_str.upper())
                if hDefKey is None:
                    raise ValueError(f"Invalid remote base key: {base_key_str}")

                values_data = {}
                if value_name_to_query:
                    val_types_to_try = [
                        (std_reg_prov.GetStringValue, 1), (std_reg_prov.GetExpandedStringValue, 2),
                        (std_reg_prov.GetBinaryValue, 3), (std_reg_prov.GetDWORDValue, 4),
                        (std_reg_prov.GetMultiStringValue, 7)
                    ]
                    found_val = False
                    for getter_method, _type_id in val_types_to_try:
                        try:
                            result = getter_method(hDefKey, reg_path, value_name_to_query)
                            if result is not None and result.ReturnValue == 0:
                                value_attr = 'sValue' if hasattr(result, 'sValue') else 'uValue' if hasattr(result, 'uValue') else None
                                if value_attr:
                                    raw_val = getattr(result, value_attr)
                                    if isinstance(raw_val, tuple) and _type_id in [3,7]: # Binary or MultiString
                                        values_data[value_name_to_query] = list(raw_val)
                                    else:
                                        values_data[value_name_to_query] = raw_val
                                    found_val = True
                                    break
                        except pythoncom.com_error as e_getval: # type: ignore
                            logger.debug(f"      COM error trying {getter_method.__name__} for {value_name_to_query}: {e_getval.hresult if hasattr(e_getval,'hresult') else e_getval}")
                        except Exception:
                            pass
                    if not found_val:
                        logger.warning(f"    Remote registry value '{value_name_to_query}' not found or type unhandled in '{base_key_str}\\{reg_path}'.")
                        values_data[value_name_to_query] = {"Error": "Value not found or type unhandled"}

                else: # Enumerate all values under the key
                    result = std_reg_prov.EnumValues(hDefKey, reg_path)
                    if result is not None and result.ReturnValue == 0 and result.sNames is not None:
                        for i, name in enumerate(result.sNames):
                            val_type_remote = result.Types[i]
                            current_value = None
                            error_in_value = None
                            try:
                                if val_type_remote == 1: # REG_SZ
                                    res_val = std_reg_prov.GetStringValue(hDefKey, reg_path, name)
                                    if res_val.ReturnValue == 0: current_value = res_val.sValue
                                elif val_type_remote == 2: # REG_EXPAND_SZ
                                    res_val = std_reg_prov.GetExpandedStringValue(hDefKey, reg_path, name)
                                    if res_val.ReturnValue == 0: current_value = res_val.sValue
                                elif val_type_remote == 3: # REG_BINARY
                                    res_val = std_reg_prov.GetBinaryValue(hDefKey, reg_path, name)
                                    if res_val.ReturnValue == 0: current_value = list(res_val.uValue) # Convert tuple to list
                                elif val_type_remote == 4: # REG_DWORD
                                    res_val = std_reg_prov.GetDWORDValue(hDefKey, reg_path, name)
                                    if res_val.ReturnValue == 0: current_value = res_val.uValue
                                elif val_type_remote == 7: # REG_MULTI_SZ
                                    res_val = std_reg_prov.GetMultiStringValue(hDefKey, reg_path, name)
                                    if res_val.ReturnValue == 0: current_value = list(res_val.sValues) # sValues attribute
                                else:
                                    error_in_value = f"Unsupported remote registry value type: {val_type_remote}"
                                
                                if hasattr(res_val, 'ReturnValue') and res_val.ReturnValue != 0 and not error_in_value: # type: ignore
                                    error_in_value = f"Error getting value for '{name}' (Type {val_type_remote}), Code: {res_val.ReturnValue}" # type: ignore

                            except pythoncom.com_error as e_enum_val: # type: ignore
                                error_in_value = f"COM error for '{name}' (Type {val_type_remote}), Code: {getattr(e_enum_val, 'hresult', 'N/A')}"
                            
                            if error_in_value: values_data[name] = {"Error": error_in_value}
                            else: values_data[name] = current_value
                    elif result is not None and result.ReturnValue != 0:
                        err_msg = f"Failed to enumerate remote key '{base_key_str}\\{reg_path}' (Code: {result.ReturnValue})"
                        logger.error(err_msg)
                        return {"status": "error_remote_enum", "count": 0, "error": err_msg}
                return {"status": "collected", "count": len(values_data), "values": values_data}

        except (FileNotFoundError, OSError) as e_os: # Catches local OpenKeyEx errors
            logger.warning(f"Registry key '{base_key_str}\\{reg_path}' not found or access error for '{description}' on {self.target_system}: {e_os}")
            return {"status": "error_not_found_or_access", "count": 0, "error": str(e_os)}
        except pythoncom.com_error as e_com: # type: ignore # Catches COM errors for remote connection/StdRegProv Get
            err_hresult = getattr(e_com, 'hresult', 'N/A')
            err_source = getattr(e_com, 'excepinfo', [None]*6)[1] if getattr(e_com, 'excepinfo', None) else 'N/A'
            err_desc = getattr(e_com, 'excepinfo', [None]*6)[2] if getattr(e_com, 'excepinfo', None) else str(e_com)
            error_msg = f"COM Error for remote registry '{description}' on {self.target_system}: HRESULT: {hex(err_hresult) if isinstance(err_hresult, int) else err_hresult}, Src: {err_source}, Desc: {err_desc}"
            logger.error(error_msg, exc_info=True)
            return {"status": "error_com_remote_reg", "count": 0, "error": error_msg}
        except Exception as e:
            error_msg = f"Unexpected error scanning registry for '{description}' on {self.target_system}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {"status": "error_unexpected_reg", "count": 0, "error": error_msg}
        finally:
            if key_handle: # For local
                try: winreg.CloseKey(key_handle) # type: ignore
                except: pass
            if com_initialized_for_stdregprov and pythoncom: # For remote StdRegProv connection
                try: pythoncom.CoUninitialize()
                except: pass


class ScanOrchestrationService:
    """
    Orchestrates the system scan process, managing targets, credentials,
    WMI/Registry queries, and result aggregation.
    """
    def __init__(self, ui_update_callback: Optional[Callable[[str, str, Optional[str]], None]] = None):
        self.scan_id: Optional[str] = None
        self.scan_config: Dict[str, Any] = {}
        self.results: Dict[str, Any] = {}
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.scan_in_progress: bool = False
        self.ui_update_callback = ui_update_callback
        self.report_paths: Dict[str, Any] = {}
        self.history_manager = ScanHistoryManager() if ScanHistoryManager_imported else PlaceholderSHM_Orch()
        self.database_service = DatabaseService() if DatabaseService_imported else PlaceholderDBS_Orch()

        logger.info(f"ScanOrchestrationService initialized (WIN_APIS_AVAILABLE={WIN_APIS_AVAILABLE}, USING_FALLBACK_CONFIG_OPTIONS={USING_FALLBACK_CONFIG_OPTIONS}).")
        if USING_FALLBACK_CONFIG_OPTIONS:
            logger.critical("ScanOrchestrator is using FALLBACK/EMPTY WMI/REG_OPTIONS due to import issues from src.config. Scan results will be incomplete or incorrect.")
        else:
            logger.info("ScanOrchestrator confirmed using WMI/REG_OPTIONS imported from src.config.")


    def _send_ui_update(self, message: str, level: str = "info", target: Optional[str] = None):
        logger.log(getattr(logging, level.upper(), logging.INFO), f"{'[Target: ' + target + '] ' if target else ''}{message}")
        if self.ui_update_callback:
            try:
                self.ui_update_callback(message, level, target)
            except Exception as e_cb:
                logger.error(f"Error in UI update callback: {e_cb}", exc_info=True)

    def configure_scan(self, config: Dict[str, Any]):
        self.scan_config = config
        if config.get("credentials") and isinstance(config["credentials"], dict) and credential_manager_imported:
            cfg_creds = config["credentials"]
            if cfg_creds.get("username") and cfg_creds.get("password"):
                logger.debug(f"ScanOrchestrator.configure_scan: Setting credentials in manager from scan_config: User='{cfg_creds['username']}'")
                credential_manager.set_credentials(
                    cfg_creds["username"],
                    cfg_creds["password"],
                    cfg_creds.get("domain")
                )
        logger.info(f"Scan configuration set: {json.dumps(config, default=str)}")


    def start_scan_batch(self, scan_config_arg: Optional[Dict[str, Any]] = None) -> bool:
        if self.scan_in_progress:
            self._send_ui_update("Scan already in progress.", "warning")
            return False

        if scan_config_arg:
            self.configure_scan(scan_config_arg)

        if not self.scan_config:
            self._send_ui_update("Scan configuration not set. Cannot start scan.", "error")
            return False

        self.scan_in_progress = True
        self.scan_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        self.start_time = datetime.now()
        self.results = {}
        self.report_paths = {}
        self._send_ui_update(f"Starting scan (ID: {self.scan_id})", "info")

        logger.debug(f"Active WMI_OPTIONS selected for this scan: {self.scan_config.get('wmi_options', [])}")
        logger.debug(f"Active REG_OPTIONS selected for this scan: {self.scan_config.get('registry_options', [])}")


        targets_to_scan: List[str] = []
        if self.scan_config.get("scan_local_machine", False):
            targets_to_scan.append("localhost")
        
        if self.scan_config.get("scan_remote_machines", False):
            remote_targets = self.scan_config.get("targets", [])
            if isinstance(remote_targets, list):
                targets_to_scan.extend(remote_targets)
            elif isinstance(remote_targets, str): 
                targets_to_scan.extend([t.strip() for t in remote_targets.split(',') if t.strip()])
        
        targets_to_scan = sorted(list(set(t.lower() if t.lower() in ["localhost", os.environ.get('COMPUTERNAME', '').lower()] else t for t in targets_to_scan)))
        if not targets_to_scan:
            self._send_ui_update("No targets specified for scan.", "error")
            self.scan_in_progress = False
            return False

        total_targets = len(targets_to_scan)
        delay_seconds = self.scan_config.get("delay_between_targets_seconds", 0)
        if not isinstance(delay_seconds, (int, float)) or delay_seconds < 0:
            logger.warning(f"Invalid 'delay_between_targets_seconds' value ({delay_seconds}), defaulting to 0.")
            delay_seconds = 0

        for i, target_ip_or_host in enumerate(targets_to_scan):
            self._send_ui_update(f"Processing target {i+1}/{total_targets}: {target_ip_or_host}", "info", target_ip_or_host)
            self.results[target_ip_or_host] = self._process_target(target_ip_or_host)
            
            if delay_seconds > 0 and i < total_targets - 1: 
                logger.info(f"Delaying for {delay_seconds}s before processing next target.")
                self._send_ui_update(f"Waiting {delay_seconds}s...", "info", target_ip_or_host) 
                time.sleep(delay_seconds)

        self.end_time = datetime.now()
        self.scan_in_progress = False
        duration = (self.end_time - self.start_time).total_seconds() if self.start_time and self.end_time else 0
        self._send_ui_update(f"Scan batch completed in {duration:.2f} seconds.", "success")

        self._generate_reports()
        self._record_scan_history()

        if DatabaseService_imported and self.database_service and self.scan_config.get("save_to_database_on_completion", True):
            try:
                if hasattr(self.database_service, 'store_scan_results') and callable(self.database_service.store_scan_results):
                    current_scan_config = self.scan_config.copy()
                    current_scan_config["duration_seconds"] = duration

                    db_session_id = self.database_service.store_scan_results(
                        scan_id=self.scan_id,
                        scan_name=current_scan_config.get("output_filename", f"Scan_{self.scan_id}"),
                        scan_description=f"Scan for targets: {', '.join(targets_to_scan)}",
                        scan_configuration=current_scan_config,
                        all_targets_data=self.results
                    )
                    if db_session_id:
                        self._send_ui_update(f"Full scan results (DB Session ID: {db_session_id}) saved to database.", "info")
                    else:
                        self._send_ui_update(f"Failed to save full scan results to database (store_scan_results returned None or error).", "error")
                else:
                    logger.error("DatabaseService does not have 'store_scan_results' method. Cannot save scan session to DB.")
                    self._send_ui_update(f"Failed to save full scan results to database (DatabaseService.store_scan_results method missing).", "error")
            except Exception as e_db_batch:
                logger.error(f"Error saving full scan batch to DB: {e_db_batch}", exc_info=True)
                self._send_ui_update(f"Error saving full scan results to database: {str(e_db_batch)}", "error")
        return True


    def _process_target(self, target_ip_or_host: str) -> Dict[str, Any]:
        target_results: Dict[str, Any] = {
            "target": target_ip_or_host,
            "timestamp": datetime.now().isoformat(),
            "wmi_data": {},
            "registry_data": {},
            "errors": []
        }

        force_simulate_this_target = FORCE_SIMULATE_ALL_WMI or FORCE_SIMULATE_ALL_REGISTRY

        wmi_conn = None
        try:
            wmi_conn = WMIConnectionWrapper(target_ip_or_host, credential_manager, WMI_OPTIONS_FROM_CONFIG, force_simulate=force_simulate_this_target)

            if wmi_conn.connection_error and not wmi_conn.is_local:
                target_results["errors"].append(f"WMI Connection Error (cimv2): {wmi_conn.connection_error}")
                logger.warning(f"WMI (cimv2) connection to remote target {target_ip_or_host} failed. WMI data will be simulated if enabled.")

            selected_wmi_options = self.scan_config.get("wmi_options", [])
            logger.debug(f"Processing WMI for {target_ip_or_host}. Selected options: {selected_wmi_options}")
            if selected_wmi_options:
                for option_key in selected_wmi_options:
                    wmi_option_details = WMI_OPTIONS_FROM_CONFIG.get(option_key)
                    if wmi_option_details and "wmi_class" in wmi_option_details:
                        wmi_class_to_query = wmi_option_details["wmi_class"]
                        properties_to_query = wmi_option_details.get("properties")
                        wmi_data = wmi_conn.query_wmi_class(wmi_class_to_query, properties_to_query)
                        target_results["wmi_data"][option_key] = wmi_data
                        if wmi_data.get("status") != "collected":
                            wmi_specific_error = f"WMI {wmi_class_to_query}: {wmi_data.get('error', 'Unknown WMI error')}"
                            if not (wmi_conn.connection_error and any(wmi_conn.connection_error in e for e in target_results["errors"])):
                                target_results["errors"].append(wmi_specific_error)
                    else:
                        logger.warning(f"WMI option for key '{option_key}' not found or 'wmi_class' missing in WMI_OPTIONS_FROM_CONFIG. Skipping.")
                        target_results["wmi_data"][option_key] = {"status": "error_config", "error": f"WMI option '{option_key}' not configured."}
                        target_results["errors"].append(f"WMI option '{option_key}' not configured.")

            selected_reg_options = self.scan_config.get("registry_options", [])
            logger.debug(f"Processing Registry for {target_ip_or_host}. Selected options: {selected_reg_options}")
            if selected_reg_options:
                reg_scanner = RegistryScanner(target_ip_or_host, wmi_conn, REG_OPTIONS_FROM_CONFIG, force_simulate=force_simulate_this_target)
                for option_key in selected_reg_options:
                    reg_option_details = REG_OPTIONS_FROM_CONFIG.get(option_key)
                    if reg_option_details:
                        reg_data = reg_scanner.scan_registry_key(reg_option_details)
                        target_results["registry_data"][option_key] = reg_data
                        if reg_data.get("status") != "collected":
                            reg_specific_error = f"Registry {reg_option_details.get('description', option_key)}: {reg_data.get('error', 'Unknown registry error')}"
                            is_main_wmi_error = wmi_conn and wmi_conn.connection_error and not wmi_conn.is_local
                            if not (is_main_wmi_error and any(wmi_conn.connection_error in e for e in target_results["errors"] if isinstance(e,str))):
                                if "StdRegProv" not in reg_specific_error or not is_main_wmi_error:
                                    target_results["errors"].append(reg_specific_error)
                    else:
                        err_msg = f"Registry option for key '{option_key}' not defined in configuration."
                        logger.warning(err_msg + f" Target: {target_ip_or_host}.")
                        target_results["registry_data"][option_key] = {"status": "error_config", "error": err_msg, "count": 0, "values": {}}
                        target_results["errors"].append(err_msg)

        except Exception as e:
            error_msg = f"Critical error processing target {target_ip_or_host}: {str(e)}"
            logger.critical(error_msg, exc_info=True)
            target_results["errors"].append(error_msg)
        finally:
            if wmi_conn:
                wmi_conn.close()

        return target_results

    def _generate_reports(self):
        if not ReportGenerationService_imported or not hasattr(ReportGenerationService, 'generate_consolidated_report'):
            logger.error("ReportGenerationService or its generate_consolidated_report method is not available. Skipping report generation.")
            self.report_paths["error"] = "ReportGenerationService not available."
            return

        output_format_selected = self.scan_config.get("output_format", "json").lower()
        scan_id_for_folder = self.scan_id.replace(":", "_").replace("-", "_") if self.scan_id else "unknown_scan"
        base_output_dir = self.scan_config.get("output_dir", DEFAULT_SCAN_CONFIG_FROM_CONFIG.get("output_dir", "output_files"))
        scan_specific_output_dir = os.path.join(base_output_dir, scan_id_for_folder)

        try:
            os.makedirs(scan_specific_output_dir, exist_ok=True)
            logger.info(f"Ensured scan-specific output directory exists: {scan_specific_output_dir}")
        except Exception as e_mkdir:
            logger.error(f"Failed to create scan-specific output directory '{scan_specific_output_dir}': {e_mkdir}. Reports will be saved to base output directory '{base_output_dir}'.", exc_info=True)
            scan_specific_output_dir = base_output_dir

        output_filename_base_config = self.scan_config.get("output_filename", "scan_report")

        consolidated_raw_filename = f"{output_filename_base_config}_consolidated_raw.json"
        raw_json_filepath = os.path.join(scan_specific_output_dir, consolidated_raw_filename)
        try:
            with open(raw_json_filepath, 'w', encoding='utf-8') as f_json:
                json.dump(self.results, f_json, indent=4, default=str)
            self.report_paths["json_consolidated_raw"] = raw_json_filepath
            logger.info(f"Orchestrator saved consolidated raw (cli_arg keyed) JSON to {raw_json_filepath}")
            self._send_ui_update(f"Consolidated raw JSON report saved: {os.path.basename(raw_json_filepath)}", "info")
        except Exception as e_json:
            logger.error(f"Failed to save consolidated raw JSON report: {e_json}", exc_info=True)
            self._send_ui_update(f"Failed to save consolidated raw JSON report: {e_json}", "error")
            self.report_paths["json_consolidated_raw_error"] = str(e_json)

        transformed_data_for_reporting = {}
        for target_name, raw_cli_data_for_target in self.results.items():
            try:
                transformed_target = _transform_single_target_results_to_detailed_format(target_name, raw_cli_data_for_target)
                transformed_data_for_reporting.update(transformed_target)
            except Exception as e_transform_report:
                logger.error(f"Failed to transform data for target {target_name} for reporting: {e_transform_report}", exc_info=True)
                continue

        if not transformed_data_for_reporting:
            logger.warning("No data was successfully transformed for reporting. Skipping other report formats.")
            self._send_ui_update("No data available for detailed reports.", "warning")
            return

        consolidated_detailed_filename = f"{output_filename_base_config}_consolidated_detailed"
        generated_path_detailed = ReportGenerationService.generate_consolidated_report(
            scan_data=transformed_data_for_reporting,
            format_type=output_format_selected,
            base_filename=consolidated_detailed_filename,
            output_directory=scan_specific_output_dir
        )

        if generated_path_detailed:
            self.report_paths[output_format_selected] = generated_path_detailed
            logger.info(f"Generated consolidated {output_format_selected.upper()} report at: {generated_path_detailed}")
            self._send_ui_update(f"Consolidated {output_format_selected.upper()} report saved: {os.path.basename(generated_path_detailed)}", "info")
        else:
            logger.error(f"Failed to generate consolidated {output_format_selected.upper()} report.")
            self._send_ui_update(f"Failed to generate consolidated {output_format_selected.upper()} report.", "error")
            self.report_paths[output_format_selected] = f"Failed to generate {output_format_selected.upper()} report."

        logger.info(f"Report generation process finished. Report paths: {self.report_paths}")

    def get_results(self) -> Dict[str, Any]:
        return self.results.copy()

    def get_report_paths(self) -> Dict[str, Any]:
        return self.report_paths.copy()

    def _record_scan_history(self):
        if not ScanHistoryManager_imported or not self.history_manager or not hasattr(self.history_manager, 'record_scan'):
            logger.warning("ScanHistoryManager not available or method missing. Skipping scan history recording.")
            return
        try:
            cfg_for_history = self.scan_config.copy()
            if "credentials" in cfg_for_history and isinstance(cfg_for_history["credentials"], dict):
                cfg_for_history["credentials"]["password"] = "****"

            res_sum = {
                "total_targets": len(self.results),
                "successful_targets": sum(1 for r_data in self.results.values() if isinstance(r_data, dict) and not r_data.get("errors")),
                "targets_with_errors": sum(1 for r_data in self.results.values() if not isinstance(r_data, dict) or r_data.get("errors"))
            }

            record = {"scan_id": self.scan_id,
                      "timestamp": self.start_time.isoformat() if self.start_time else datetime.now().isoformat(),
                      "duration_seconds": (self.end_time - self.start_time).total_seconds() if self.start_time and self.end_time else 0,
                      "configuration": cfg_for_history,
                      "report_paths": self.report_paths,
                      "output_format":cfg_for_history.get('output_format','json'),
                      "targets": {
                          "total": res_sum["total_targets"],
                          "successful": res_sum["successful_targets"],
                          "failed": res_sum["targets_with_errors"],
                          "target_list": list(self.results.keys())
                       },
                      "results_summary":res_sum
                     }

            if callable(getattr(self.history_manager, 'record_scan', None)):
                if self.history_manager.record_scan(record): # type: ignore
                    logger.info(f"Scan {self.scan_id} recorded in history.")
                else:
                    logger.error(f"Failed to record scan {self.scan_id} in history.")
            else:
                logger.warning("HistoryManager.record_scan method not callable. Skipping history.")
        except Exception as e:
            logger.error(f"History recording error: {e}", exc_info=True)

    def get_scan_stats(self) -> Dict[str, Any]:
        if not self.start_time:
            return {"status": "No scan run", "target_count": 0, "success_count":0, "error_count":0, "duration_seconds":0, "report_paths": {}}

        status = "In progress" if self.scan_in_progress else "Completed"

        success_count = 0
        error_count = 0
        if self.results:
            for target_data in self.results.values():
                if isinstance(target_data, dict) and not target_data.get("errors"):
                    success_count += 1
                else:
                    error_count += 1

        duration = 0
        if self.start_time:
            current_time = self.end_time if self.end_time else datetime.now()
            duration = (current_time - self.start_time).total_seconds()

        stats = {
            "scan_id": self.scan_id,
            "status": status,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "target_count": len(self.results),
            "success_count": success_count,
            "error_count": error_count,
            "duration_seconds": duration,
            "report_paths": self.get_report_paths()
        }
        return stats

if __name__ == '__main__':
    if not logger.handlers:
        ch = logging.StreamHandler()
        ch.setLevel(logging.DEBUG)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(module)s - L%(lineno)d - %(message)s')
        ch.setFormatter(formatter)
        logger.addHandler(ch)
        logger.setLevel(logging.DEBUG)

    logger.info("--- Running scan_orchestrator.py directly for testing ---")

    def dummy_ui_update(message, level="info", target=None):
        print(f"UI UPDATE [{level.upper()}] {'Target: '+target if target else ''}: {message}")

    orchestrator = ScanOrchestrationService(ui_update_callback=dummy_ui_update)

    logger.info("\n--- Test Case 1: Local Scan ---")
    test_config_local = {
        "scan_local_machine": True,
        "scan_remote_machines": False,
        "wmi_options": [WMI_OPTIONS_FROM_CONFIG[k]['cli_arg'] for k in ['computer_system', 'operating_system'] if k in WMI_OPTIONS_FROM_CONFIG and isinstance(WMI_OPTIONS_FROM_CONFIG.get(k), dict) and 'cli_arg' in WMI_OPTIONS_FROM_CONFIG[k]],
        "registry_options": [REG_OPTIONS_FROM_CONFIG[k]['cli_arg'] for k in ['windows_version'] if k in REG_OPTIONS_FROM_CONFIG and isinstance(REG_OPTIONS_FROM_CONFIG.get(k), dict) and 'cli_arg' in REG_OPTIONS_FROM_CONFIG[k]],
        "output_format": "html",
        "output_filename": "test_local_scan_report",
        "output_dir": "test_output_orchestrator",
        "delay_between_targets_seconds": 0,
        "save_to_database_on_completion": False # Disable DB for direct test
    }
    logger.debug(f"Test Case 1 Config: {test_config_local}")
    orchestrator.start_scan_batch(test_config_local)
    local_results = orchestrator.get_results()
    logger.info(f"Local Scan Results (first target): {list(local_results.values())[0] if local_results else 'No results'}")
    logger.info(f"Local Scan Stats: {orchestrator.get_scan_stats()}")

    if credential_manager_imported and hasattr(credential_manager, 'set_credentials'):
        credential_manager.set_credentials("TESTDOMAIN\\testuser", "testpass") # type: ignore

        logger.info("\n--- Test Case 2: Remote Scan (e.g., 192.168.1.250 - likely simulated) ---")
        test_config_remote = {
            "scan_local_machine": False,
            "scan_remote_machines": True,
            "targets": ["192.168.1.250", "another.fake.host"],
            "credentials": credential_manager.get_credentials(),
            "wmi_options": [WMI_OPTIONS_FROM_CONFIG[k]['cli_arg'] for k in ['computer_system'] if k in WMI_OPTIONS_FROM_CONFIG and isinstance(WMI_OPTIONS_FROM_CONFIG.get(k), dict) and 'cli_arg' in WMI_OPTIONS_FROM_CONFIG[k]],
            "registry_options": [REG_OPTIONS_FROM_CONFIG[k]['cli_arg'] for k in ['windows_version'] if k in REG_OPTIONS_FROM_CONFIG and isinstance(REG_OPTIONS_FROM_CONFIG.get(k), dict) and 'cli_arg' in REG_OPTIONS_FROM_CONFIG[k]],
            "output_format": "xml",
            "output_filename": "test_remote_scan_report",
            "output_dir": "test_output_orchestrator",
            "delay_between_targets_seconds": 0,
            "save_to_database_on_completion": False # Disable DB for direct test
        }
        logger.debug(f"Test Case 2 Config: {test_config_remote}")
        orchestrator.start_scan_batch(test_config_remote)
        remote_results = orchestrator.get_results()
        logger.info(f"Remote Scan Results (192.168.1.250): {remote_results.get('192.168.1.250', 'No results for 192.168.1.250')}")
        logger.info(f"Remote Scan Stats: {orchestrator.get_scan_stats()}")
    else:
        logger.warning("Skipping remote scan test case as credential_manager or set_credentials is not available.")

    logger.info("--- Direct execution test finished ---")