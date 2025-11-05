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
DEFAULT_SCAN_CONFIG_FROM_CONFIG = {"output_dir": "output_files_placeholder_orchestrator"} 
USING_FALLBACK_CONFIG_OPTIONS = True 

try:
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir) 
    src_root = os.path.dirname(project_root) 
    if src_root not in sys.path:
        sys.path.insert(0, src_root)
        logger_sys_path.info(f"Temporarily added '{src_root}' to sys.path for config import.")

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
    logger_sys_path.critical(f"CRITICAL IMPORT ERROR: Failed to import 'src.config' module: {e_cfg_import}. ScanOrchestrator will use EMPTY WMI/REG_OPTIONS. Ensure 'src/config.py' exists and is importable.", exc_info=True)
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
    def add_scan_session(self, *args, **kwargs): logger.error("PlaceholderDBS_Orch: add_scan_session called."); return None 
    def add_computer_data(self, *args, **kwargs): logger.error("PlaceholderDBS_Orch: add_computer_data called."); return None
    def get_scan_session(self, *args, **kwargs): logger.error("PlaceholderDBS_Orch: get_scan_session called."); return None
DatabaseService = PlaceholderDBS_Orch


try:
    from .credentials import credential_manager as cm_actual
    credential_manager = cm_actual
    credential_manager_imported = True
    logger.info("Successfully imported credential_manager from core_logic.")
except ImportError: logger.error("Failed to import credential_manager from core_logic. Using placeholder.", exc_info=True)

try:
    from .reporting import ReportGenerationService as rgs_actual
    ReportGenerationService = rgs_actual 
    ReportGenerationService_imported = True
    logger.info("Successfully imported ReportGenerationService from core_logic.")
except ImportError: logger.error("Failed to import ReportGenerationService from core_logic. Using placeholder.", exc_info=True)

try:
    from .scan_history import ScanHistoryManager as shm_actual
    ScanHistoryManager = shm_actual 
    ScanHistoryManager_imported = True
    logger.info("Successfully imported ScanHistoryManager from core_logic.")
except ImportError: logger.error("Failed to import ScanHistoryManager from core_logic. Using placeholder.", exc_info=True)

try:
    from .database import DatabaseService as dbs_actual, ScanSession as DbScanSession_actual, ComputerData as DbComputerData_actual
    DatabaseService = dbs_actual 
    DbScanSession = DbScanSession_actual
    DbComputerData = DbComputerData_actual
    DatabaseService_imported = True
    logger.info("Successfully imported DatabaseService, DbScanSession, DbComputerData from core_logic.")
except ImportError: 
    logger.error("Failed to import DatabaseService or DB models from core_logic. Using placeholder.", exc_info=True)
    # --- MODIFIED: Corrected placeholder class definitions ---
    if 'DbScanSession' not in globals():
        class DbScanSession: # type: ignore
            pass
    if 'DbComputerData' not in globals():
        class DbComputerData: # type: ignore
            pass
    # --- END MODIFIED ---


# --- COM and WMI/Registry specific imports ---
if sys.platform == "win32":
    try:
        import pythoncom
        import win32com.client
        import winreg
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
    class DummySWbemLocator:
        def ConnectServer(self, *args, **kwargs):
            logger.warning("DummySWbemLocator.ConnectServer called on non-Windows. Returning simulated connection.")
            return None 

    class DummyWinreg:
        HKEY_LOCAL_MACHINE = None
        HKEY_CURRENT_USER = None
        KEY_READ = None
        KEY_WOW64_64KEY = None
        def OpenKeyEx(self, *args, **kwargs): raise OSError("winreg.OpenKeyEx not available on this platform")
        def QueryValueEx(self, *args, **kwargs): raise OSError("winreg.QueryValueEx not available on this platform")
        def CloseKey(self, *args, **kwargs): pass
        def EnumKey(self, *args, **kwargs): raise OSError("winreg.EnumKey not available on this platform")
        def EnumValue(self, *args, **kwargs): raise OSError("winreg.EnumValue not available on this platform")

    if 'win32com' not in sys.modules:
        sys.modules['win32com'] = type('module', (), {'client': type('module', (), {'Dispatch': DummySWbemLocator})})() 
    if 'pythoncom' not in sys.modules:
        sys.modules['pythoncom'] = type('module', (), {'com_error': type('com_error', (Exception,), {}), 'CoInitialize': lambda: None, 'CoUninitialize': lambda: None})() 
    if 'winreg' not in sys.modules:
        sys.modules['winreg'] = DummyWinreg() 


# --- Constants ---
SIMULATE_REMOTE_WMI_IF_NO_WIN_APIS = True 
FORCE_SIMULATE_ALL_WMI = False 
FORCE_SIMULATE_ALL_REGISTRY = False 

# --- BEGIN Transformation functions (adapted from app_gui.py) ---
def _get_wmi_options_map_for_orchestrator():
    current_wmi_options = WMI_OPTIONS_FROM_CONFIG 
    the_map = {}
    for key, details in current_wmi_options.items():
        if isinstance(details, dict) and 'cli_arg' in details:
            the_map[details['cli_arg']] = {'name': key, **details}
    return the_map

def _get_reg_options_map_for_orchestrator():
    current_reg_options = REG_OPTIONS_FROM_CONFIG 
    the_map = {}
    for key, details in current_reg_options.items():
        if isinstance(details, dict) and 'cli_arg' in details:
            the_map[details['cli_arg']] = {'name': key, **details}
    return the_map

def _transform_single_target_results_to_detailed_format(target_name: str, cli_arg_keyed_data: dict) -> dict:
    """Transforms a single target's cli_arg_keyed_data to the detailed format."""
    logger.debug(f"Orchestrator Transform: Starting transformation for target '{target_name}'.")
    final_detailed_results_for_target = {
        "target": target_name,
        "timestamp": cli_arg_keyed_data.get("timestamp", datetime.now().isoformat()),
        "wmi_data": {},
        "registry_data": {},
        "errors": cli_arg_keyed_data.get("errors", []) 
    }
    
    wmi_options_map_by_cli_arg = _get_wmi_options_map_for_orchestrator()
    reg_options_map_by_cli_arg = _get_reg_options_map_for_orchestrator()

    if "wmi_data" in cli_arg_keyed_data and isinstance(cli_arg_keyed_data["wmi_data"], dict):
        for cli_arg, wmi_item_from_orchestrator in cli_arg_keyed_data["wmi_data"].items():
            stripped_cli_arg = str(cli_arg).strip()
            option_details = wmi_options_map_by_cli_arg.get(stripped_cli_arg)
            if option_details:
                wmi_class_name = option_details.get("wmi_class", f"Unknown_WMI_Class_for_cli_arg_{stripped_cli_arg}")
                collected_data = wmi_item_from_orchestrator.get("data", [])
                final_detailed_results_for_target["wmi_data"][wmi_class_name] = {
                    "status": wmi_item_from_orchestrator.get("status", "unknown"),
                    "count": wmi_item_from_orchestrator.get("count", len(collected_data) if isinstance(collected_data, list) else 0),
                    "data": collected_data,
                    "error": wmi_item_from_orchestrator.get("error") 
                }
            else:
                logger.warning(f"Orchestrator Transform: Unrecognized WMI cli_arg '{stripped_cli_arg}' for target '{target_name}'. Storing as unmapped.")
                final_detailed_results_for_target["wmi_data"][f"unmapped_wmi_{stripped_cli_arg}"] = wmi_item_from_orchestrator
    
    if "registry_data" in cli_arg_keyed_data and isinstance(cli_arg_keyed_data["registry_data"], dict):
        for cli_arg, reg_item_from_orchestrator in cli_arg_keyed_data["registry_data"].items():
            stripped_cli_arg = str(cli_arg).strip()
            option_details = reg_options_map_by_cli_arg.get(stripped_cli_arg)
            if option_details:
                reg_path = option_details.get("reg_path", f"Unknown_Reg_Path_for_cli_arg_{stripped_cli_arg}")
                base_key = option_details.get("base_key_str", "HKLM") 
                full_reg_path = f"{base_key}\\{reg_path}" if base_key and reg_path else (base_key or reg_path or f"Unknown_Reg_Path_for_cli_arg_{stripped_cli_arg}")
                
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
                logger.warning(f"Orchestrator Transform: Unrecognized Registry cli_arg '{stripped_cli_arg}' for target '{target_name}'. Storing as unmapped.")
                final_detailed_results_for_target["registry_data"][f"unmapped_reg_{stripped_cli_arg}"] = reg_item_from_orchestrator
                
    logger.debug(f"Orchestrator Transform: Finished transformation for target '{target_name}'.")
    return {target_name: final_detailed_results_for_target} 
# --- END Transformation functions ---


class WMIConnectionWrapper:
    """Manages WMI connection for a single target system."""
    def __init__(self, target_system: str, cred_manager: Any, config_wmi_options: Dict, force_simulate: bool = False):
        self.target_system = target_system
        self.credentials_manager = cred_manager 
        self.wmi_service = None
        self.connection_error = None
        self.is_local = target_system.lower() in ["localhost", "127.0.0.1", os.environ.get('COMPUTERNAME', '').lower()]
        self.config_wmi_options = config_wmi_options 
        self.force_simulate_this_target = force_simulate 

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
                    logger.debug(f"Attempting UPN-style credential parsing: User='{self.username}', Domain (DNS)='{self.domain}'")
                else: 
                    self.domain = creds_tuple[2] 
                    self.username = self.raw_username
            else: 
                self.username = ""
                self.domain = creds_tuple[2]
            logger.debug(f"WMIWrapper Init: Target={target_system}, RawUser='{self.raw_username}', ParsedUser='{self.username}', ParsedDomain='{self.domain}', HasPassword={'Yes' if self.password else 'No'}")

        self._connect_wmi()

    def _connect_wmi(self):
        """Establish WMI connection to the target system."""
        if not WIN_APIS_AVAILABLE:
            self.connection_error = "WMI/COM components not available on this platform."
            logger.warning(f"{self.connection_error} Cannot connect to {self.target_system}.")
            return

        if self.is_local:
            logger.debug(f"Attempting local WMI connection to {self.target_system} (root\\cimv2).")
            try:
                if 'pythoncom' in sys.modules: pythoncom.CoInitialize()
                locator = win32com.client.Dispatch("WbemScripting.SWbemLocator")
                self.wmi_service = locator.ConnectServer(self.target_system, r"root\cimv2")
                logger.info(f"Successfully connected to local WMI service on {self.target_system}.")
            except pythoncom.com_error as e:
                err_hresult = getattr(e, 'hresult', 'N/A')
                err_source = getattr(e, 'excepinfo', [None,None,None,None,None,None])[1] if getattr(e, 'excepinfo', None) else 'N/A'
                err_desc = getattr(e, 'excepinfo', [None,None,None,None,None,None])[2] if getattr(e, 'excepinfo', None) else str(e)
                self.connection_error = f"Local WMI Connection COM Error: HRESULT: {err_hresult}, Source: {err_source}, Description: {err_desc}"
                logger.error(f"{self.connection_error} for {self.target_system}", exc_info=True)
            except Exception as e:
                self.connection_error = f"Unexpected error during local WMI connection: {str(e)}"
                logger.error(self.connection_error, exc_info=True)
        
        elif self.username and self.password: 
            authority = f"ntlmdomain:{self.domain}" if self.domain else None
            logger.debug(f"Attempting remote WMI connection to {self.target_system} (root\\cimv2) with User='{self.username}', Authority='{authority}'.")
            try:
                if 'pythoncom' in sys.modules: pythoncom.CoInitialize()
                locator = win32com.client.Dispatch("WbemScripting.SWbemLocator")
                self.wmi_service = locator.ConnectServer(
                    self.target_system,
                    r"root\cimv2",
                    self.username,    
                    self.password,
                    None,             
                    authority,        
                    0,                
                    None              
                )
                logger.info(f"Successfully connected to remote WMI service on {self.target_system} as user {self.domain}\\{self.username if self.domain else self.username}.")
            except pythoncom.com_error as e:
                err_hresult = getattr(e, 'hresult', 'N/A')
                excepinfo = getattr(e, 'excepinfo', None)
                err_source = excepinfo[1] if excepinfo and len(excepinfo) > 1 else 'N/A'
                err_desc = excepinfo[2] if excepinfo and len(excepinfo) > 2 else str(e) 
                
                if err_hresult == -2147024891: # 0x80070005
                    err_desc_detail = "Access is denied. Check user permissions on target, DCOM settings, and WMI namespace security."
                elif err_hresult == -2147023174: # 0x800706BA
                    err_desc_detail = "The RPC server is unavailable. Check target machine is online, firewall (port 135, WMI rules), and RPC services."
                elif err_hresult == -2147217389: # 0x80041013 
                    err_desc_detail = "Provider load failure. WMI provider on target may be corrupted or missing."
                elif err_hresult == -2147217406: # 0x80041002
                    err_desc_detail = "Object cannot be found. WMI class or instance may not exist on target."
                else:
                    err_desc_detail = err_desc

                self.connection_error = (f"Remote WMI Connection COM Error for {self.target_system} with user {self.domain}\\{self.username if self.domain else self.username}: "
                                         f"HRESULT: {hex(err_hresult) if isinstance(err_hresult, int) else err_hresult}, Source: {err_source}, Description: {err_desc_detail}")
                logger.error(self.connection_error, exc_info=True) 
            except Exception as e:
                self.connection_error = f"Unexpected error during remote WMI connection to {self.target_system}: {str(e)}"
                logger.error(self.connection_error, exc_info=True)
        else: 
            logger.warning(f"Attempting remote WMI connection to {self.target_system} without explicit credentials. This may fail or use current process identity.")
            try:
                if 'pythoncom' in sys.modules: pythoncom.CoInitialize()
                locator = win32com.client.Dispatch("WbemScripting.SWbemLocator")
                self.wmi_service = locator.ConnectServer(self.target_system, r"root\cimv2")
                logger.info(f"Successfully connected to remote WMI service on {self.target_system} (implicit credentials).")
            except pythoncom.com_error as e:
                err_hresult = getattr(e, 'hresult', 'N/A')
                err_source = getattr(e, 'excepinfo', [None,None,None,None,None,None])[1] if getattr(e, 'excepinfo', None) else 'N/A'
                err_desc = getattr(e, 'excepinfo', [None,None,None,None,None,None])[2] if getattr(e, 'excepinfo', None) else str(e)
                self.connection_error = f"Remote WMI Connection COM Error (no explicit creds): HRESULT: {err_hresult}, Source: {err_source}, Description: {err_desc}"
                logger.error(f"{self.connection_error} for {self.target_system}", exc_info=True)
            except Exception as e:
                self.connection_error = f"Unexpected error during remote WMI connection (no explicit creds) to {self.target_system}: {str(e)}"
                logger.error(self.connection_error, exc_info=True)

    def query_wmi_class(self, wmi_class_name: str, properties: Optional[List[str]] = None) -> Dict[str, Any]:
        """Queries a WMI class and returns collected data or error information."""
        should_simulate = FORCE_SIMULATE_ALL_WMI or self.force_simulate_this_target
        if not self.is_local and SIMULATE_REMOTE_WMI_IF_NO_WIN_APIS and not WIN_APIS_AVAILABLE:
            should_simulate = True
        
        if self.connection_error and not self.is_local : 
             should_simulate = True 
             logger.warning(f"WMI Connection Error previously occurred for {self.target_system} ('{self.connection_error}'), will simulate WMI class {wmi_class_name}.")

        if should_simulate:
            logger.warning(f"WMI Query: Simulating for {wmi_class_name} on {self.target_system}.")
            sim_data = {}
            if wmi_class_name == "Win32_ComputerSystem":
                sim_data = {"Name": self.target_system, "Manufacturer": "SimuCorp", "Model": "VirtualSystem"}
            elif wmi_class_name == "Win32_OperatingSystem":
                sim_data = {"Caption": f"Simulated OS for {self.target_system}", "Version": "10.0.SIMULATED", "OSArchitecture": "64-bit (Simulated)"}
            else:
                sim_data = {f"SimulatedProperty": f"SimulatedValue for {wmi_class_name}"}
            return {"status": "collected", "count": 1, "data": [sim_data]}

        if not self.wmi_service: 
            logger.error(f"WMI service not connected for {self.target_system}. Cannot query {wmi_class_name}. Connection Error: {self.connection_error}")
            return {"status": "error_connection", "count": 0, "error": self.connection_error or "WMI service not available (connection object is None)."}

        logger.debug(f"Querying WMI class '{wmi_class_name}' on {self.target_system}")
        collected_data = []
        try:
            prop_selector = ", ".join(properties) if properties else "*"
            query_string = f"SELECT {prop_selector} FROM {wmi_class_name}"
            logger.debug(f"Executing WMI query: {query_string}")

            wmi_objects = self.wmi_service.ExecQuery(query_string)
            
            item_count = 0
            for item_obj in wmi_objects:
                item_count += 1
                logger.debug(f"  Processing WMI item {item_count} of type {type(item_obj)} for {wmi_class_name}:")
                obj_data = {}
                
                try:
                    if hasattr(item_obj, 'Properties_'):
                        prop_set = item_obj.Properties_
                        logger.debug(f"    Number of properties for this item: {prop_set.Count}")
                        for prop in prop_set:
                            prop_name = prop.Name
                            try:
                                prop_value = prop.Value
                                if hasattr(prop_value, 'SystemTime') or type(prop_value).__name__ == ' তাহলে': 
                                    try:
                                        dt_str = f"{prop_value.Year}-{prop_value.Month:02d}-{prop_value.Day:02d}T{prop_value.Hours:02d}:{prop_value.Minutes:02d}:{prop_value.Seconds:02d}"
                                        obj_data[prop_name] = dt_str
                                    except Exception as e_dt:
                                        logger.warning(f"      Could not parse datetime for {prop_name}: {e_dt}. Using raw value.")
                                        obj_data[prop_name] = str(prop_value) 
                                elif isinstance(prop_value, (list, tuple)) and len(prop_value) > 0 and hasattr(prop_value[0], 'SystemTime'):
                                    obj_data[prop_name] = [str(pv_item) for pv_item in prop_value]
                                elif prop_value is None:
                                    obj_data[prop_name] = None 
                                else:
                                    obj_data[prop_name] = prop_value
                            except pythoncom.com_error as e_prop:
                                logger.warning(f"      COM Error accessing property '{prop_name}' for {wmi_class_name} on {self.target_system}: {e_prop.args[0]}", exc_info=False)
                                obj_data[prop_name] = f"Error accessing property: {e_prop.args[0]}"
                            except Exception as e_prop_generic:
                                logger.warning(f"      Generic error accessing property '{prop_name}' for {wmi_class_name}: {e_prop_generic}", exc_info=False)
                                obj_data[prop_name] = f"Error accessing property (generic)"
                        collected_data.append(obj_data)
                    else: 
                        logger.warning(f"    WMI item for {wmi_class_name} does not have 'Properties_' attribute. Item: {str(item_obj)[:100]}")
                        collected_data.append({"value": str(item_obj)}) 
                except pythoncom.com_error as e_item_access:
                    logger.error(f"    COM error processing WMI item for {wmi_class_name}: {e_item_access}", exc_info=True)
                    collected_data.append({"error_processing_item": str(e_item_access)})
                    continue 
            
            logger.info(f"Successfully queried {wmi_class_name} on {self.target_system}, found {len(collected_data)} items.")
            return {"status": "collected", "count": len(collected_data), "data": collected_data}

        except pythoncom.com_error as e:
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
        logger.debug(f"WMIConnectionWrapper for {self.target_system} closed (service object released).")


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
        
        if self.wmi_wrapper and self.wmi_wrapper.connection_error and not self.is_local : 
             should_simulate = True
             logger.warning(f"Registry Scan: WMI Connection Error for {self.target_system} ('{self.wmi_wrapper.connection_error}'), will simulate registry key '{description}'.")

        if should_simulate:
            logger.warning(f"Registry Scan: Simulating for '{description}' on {self.target_system}.")
            return {"status": "collected", "count": 1, "values": self._get_simulated_registry_value(reg_path_info)}

        if not WIN_APIS_AVAILABLE:
            err_msg = "Registry operations not available on this platform."
            logger.error(f"{err_msg} Cannot scan '{description}' on {self.target_system}.")
            return {"status": "error_platform", "count": 0, "error": err_msg}

        if not reg_path:
            logger.error(f"Registry path not defined for option '{description}'. Skipping.")
            return {"status": "error_config", "count": 0, "error": "Registry path not defined in config."}

        logger.debug(f"Scanning registry: '{base_key_str}\\{reg_path}' for '{description}' on {self.target_system}")
        
        base_key_map = {
            "HKEY_CLASSES_ROOT": winreg.HKEY_CLASSES_ROOT,
            "HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER,
            "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE,
            "HKEY_USERS": winreg.HKEY_USERS,
            "HKEY_CURRENT_CONFIG": winreg.HKEY_CURRENT_CONFIG,
        }
        base_key = base_key_map.get(base_key_str.upper())
        if base_key is None:
            err_msg = f"Invalid base key '{base_key_str}' for '{description}'."
            logger.error(err_msg)
            return {"status": "error_config", "count": 0, "error": err_msg}

        key_handle = None
        try:
            if self.is_local:
                access_flags = winreg.KEY_READ
                key_handle = winreg.OpenKeyEx(base_key, reg_path, 0, access_flags)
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
                            values_data[name] = value
                            logger.debug(f"    Enum value {i}: '{name}' = {str(value)[:100]}")
                            i += 1
                        except OSError: 
                            break
                        except Exception as e_ev: 
                            logger.error(f"    Error enumerating value at index {i} for '{base_key_str}\\{reg_path}': {e_ev}", exc_info=True)
                            values_data[f"Error_Enum_Index_{i}"] = str(e_ev)
                            i += 1 
                
                return {"status": "collected", "count": len(values_data), "values": values_data}

            else: # Remote registry scan
                if not self.wmi_wrapper or not self.wmi_wrapper.wmi_service:
                    err_msg = f"WMI connection not available for remote registry scan of {self.target_system}."
                    logger.error(err_msg)
                    return {"status": "error_connection", "count": 0, "error": err_msg}

                std_reg_prov = None
                try:
                    std_reg_prov = self.wmi_wrapper.wmi_service.Get("StdRegProv=@")
                except pythoncom.com_error as e_get_stdregprov: 
                    logger.error(f"Failed to get StdRegProv object via WMI for {self.target_system}: {e_get_stdregprov}", exc_info=True)
                    return {"status": "error_stdregprov", "count": 0, "error": f"Failed to get StdRegProv: {e_get_stdregprov}"}
                except AttributeError as e_attr_stdregprov: 
                    logger.error(f"AttributeError getting StdRegProv for {self.target_system} (wmi_service might be None or invalid): {e_attr_stdregprov}", exc_info=True)
                    return {"status": "error_stdregprov_attr", "count": 0, "error": f"AttributeError getting StdRegProv: {e_attr_stdregprov}"}


                logger.debug(f"  Got StdRegProv for remote target {self.target_system}")

                hkey_map_stdregprov = {
                    "HKEY_CLASSES_ROOT": 0x80000000,
                    "HKEY_CURRENT_USER": 0x80000001,
                    "HKEY_LOCAL_MACHINE": 0x80000002,
                    "HKEY_USERS": 0x80000003,
                    "HKEY_CURRENT_CONFIG": 0x80000005,
                }
                hDefKey = hkey_map_stdregprov.get(base_key_str.upper())
                if hDefKey is None:
                     return {"status": "error_config", "count": 0, "error": f"Invalid base key '{base_key_str}' for StdRegProv."}

                values_data = {}
                if value_name_to_query: 
                    result = None
                    try:
                        result = std_reg_prov.GetStringValue(hDefKey, reg_path, value_name_to_query)
                        if result is not None and result.ReturnValue == 0:
                            values_data[value_name_to_query] = result.sValue
                            logger.debug(f"    Remote read String value '{value_name_to_query}': {str(result.sValue)[:100]}")
                        else: 
                            result_dword = std_reg_prov.GetDWORDValue(hDefKey, reg_path, value_name_to_query)
                            if result_dword is not None and result_dword.ReturnValue == 0:
                                 values_data[value_name_to_query] = result_dword.uValue
                                 logger.debug(f"    Remote read DWORD value '{value_name_to_query}': {result_dword.uValue}")
                            else: 
                                error_code = result.ReturnValue if result is not None else (result_dword.ReturnValue if result_dword is not None else "Unknown")
                                logger.warning(f"    Remote registry value '{value_name_to_query}' not found or error in '{base_key_str}\\{reg_path}'. ReturnValue: {error_code}")
                                values_data[value_name_to_query] = {"Error": f"Value not found or error (Code: {error_code})"}
                    except pythoncom.com_error as e_reg_val: 
                        logger.warning(f"    COM error getting remote registry value '{value_name_to_query}' from '{base_key_str}\\{reg_path}': {e_reg_val}", exc_info=False)
                        values_data[value_name_to_query] = {"Error": f"COM error getting value (Code: {getattr(e_reg_val, 'hresult', 'N/A')})"}

                else: 
                    result = std_reg_prov.EnumValues(hDefKey, reg_path)
                    if result is not None and result.ReturnValue == 0 and result.sNames is not None:
                        for i, name in enumerate(result.sNames):
                            val_type = result.Types[i] 
                            current_value = None
                            error_in_value = None
                            res_val = None 

                            try:
                                if val_type == 1: 
                                    res_val = std_reg_prov.GetStringValue(hDefKey, reg_path, name)
                                    if res_val.ReturnValue == 0: current_value = res_val.sValue
                                    else: error_in_value = f"Error getting string value (Code: {res_val.ReturnValue})"
                                elif val_type == 4: 
                                    res_val = std_reg_prov.GetDWORDValue(hDefKey, reg_path, name)
                                    if res_val.ReturnValue == 0: current_value = res_val.uValue
                                    else: error_in_value = f"Error getting DWORD value (Code: {res_val.ReturnValue})"
                                elif val_type == 2: 
                                    res_val = std_reg_prov.GetExpandedStringValue(hDefKey, reg_path, name)
                                    if res_val.ReturnValue == 0: current_value = res_val.sValue
                                    else: error_in_value = f"Error getting expanded string value (Code: {res_val.ReturnValue})"
                                elif val_type == 3: 
                                    res_val = std_reg_prov.GetBinaryValue(hDefKey, reg_path, name)
                                    if res_val.ReturnValue == 0: current_value = list(res_val.uValue) 
                                    else: error_in_value = f"Error getting binary value (Code: {res_val.ReturnValue})"
                                elif val_type == 7: 
                                    res_val = std_reg_prov.GetMultiStringValue(hDefKey, reg_path, name)
                                    if res_val.ReturnValue == 0: current_value = list(res_val.sValue) 
                                    else: error_in_value = f"Error getting multi-string value (Code: {res_val.ReturnValue})"
                                else:
                                    error_in_value = f"Unsupported registry value type: {val_type}"
                            except pythoncom.com_error as e_enum_val:
                                error_in_value = f"COM error getting value for '{name}' (Type {val_type}), Code: {getattr(e_enum_val, 'hresult', 'N/A')}"
                                logger.warning(f"    {error_in_value}")
                            
                            if error_in_value:
                                values_data[name] = {"Error": error_in_value}
                            else:
                                values_data[name] = current_value
                            logger.debug(f"    Remote enum value '{name}' (Type {val_type}): {str(current_value)[:100] if not error_in_value else error_in_value}")
                    elif result is not None and result.ReturnValue != 0:
                        logger.error(f"  Failed to enumerate remote registry key '{base_key_str}\\{reg_path}'. ReturnValue: {result.ReturnValue}")
                        return {"status": "error_remote_enum", "count": 0, "error": f"Failed to enumerate remote key (Code: {result.ReturnValue})"}
                    else: 
                        logger.info(f"  No values found or EnumValues returned None for remote key '{base_key_str}\\{reg_path}'.")
                
                return {"status": "collected", "count": len(values_data), "values": values_data}

        except pythoncom.com_error as e_com: 
            err_hresult = getattr(e_com, 'hresult', 'N/A')
            err_source = getattr(e_com, 'excepinfo', [None]*6)[1] if getattr(e_com, 'excepinfo', None) else 'N/A'
            err_desc = getattr(e_com, 'excepinfo', [None]*6)[2] if getattr(e_com, 'excepinfo', None) else str(e_com)
            error_msg = f"COM Error during remote registry operation for '{description}' on {self.target_system}: HRESULT: {hex(err_hresult) if isinstance(err_hresult, int) else err_hresult}, Src: {err_source}, Desc: {err_desc}"
            logger.error(error_msg, exc_info=True)
            return {"status": "error_com", "count": 0, "error": error_msg}
        except FileNotFoundError:
            logger.warning(f"Registry key '{base_key_str}\\{reg_path}' not found for '{description}' on {self.target_system}.")
            return {"status": "error_not_found", "count": 0, "error": "Registry key not found."}
        except PermissionError:
            logger.error(f"Permission denied accessing registry key '{base_key_str}\\{reg_path}' for '{description}' on {self.target_system}.", exc_info=False) 
            return {"status": "error_permission", "count": 0, "error": "Permission denied."}
        except Exception as e:
            error_msg = f"Unexpected error scanning registry for '{description}' on {self.target_system}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {"status": "error_unexpected", "count": 0, "error": error_msg}
        finally:
            if key_handle:
                try:
                    winreg.CloseKey(key_handle)
                except Exception as e_close:
                    logger.warning(f"Error closing registry key handle: {e_close}")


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


    def start_scan_batch(self, scan_config: Optional[Dict[str, Any]] = None) -> bool:
        if self.scan_in_progress:
            self._send_ui_update("Scan already in progress.", "warning")
            return False
        
        if scan_config: 
            self.configure_scan(scan_config)
        
        if not self.scan_config:
            self._send_ui_update("Scan configuration not set. Cannot start scan.", "error")
            return False

        self.scan_in_progress = True
        self.scan_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        self.start_time = datetime.now()
        self.results = {}
        self.report_paths = {} 
        self._send_ui_update(f"Starting scan (ID: {self.scan_id})", "info")

        logger.info(f"ScanOrchestrator USING_FALLBACK_CONFIG_OPTIONS = {USING_FALLBACK_CONFIG_OPTIONS}")
        if not USING_FALLBACK_CONFIG_OPTIONS:
             logger.info(f"ScanOrchestrator confirmed using WMI/REG_OPTIONS imported from src.config.")
        else:
             logger.critical("ScanOrchestrator IS USING FALLBACK/EMPTY WMI/REG_OPTIONS. Scan results will be minimal or incorrect.")
        
        active_wmi_cli_args = [opt.get('cli_arg') for opt in WMI_OPTIONS_FROM_CONFIG.values() if isinstance(opt, dict) and opt.get('cli_arg') in self.scan_config.get("wmi_options", [])]
        active_reg_cli_args = [opt.get('cli_arg') for opt in REG_OPTIONS_FROM_CONFIG.values() if isinstance(opt, dict) and opt.get('cli_arg') in self.scan_config.get("registry_options", [])]
        logger.debug(f"Active WMI_OPTIONS cli_args selected for this scan: {self.scan_config.get('wmi_options', [])}")
        logger.debug(f"Active REG_OPTIONS cli_args selected for this scan: {self.scan_config.get('registry_options', [])}")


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
        for i, target_ip_or_host in enumerate(targets_to_scan):
            self._send_ui_update(f"Processing target {i+1}/{total_targets}: {target_ip_or_host}", "info", target_ip_or_host)
            self.results[target_ip_or_host] = self._process_target(target_ip_or_host)
            if DatabaseService_imported and self.database_service and self.scan_config.get("save_to_database_per_target", False): 
                try:
                    start_timestamp = self.start_time.isoformat() if self.start_time else datetime.now().isoformat()
                    if hasattr(self.database_service, 'add_computer_data') and callable(self.database_service.add_computer_data):
                        self.database_service.add_computer_data(
                            scan_session_id_str=self.scan_id, 
                            target_name=target_ip_or_host,
                            scan_data=self.results[target_ip_or_host],
                            timestamp=datetime.fromisoformat(self.results[target_ip_or_host].get("timestamp", start_timestamp))
                        )
                        self._send_ui_update(f"Saved results for {target_ip_or_host} to database.", "info", target_ip_or_host)
                    else:
                        logger.error("DatabaseService does not have 'add_computer_data' method.")
                except Exception as e_db_target:
                    logger.error(f"Error saving per-target data to DB for {target_ip_or_host}: {e_db_target}", exc_info=True)
                    self._send_ui_update(f"Error saving results for {target_ip_or_host} to database.", "error", target_ip_or_host)


        self.end_time = datetime.now()
        self.scan_in_progress = False
        duration = (self.end_time - self.start_time).total_seconds() if self.start_time and self.end_time else 0
        self._send_ui_update(f"Scan batch completed in {duration:.2f} seconds.", "success")

        self._generate_reports() 
        self._record_scan_history()
        if DatabaseService_imported and self.database_service and self.scan_config.get("save_to_database_on_completion", True): 
             try:
                if hasattr(self.database_service, 'add_scan_session') and callable(self.database_service.add_scan_session):
                    db_session_id = self.database_service.add_scan_session(
                        name=self.scan_config.get("output_filename", f"Scan_{self.scan_id}"),
                        description=f"Scan for targets: {', '.join(targets_to_scan)}",
                        target_count=total_targets,
                        success_count=sum(1 for d in self.results.values() if not d.get("errors") and d.get("wmi_data")), 
                        error_count=sum(1 for d in self.results.values() if d.get("errors") or not d.get("wmi_data")),
                        duration_seconds=int(duration),
                        configuration=self.scan_config, 
                        scan_data_summary = self.results 
                    )
                    if db_session_id:
                        self._send_ui_update(f"Full scan results (Session ID: {db_session_id}) saved to database.", "info")
                    else:
                        self._send_ui_update(f"Failed to save full scan results to database (add_scan_session returned None).", "error")
                else: # This is the path taken if add_scan_session is missing
                    logger.error("DatabaseService does not have 'add_scan_session' method. Cannot save scan session to DB.")
                    self._send_ui_update(f"Failed to save full scan results to database (DatabaseService.add_scan_session method missing).", "error")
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
                target_results["errors"].append(f"WMI Connection Error: {wmi_conn.connection_error}")
                logger.warning(f"WMI connection to remote target {target_ip_or_host} failed. WMI data for this target will be simulated if simulation is enabled.")
            
            selected_wmi_cli_args = self.scan_config.get("wmi_options", [])
            logger.debug(f"Processing WMI for {target_ip_or_host}. Selected CLI args: {selected_wmi_cli_args}")
            if selected_wmi_cli_args:
                for i, target_cli_arg in enumerate(selected_wmi_cli_args):
                    logger.debug(f"  WMI Lookup: Target cli_arg='{target_cli_arg}' (Item {i+1}/{len(selected_wmi_cli_args)})")
                    wmi_option_details = None
                    for opt_key, opt_val in WMI_OPTIONS_FROM_CONFIG.items():
                        if isinstance(opt_val, dict) and opt_val.get('cli_arg') == target_cli_arg:
                            wmi_option_details = opt_val
                            logger.debug(f"    Found match for WMI cli_arg '{target_cli_arg}' with config option key '{opt_key}'")
                            break
                    
                    if wmi_option_details and "wmi_class" in wmi_option_details:
                        wmi_class_to_query = wmi_option_details["wmi_class"]
                        properties_to_query = wmi_option_details.get("properties") 
                        
                        wmi_data = wmi_conn.query_wmi_class(wmi_class_to_query, properties_to_query)
                        target_results["wmi_data"][target_cli_arg] = wmi_data 
                        if wmi_data.get("status") != "collected":
                            wmi_specific_error = f"WMI {wmi_class_to_query}: {wmi_data.get('error', 'Unknown WMI error')}"
                            if not any(wmi_conn.connection_error in e for e in target_results["errors"] if wmi_conn.connection_error):
                                target_results["errors"].append(wmi_specific_error)
                    else:
                        logger.warning(f"WMI option for cli_arg '{target_cli_arg}' not found or 'wmi_class' missing in WMI_OPTIONS_FROM_CONFIG. Skipping.")
                        target_results["wmi_data"][target_cli_arg] = {"status": "error_config", "error": f"WMI option '{target_cli_arg}' not configured."}
                        target_results["errors"].append(f"WMI option '{target_cli_arg}' not configured.")
            
            selected_reg_cli_args = self.scan_config.get("registry_options", [])
            logger.debug(f"Processing Registry for {target_ip_or_host}. Selected CLI args: {selected_reg_cli_args}")
            if selected_reg_cli_args:
                reg_scanner = RegistryScanner(target_ip_or_host, wmi_conn, REG_OPTIONS_FROM_CONFIG, force_simulate=force_simulate_this_target)
                for i, target_cli_arg in enumerate(selected_reg_cli_args):
                    logger.debug(f"  Registry Lookup: Target cli_arg='{target_cli_arg}' (Item {i+1}/{len(selected_reg_cli_args)})")
                    reg_option_details = None
                    for opt_key, opt_val in REG_OPTIONS_FROM_CONFIG.items():
                        config_dict_cli_arg = opt_val.get('cli_arg') if isinstance(opt_val, dict) else None
                        if config_dict_cli_arg == target_cli_arg: 
                            reg_option_details = opt_val
                            logger.debug(f"    Found match for Registry cli_arg '{target_cli_arg}' with config_option_key '{opt_key}'")
                            break 
                            
                    if reg_option_details:
                        reg_data = reg_scanner.scan_registry_key(reg_option_details)
                        target_results["registry_data"][target_cli_arg] = reg_data 
                        if reg_data.get("status") != "collected":
                            reg_specific_error = f"Registry {reg_option_details.get('description', target_cli_arg)}: {reg_data.get('error', 'Unknown registry error')}"
                            is_wmi_conn_error_already_logged = wmi_conn and wmi_conn.connection_error and not wmi_conn.is_local and \
                                                              any(wmi_conn.connection_error in e for e in target_results["errors"] if isinstance(e, str))
                            if not is_wmi_conn_error_already_logged: 
                                target_results["errors"].append(reg_specific_error)
                    else:
                        err_msg = f"Registry option for cli_arg '{target_cli_arg}' not defined in configuration."
                        logger.warning(err_msg + f" Target: {target_ip_or_host}. Available in config: {[opt.get('cli_arg') for opt in REG_OPTIONS_FROM_CONFIG.values() if isinstance(opt, dict) and 'cli_arg' in opt]}")
                        target_results["registry_data"][target_cli_arg] = {"status": "error_config", "error": err_msg, "count": 0, "values": {}}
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
        """Generates reports based on scan configuration."""
        if not ReportGenerationService_imported or not hasattr(ReportGenerationService, 'generate_consolidated_report'):
            logger.error("ReportGenerationService or its generate_consolidated_report method is not available. Skipping report generation.")
            self.report_paths["error"] = "ReportGenerationService not available."
            return

        output_format_selected = self.scan_config.get("output_format", "json").lower()
        # Use the scan_id for the sub-folder name, ensuring it's filesystem-safe
        scan_id_for_folder = self.scan_id.replace(":", "_").replace("-", "_") if self.scan_id else "unknown_scan"
        
        # Main output directory from config (e.g., "output_files")
        base_output_dir = self.scan_config.get("output_dir", DEFAULT_SCAN_CONFIG_FROM_CONFIG.get("output_dir", "output_files"))
        
        # Scan-specific sub-directory
        scan_specific_output_dir = os.path.join(base_output_dir, scan_id_for_folder)
        try:
            os.makedirs(scan_specific_output_dir, exist_ok=True)
            logger.info(f"Ensured scan-specific output directory exists: {scan_specific_output_dir}")
        except Exception as e_mkdir:
            logger.error(f"Failed to create scan-specific output directory '{scan_specific_output_dir}': {e_mkdir}. Reports will be saved to base output directory '{base_output_dir}'.", exc_info=True)
            scan_specific_output_dir = base_output_dir # Fallback to base output dir

        output_filename_base_config = self.scan_config.get("output_filename", "scan_report")
        
        # 1. Always save the consolidated raw JSON (cli_arg keyed)
        # This file contains all targets, with data keyed by the cli_args from config.
        # It will go into the scan-specific folder.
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

        # 2. Generate per-target files in the user-selected format
        logger.info(f"Generating per-target reports in {output_format_selected.upper()} format into folder: {scan_specific_output_dir}")
        per_target_report_files_generated = []

        if not self.results:
            logger.warning("No scan results available to generate per-target reports.")
            self._send_ui_update("No scan results to generate per-target reports.", "warning")
            self.report_paths[output_format_selected] = "No results to generate per-target files."
            return

        for target_name, raw_cli_data_for_target in self.results.items():
            safe_target_name = target_name.replace('.', '_').replace(':', '-').replace('\\', '_').replace('/', '_')
            per_target_filename_base = f"{output_filename_base_config}_{safe_target_name}" # Timestamp is already part of scan_id_for_folder
            
            try:
                detailed_data_for_target_report = _transform_single_target_results_to_detailed_format(
                    target_name, 
                    raw_cli_data_for_target 
                )
            except Exception as e_transform:
                logger.error(f"Failed to transform data for target {target_name} for reporting: {e_transform}", exc_info=True)
                self._send_ui_update(f"Error transforming data for {target_name}, cannot generate its {output_format_selected.upper()} report.", "error", target_name)
                per_target_report_files_generated.append(f"Error transforming data for {target_name}")
                continue 

            generated_path = ReportGenerationService.generate_consolidated_report(
                scan_data=detailed_data_for_target_report, 
                format_type=output_format_selected,
                base_filename=per_target_filename_base, 
                output_directory=scan_specific_output_dir # Use the scan-specific folder
            )
            
            if generated_path:
                per_target_report_files_generated.append(generated_path)
                logger.info(f"Generated {output_format_selected.upper()} report for target {target_name} at: {generated_path}")
                self._send_ui_update(f"{output_format_selected.upper()} report for {target_name} saved: {os.path.basename(generated_path)}", "info", target_name)
            else:
                logger.error(f"Failed to generate {output_format_selected.upper()} report for target {target_name}.")
                self._send_ui_update(f"Failed to generate {output_format_selected.upper()} report for {target_name}.", "error", target_name)
                per_target_report_files_generated.append(f"Failed for {target_name}")

        if per_target_report_files_generated:
            self.report_paths[output_format_selected] = per_target_report_files_generated 
        else:
            self.report_paths[output_format_selected] = f"No {output_format_selected.upper()} files generated for individual targets."
            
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
                "successful_targets": sum(1 for r_data in self.results.values() if not r_data.get("errors")),
                "targets_with_errors": sum(1 for r_data in self.results.values() if r_data.get("errors"))
            }

            record = {"scan_id": self.scan_id, 
                      "timestamp": self.start_time.isoformat() if self.start_time else datetime.now().isoformat(),
                      "duration_seconds": (self.end_time - self.start_time).total_seconds() if self.start_time and self.end_time else 0,
                      "configuration": cfg_for_history, 
                      "report_paths": self.report_paths, 
                      "output_format":cfg_for_history.get('output_format','json'),
                      "results_summary":res_sum}
            
            if callable(self.history_manager.record_scan):
                if self.history_manager.record_scan(record): 
                    logger.info(f"Scan {self.scan_id} recorded.")
                else: 
                    logger.error(f"Failed to record scan {self.scan_id}.")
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
        "output_dir": "test_output_orchestrator"
    }
    logger.debug(f"Test Case 1 Config: {test_config_local}")
    orchestrator.start_scan_batch(test_config_local)
    local_results = orchestrator.get_results()
    logger.info(f"Local Scan Results (first target): {list(local_results.values())[0] if local_results else 'No results'}")
    logger.info(f"Local Scan Stats: {orchestrator.get_scan_stats()}")

    if credential_manager_imported and hasattr(credential_manager, 'set_credentials'):
        credential_manager.set_credentials("TESTDOMAIN\\testuser", "testpass")
        
        logger.info("\n--- Test Case 2: Remote Scan (e.g., 192.168.1.250 - likely simulated) ---")
        test_config_remote = {
            "scan_local_machine": False,
            "scan_remote_machines": True,
            "targets": ["192.168.1.250", "another.fake.host"], 
            "credentials": credential_manager.get_credentials(), 
            "wmi_options": [WMI_OPTIONS_FROM_CONFIG[k]['cli_arg'] for k in ['computer_system'] if k in WMI_OPTIONS_FROM_CONFIG and isinstance(WMI_OPTIONS_FROM_CONFIG.get(k), dict) and 'cli_arg' in WMI_OPTIONS_FROM_CONFIG[k]],
            "registry_options": [], 
            "output_format": "xml", 
            "output_filename": "test_remote_scan_report",
            "output_dir": "test_output_orchestrator"
        }
        logger.debug(f"Test Case 2 Config: {test_config_remote}")
        orchestrator.start_scan_batch(test_config_remote)
        remote_results = orchestrator.get_results()
        logger.info(f"Remote Scan Results (first target): {list(remote_results.values())[0] if remote_results and '192.168.1.250' in remote_results else 'No results for 192.168.1.250'}")
        logger.info(f"Remote Scan Stats: {orchestrator.get_scan_stats()}")
    else:
        logger.warning("Skipping remote scan test case as credential_manager or set_credentials is not available.")

    logger.info("--- Direct execution test finished ---")