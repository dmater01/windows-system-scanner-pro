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
try:
    import src.config as cfg_module 
    logger_sys_path.info(f"Attempted to import src.config. Module object: {cfg_module}")
    if hasattr(cfg_module, '__file__') and cfg_module.__file__: 
        logger_sys_path.info(f"src.config successfully imported from: {cfg_module.__file__}")
    else:
        logger_sys_path.warning("src.config imported, but __file__ attribute not found or is None.")
    
    from src.config import WMI_OPTIONS, REG_OPTIONS, DEFAULT_SCAN_CONFIG 
    logger_main_init_config = logging.getLogger("windows_scanner") 
    logger_main_init_config.info(f"Successfully imported WMI/REG_OPTIONS from src.config.")
    USING_FALLBACK_CONFIG_OPTIONS = False
except ImportError as e_import_config:
    if not logging.getLogger().hasHandlers(): 
        logging.basicConfig(level=logging.DEBUG) 
    logger_fallback_config = logging.getLogger("scan_orchestrator_fallback_config")
    logger_fallback_config.error(f"CRITICAL IMPORT ERROR (CONFIG): Could not import from src.config: {e_import_config}. Fallback WMI/REG_OPTIONS will be used.", exc_info=True)
    USING_FALLBACK_CONFIG_OPTIONS = True
    
    if 'WMI_OPTIONS' not in globals(): 
        WMI_OPTIONS = {
            "computer_system": {"description": "Computer System Information", "wmi_class": "Win32_ComputerSystem", "cli_arg": "s", "default_enabled": True},
            "operating_system": {"description": "Operating System Details", "wmi_class": "Win32_OperatingSystem", "cli_arg": "o", "default_enabled": True},
            "processor": {"description": "CPU Information", "wmi_class": "Win32_Processor", "cli_arg": "p", "default_enabled": True},
            "physical_memory": {"description": "Physical Memory (RAM)", "wmi_class": "Win32_PhysicalMemory", "cli_arg": "m", "default_enabled": True},
            "disk_drives": {"description": "Disk Drives", "wmi_class": "Win32_DiskDrive", "cli_arg": "d", "default_enabled": True},
            "logical_disks": {"description": "Logical Disks", "wmi_class": "Win32_LogicalDisk", "cli_arg": "l", "default_enabled": True},
            "network_adapters": {"description": "Network Adapters", "wmi_class": "Win32_NetworkAdapter", "cli_arg": "n", "default_enabled": True},
            "network_config": {"description": "Network Configuration", "wmi_class": "Win32_NetworkAdapterConfiguration", "cli_arg": "c", "default_enabled": True},
            "bios": {"description": "BIOS Information", "wmi_class": "Win32_BIOS", "cli_arg": "b", "default_enabled": False},
            "installed_software": {"description": "Installed Software (Win32_Product - slow)", "wmi_class": "Win32_Product", "cli_arg": "a", "default_enabled": False},
            "startup_commands": {"description": "Startup Commands", "wmi_class": "Win32_StartupCommand", "cli_arg": "u_startup", "default_enabled": False},
            "services": {"description": "Windows Services", "wmi_class": "Win32_Service", "cli_arg": "v_services", "default_enabled": False},
            "processes": {"description": "Running Processes", "wmi_class": "Win32_Process", "cli_arg": "r_proc", "default_enabled": False},
            "user_accounts": {"description": "User Accounts", "wmi_class": "Win32_UserAccount", "cli_arg": "u_users", "default_enabled": False},
            "shared_resources": {"description": "Shared Resources", "wmi_class": "Win32_Share", "cli_arg": "h_shares", "default_enabled": False},
            "environment_vars": {"description": "Environment Variables", "wmi_class": "Win32_Environment", "cli_arg": "e_env", "default_enabled": False},
            "security_setting": {"description": "Security Settings (May require admin)", "wmi_class": "Win32_SecuritySetting", "cli_arg": "y_sec", "default_enabled": False},
            "event_logs": {"description": "Event Logs Files", "wmi_class": "Win32_NTEventlogFile", "cli_arg": "g_logs", "default_enabled": False},
            "time_zone": {"description": "Time Zone Settings", "wmi_class": "Win32_TimeZone", "cli_arg": "t_zone", "default_enabled": False}
        }
        logger_fallback_config.info("Using comprehensive fallback WMI_OPTIONS.")
    if 'REG_OPTIONS' not in globals():
        REG_OPTIONS = { 
            "windows_version": {"description": "Windows Version Information", "base_key": "HKLM", "reg_path": r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "cli_arg": "winver", "default_enabled": True},
            "installed_programs_uninstall": {"description": "Installed Programs (Uninstall)", "base_key": "HKLM", "reg_path": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", "cli_arg": "uninstall", "default_enabled": True},
            "startup_items_hklm_run": {"description": "Startup Items (HKLM Run)", "base_key": "HKLM", "reg_path": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "cli_arg": "hklm_run", "default_enabled": True},
            "startup_items_hkcu_run": {"description": "Startup Items (HKCU Run)", "base_key": "HKCU", "reg_path": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "cli_arg": "hkcu_run", "default_enabled": False},
            "environment_vars_system": {"description": "System Environment Variables", "base_key": "HKLM", "reg_path": r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment", "cli_arg": "env_sys", "default_enabled": False},
            "network_interfaces_tcpip": {"description": "Network Interfaces (TCPIP)", "base_key": "HKLM", "reg_path": r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces", "cli_arg": "netif", "default_enabled": False},
            "network_parameters_tcpip": {"description": "Network Parameters (TCPIP)", "base_key": "HKLM", "reg_path": r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters", "cli_arg": "netparams", "default_enabled": False},
            "installed_drivers_system": {"description": "Installed Drivers (Services)", "base_key": "HKLM", "reg_path": r"SYSTEM\CurrentControlSet\Services", "cli_arg": "drivers", "default_enabled": False},
            "hardware_profiles_system": {"description": "Hardware Profiles", "base_key": "HKLM", "reg_path": r"SYSTEM\CurrentControlSet\Hardware Profiles", "cli_arg": "hwprofiles", "default_enabled": False},
            "internet_settings_current_user": {"description": "Internet Settings (HKCU)", "base_key": "HKCU", "reg_path": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Internet Settings", "cli_arg": "inet_cu", "default_enabled": False},
            "security_providers_system": {"description": "Security Providers", "base_key": "HKLM", "reg_path": r"SYSTEM\CurrentControlSet\Control\SecurityProviders", "cli_arg": "secprov", "default_enabled": False},
            "services_config_system": {"description": "Services Configuration", "base_key": "HKLM", "reg_path": r"SYSTEM\CurrentControlSet\Services", "cli_arg": "services_conf", "default_enabled": False},
            "windows_defender_settings": {"description": "Windows Defender Settings", "base_key": "HKLM", "reg_path": r"SOFTWARE\Microsoft\Windows Defender", "cli_arg": "defender", "default_enabled": False},
            "installed_components_active_setup": {"description": "Installed Components (ActiveSetup)", "base_key": "HKLM", "reg_path": r"SOFTWARE\Microsoft\Active Setup\Installed Components", "cli_arg": "components_as", "default_enabled": False}
        }
        logger_fallback_config.info("Using comprehensive fallback REG_OPTIONS.")
    if 'DEFAULT_SCAN_CONFIG' not in globals(): 
        DEFAULT_SCAN_CONFIG = {"output_dir": "output_files"}

# --- Service Class Imports with Individual Fallbacks ---
try:
    from src.core_logic.reporting import ReportGenerationService
    logging.getLogger("windows_scanner").info("Successfully imported ReportGenerationService.")
except ImportError:
    class ReportGenerationService: 
        @staticmethod
        def generate_report(scan_data, format_type, base_filename, output_directory): 
            logging.getLogger("scan_orchestrator_fallback_services").warning("Using placeholder ReportGenerationService.generate_report")
            return None
        @staticmethod
        def generate_markdown_report_for_computer(computer_name, computer_data, output_directory): 
            logging.getLogger("scan_orchestrator_fallback_services").warning("Using placeholder ReportGenerationService.generate_markdown_report_for_computer")
            return None
    logging.getLogger("scan_orchestrator_fallback_services").warning("Failed to import ReportGenerationService from src.core_logic.reporting. Using placeholder.")

try:
    from src.core_logic.scan_history import ScanHistoryManager
    logging.getLogger("windows_scanner").info("Successfully imported ScanHistoryManager.")
except ImportError:
    class ScanHistoryManager:
        def record_scan(self, scan_record): 
            logging.getLogger("scan_orchestrator_fallback_services").warning("Using placeholder ScanHistoryManager.record_scan")
            return None 
    logging.getLogger("scan_orchestrator_fallback_services").warning("Failed to import ScanHistoryManager from src.core_logic.scan_history. Using placeholder.")

try:
    from src.core_logic.database import DatabaseService
    logging.getLogger("windows_scanner").info("Successfully imported DatabaseService.")
except ImportError:
    class DatabaseService:
        @staticmethod
        def store_scan_results(scan_results, scan_config, stats): 
            logging.getLogger("scan_orchestrator_fallback_services").warning("Using placeholder DatabaseService.store_scan_results")
            return None 
    logging.getLogger("scan_orchestrator_fallback_services").warning("Failed to import DatabaseService from src.core_logic.database. Using placeholder.")


if sys.platform == "win32":
    try:
        import win32com.client
        import winreg
        import pythoncom 
    except ImportError:
        logging.getLogger("windows_scanner").error("pywin32 library not found. Real WMI/Registry scanning will fail.")
        win32com = None; winreg = None; pythoncom = None
else: 
    win32com = None; winreg = None; pythoncom = None
    logging.getLogger("windows_scanner").warning("Not running on Windows. WMI/Registry scanning will be simulated.")

logger = logging.getLogger("windows_scanner") 
if not logger.handlers: 
    _ch_main_logger = logging.StreamHandler(sys.stdout)
    _ch_main_logger.setLevel(logging.DEBUG)
    _formatter_main_logger = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(module)s - %(funcName)s - %(lineno)d - %(message)s')
    _ch_main_logger.setFormatter(_formatter_main_logger)
    logger.addHandler(_ch_main_logger)
logger.setLevel(logging.DEBUG) 

if logger.getEffectiveLevel() > logging.DEBUG:
    print(f"CRITICAL LOGGER SETUP ISSUE: The 'windows_scanner' logger's effective level is {logging.getLevelName(logger.getEffectiveLevel())}, which is HIGHER than DEBUG. Detailed debug logs from scan_orchestrator WILL BE SUPPRESSED. Please ensure your logger setup (e.g., in src/core_logic/logger.py or main app entry) sets the level to logging.DEBUG for both the logger AND its handlers.", file=sys.stderr)
    logger.critical(f"CRITICAL LOGGER SETUP ISSUE: Effective level {logging.getLevelName(logger.getEffectiveLevel())} > DEBUG. Fix logger setup.")


def query_wmi_class(wmi_class_name: str, target_machine: str = "localhost", username: Optional[str] = None, password: Optional[str] = None, domain: Optional[str] = None) -> List[Dict[str, Any]]:
    if not win32com or target_machine.lower() != "localhost": 
        logger.warning(f"WMI Query: Simulating for {wmi_class_name} on {target_machine}.")
        if wmi_class_name == "Win32_OperatingSystem": return [{"Caption": f"Simulated OS for {target_machine}", "Version": "10.0.SIMULATED", "OSArchitecture": "64-bit (Simulated)"}]
        if wmi_class_name == "Win32_ComputerSystem": return [{"Name": target_machine.upper(), "Manufacturer": "SimuCorp", "Model": "VirtualSystem"}]
        if wmi_class_name == "Win32_Process": return [{"ProcessId": 123, "Name": "simulated_process.exe", "ExecutablePath": "C:\\sim\\simulated_process.exe"}]
        return [{"SimulatedProperty": f"SimulatedValue for {wmi_class_name}"}]

    results = []
    com_initialized = False
    logger.debug(f"Attempting WMI query for class '{wmi_class_name}' on '{target_machine}'")
    items_collection = None 
    try:
        if pythoncom: pythoncom.CoInitialize(); com_initialized = True
        obj_wmi = win32com.client.GetObject(f"winmgmts:\\\\{target_machine}\\root\\cimv2")
        items_collection = obj_wmi.ExecQuery(f"SELECT * FROM {wmi_class_name}")
        
        num_items_iterated = 0
        num_items_processed_successfully = 0

        if items_collection is not None:
            logger.debug(f"WMI query for {wmi_class_name} returned a collection object of type {type(items_collection)}. Attempting iteration...")
            try:
                item_idx = -1 
                for item_idx, item in enumerate(items_collection): 
                    num_items_iterated += 1
                    instance_dict = {}
                    logger.debug(f"  Processing WMI item {item_idx+1} of type {type(item)} for {wmi_class_name}:")
                    if not hasattr(item, 'Properties_') or item.Properties_ is None: 
                        logger.warning(f"    Item {item_idx} in {wmi_class_name} has no valid Properties_ attribute. Skipping item.")
                        continue
                    
                    prop_count_for_item = 0
                    try: 
                        prop_count_for_item = len(item.Properties_) if item.Properties_ else 0
                    except Exception as e_len_props:
                        logger.warning(f"    Could not get len(item.Properties_) for item {item_idx} in {wmi_class_name}: {e_len_props}")
                    logger.debug(f"    Number of properties for this item: {prop_count_for_item}")

                    if prop_count_for_item > 0:
                        for prop_idx, prop in enumerate(item.Properties_):
                            prop_name = "<ErrorGettingPropName>"
                            try:
                                prop_name = prop.Name 
                                val = prop.Value
                                val_repr = str(val) 
                                if isinstance(val, (str, bytes)): 
                                    max_len = 70
                                    if len(val_repr) > max_len: val_repr = val_repr[:max_len] + "..."
                                if isinstance(val, bytes): 
                                    val_repr = f"<bytes len={len(val)}>" if len(val) > 30 else val.hex()
                                
                                logger.debug(f"      WMI Prop {prop_idx}: '{prop_name}', Type: {type(val)}, IsArray: {prop.IsArray}, RawValueSample: {val_repr}")
                                
                                if val is None: instance_dict[prop_name] = None; continue
                                if prop.IsArray: 
                                    instance_dict[prop_name] = list(val) if val is not None else []
                                elif isinstance(val, (int, float, bool, str)): 
                                    instance_dict[prop_name] = val
                                elif hasattr(val, 'value') and not callable(val.value): 
                                     instance_dict[prop_name] = str(val.value)
                                else: 
                                    instance_dict[prop_name] = str(val)
                            except Exception as e_prop:
                                logger.warning(f"    Error converting WMI property '{prop_name}' (Raw Value Type: {type(val) if 'val' in locals() else 'Unknown'}) in '{wmi_class_name}': {e_prop}", exc_info=False)
                                instance_dict[prop_name] = f"<ConversionError>"
                    
                    if instance_dict:
                        logger.debug(f"  Populated instance_dict for WMI item {item_idx} with keys: {list(instance_dict.keys())}")
                        results.append(instance_dict)
                        num_items_processed_successfully += 1
                    else:
                        logger.debug(f"  Instance_dict for WMI item {item_idx} was empty after property loop for {wmi_class_name}.")
                logger.info(f"WMI {wmi_class_name}: Iterated {num_items_iterated} raw items, successfully processed {num_items_processed_successfully} into results list.")

            except Exception as e_iter: 
                logger.error(f"Error during WMI item iteration for {wmi_class_name} (last item index tried: {item_idx if 'item_idx' in locals() else 'N/A'}): {e_iter}", exc_info=True)
                if not results: 
                    return [{"Error": f"WMI item iteration failed for {wmi_class_name}: {str(e_iter)}"}]
        else:
            logger.warning(f"WMI query for {wmi_class_name} resulted in a None items_collection from ExecQuery.")

    except Exception as e: 
        logger.error(f"WMI GetObject/ExecQuery failed for class '{wmi_class_name}' on '{target_machine}': {e}", exc_info=True)
        return [{"Error": f"WMI Query Init Fail: {wmi_class_name} - {str(e)}"}]
    finally:
        if com_initialized and pythoncom: pythoncom.CoUninitialize()
    
    if num_items_iterated > 0 and num_items_processed_successfully == 0 and not any("Error" in r for r in results):
         logger.warning(f"WMI for {wmi_class_name} iterated {num_items_iterated} raw items, but results list is empty and no errors reported in list. Check property extraction logic and DEBUG logs.")
    return results

REG_HIVES = {
    "HKLM": winreg.HKEY_LOCAL_MACHINE if winreg else None, "HKCU": winreg.HKEY_CURRENT_USER if winreg else None,
    "HKCR": winreg.HKEY_CLASSES_ROOT if winreg else None, "HKU": winreg.HKEY_USERS if winreg else None,
    "HKCC": winreg.HKEY_CURRENT_CONFIG if winreg else None,
}

def query_registry_path(base_key_str: str, reg_path: str, target_machine: Optional[str] = None) -> Dict[str, Any]:
    if not winreg or (target_machine and target_machine.lower() != "localhost"):
        logger.warning(f"Registry Query: Simulating for {base_key_str}\\{reg_path} on {target_machine or 'localhost'}.")
        if reg_path == r"SOFTWARE\Microsoft\Windows NT\CurrentVersion": return {"ProductName": "Simulated OS", "CurrentBuild": "SIM99"}
        return {"(Default)": f"Simulated Default for {reg_path}", "SimValue": 123}

    values = {}
    hive = REG_HIVES.get(base_key_str.upper())
    if not hive: return {"Error": f"Invalid hive: {base_key_str}"}
    logger.debug(f"Querying Registry: {base_key_str}\\{reg_path}")

    key_handle_to_close = None
    try:
        key_to_open_with = hive
        if target_machine and target_machine.lower() != "localhost":
            key_handle_to_close = winreg.ConnectRegistry(target_machine, hive)
            key_to_open_with = key_handle_to_close
            logger.info(f"Attempting remote Reg connection to {target_machine} for {base_key_str}\\{reg_path}")

        opened_key = None
        access_options = [winreg.KEY_READ | winreg.KEY_WOW64_64KEY, winreg.KEY_READ | winreg.KEY_WOW64_32KEY, winreg.KEY_READ]
        for access_idx, access in enumerate(access_options):
            try: 
                logger.debug(f"  Trying to open Reg key {reg_path} with access flag index {access_idx} (flag val: {access})")
                opened_key = winreg.OpenKey(key_to_open_with, reg_path, 0, access); 
                logger.debug(f"    Successfully opened Reg key {reg_path} with access flag index {access_idx}")
                break
            except FileNotFoundError: 
                logger.debug(f"    Reg Key {reg_path} not found with access flag index {access_idx}")
                continue
            except Exception as e_open_key: 
                logger.debug(f"    Failed to open Reg key {reg_path} with access flag index {access_idx}: {e_open_key}")
                continue 
        if not opened_key: 
            logger.warning(f"Registry key not found with any access mode: {base_key_str}\\{reg_path}")
            raise FileNotFoundError(f"Registry key not found: {base_key_str}\\{reg_path}")

        with opened_key as key:
            idx = 0
            logger.debug(f"Enumerating values for {base_key_str}\\{reg_path}")
            while True:
                try:
                    name, value, type_id = winreg.EnumValue(key, idx)
                    val_repr_reg = str(value)
                    if isinstance(value, bytes) and len(value) > 30: val_repr_reg = f"<bytes len={len(value)}>"
                    elif isinstance(value, str) and len(value) > 70: val_repr_reg = value[:70] + "..."
                    logger.debug(f"  Found Reg Value: Name='{name}', TypeID={type_id}, RawValueType={type(value)}, RawValueSample={val_repr_reg}")
                    
                    if type_id == winreg.REG_MULTI_SZ:
                        values[name] = [str(s) for s in value if s] if value else []
                    elif isinstance(value, bytes): 
                        try: values[name] = value.decode('utf-8', errors='replace')
                        except UnicodeDecodeError: values[name] = value.hex() 
                    else: values[name] = value 
                    logger.debug(f"    Stored Reg as: '{name}': {values[name]}")
                    idx += 1
                except OSError: break 
                except Exception as e_enum_val: 
                    logger.warning(f"  Error enumerating registry value at index {idx} for {reg_path}: {e_enum_val}")
                    idx +=1 
            try:
                default_val, _ = winreg.QueryValueEx(key, None)
                if default_val is not None: values["(Default)"] = default_val
                logger.debug(f"  Default value for {reg_path}: {values.get('(Default)')}")
            except FileNotFoundError: logger.debug(f"  No default value for {reg_path}.")
            except Exception as e_defval: logger.debug(f"Error getting default value for {reg_path}: {e_defval}")
        logger.info(f"Found {len(values)} values in {base_key_str}\\{reg_path}.")
    except FileNotFoundError: 
        logger.warning(f"Registry path not found during query: {base_key_str}\\{reg_path}")
        return {"Error": f"Path not found: {base_key_str}\\{reg_path}"}
    except PermissionError: 
        logger.warning(f"Permission denied for registry path: {base_key_str}\\{reg_path}")
        return {"Error": f"Permission denied: {base_key_str}\\{reg_path}"}
    except Exception as e:
        logger.error(f"Registry query error for '{base_key_str}\\{reg_path}': {e}", exc_info=True)
        return {"Error": f"Registry Query Fail: {str(e)}"}
    finally:
        if key_handle_to_close:
            try: winreg.CloseKey(key_handle_to_close)
            except: pass
    return values


class ScanOrchestrationService:
    def __init__(self, ui_callback: Optional[Callable] = None):
        self.ui_callback = ui_callback; self.scan_in_progress = False
        self.start_time = None; self.end_time = None; self.current_scan_config = None
        self.results = {}; self.report_paths = {}; self.scan_id = None
        self.history_manager = ScanHistoryManager() 
        logger.info("ScanOrchestrationService initialized (real data query, improved fallbacks, AGGRESSIVE LOGGING).")
        
    def _update_ui(self, m: str, l: str = "info", t: Optional[str] = None):
        if self.ui_callback:
            try: self.ui_callback(m, l, t)
            except Exception as e: logger.error(f"UI callback error: {e}")
    
    def start_scan_batch(self, scan_config: Dict[str, Any]) -> bool:
        if self.scan_in_progress: logger.warning("Scan already in progress."); return False
        self.scan_in_progress = True; self.start_time = datetime.now(); self.results = {}
        self.current_scan_config = scan_config; self.report_paths = {}
        self.scan_id = f"{self.start_time:%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:8]}"
        
        logger.info(f"ScanOrchestrator USING_FALLBACK_CONFIG_OPTIONS = {USING_FALLBACK_CONFIG_OPTIONS}")
        active_wmi_options_source = WMI_OPTIONS
        active_reg_options_source = REG_OPTIONS
        if USING_FALLBACK_CONFIG_OPTIONS: 
            logger.critical("CRITICAL FALLBACK USAGE (WMI/REG_OPTIONS): ScanOrchestrator is using its internal FALLBACK WMI/REG_OPTIONS due to an import error from src.config. This is a major cause of 'Unknown option' errors if GUI selections rely on src.config definitions not present in these fallbacks.")
        else:
            logger.info("ScanOrchestrator confirmed using WMI/REG_OPTIONS imported from src.config.")
        
        logger.debug(f"Active WMI_OPTIONS cli_args being used by orchestrator: {[opt.get('cli_arg') for opt_name, opt in active_wmi_options_source.items()]}")
        logger.debug(f"Active REG_OPTIONS cli_args being used by orchestrator: {[opt.get('cli_arg') for opt_name, opt in active_reg_options_source.items()]}")

        try:
            logger.info(f"Starting scan (ID: {self.scan_id})")
            self._update_ui(f"Scan (ID: {self.scan_id}) started: {self.start_time:%Y-%m-%d %H:%M:%S}")
            
            targets = [*(["localhost"] if scan_config.get('scan_local_machine') else []),
                       *(scan_config.get('targets', []) if scan_config.get('scan_remote_machines') else [])]
            if not targets: self._update_ui("No targets.", "warning"); self.scan_in_progress=False; return False

            self._update_ui(f"Processing {len(targets)} target(s)...", "info")
            for i, host in enumerate(targets, 1): self._process_target(host, scan_config, i, len(targets))
            
            self.end_time = datetime.now()
            duration = (self.end_time - self.start_time).total_seconds()
            self._update_ui(f"Scan batch completed in {duration:.2f}s", "success")
            self._generate_reports(); self._record_scan_history()
            return True
        except Exception as e:
            logger.error(f"Scan batch error (ID: {self.scan_id}): {e}", exc_info=True)
            self._update_ui(f"Critical scan error: {e}", "error")
            return False
        finally: self.scan_in_progress = False
    
    def _process_target(self, target: str, scan_cfg: Dict[str, Any], cur_idx: int, tot_tgts: int) -> bool:
        try:
            self._update_ui(f"Target {cur_idx}/{tot_tgts}: {target}", "info", target)
            creds = scan_cfg.get('credentials', {}); user = creds.get("username")
            
            wmi_args_from_gui = scan_cfg.get('wmi_options', [])
            reg_args_from_gui = scan_cfg.get('registry_options', [])
            wmi_data = {}; reg_data = {}; errors = []

            if wmi_args_from_gui:
                self._update_ui(f"WMI for {target} ({len(wmi_args_from_gui)} items)", "info", target)
                current_wmi_options_dict = WMI_OPTIONS 
                for arg_idx, arg_to_find in enumerate(wmi_args_from_gui):
                    logger.debug(f"  WMI Lookup: Target cli_arg='{arg_to_find}' (Item {arg_idx+1}/{len(wmi_args_from_gui)})")
                    opt_found_wmi = None
                    for config_key, config_option in current_wmi_options_dict.items():
                        dict_cli_arg = config_option.get('cli_arg')
                        if dict_cli_arg is not None and str(dict_cli_arg).strip() == str(arg_to_find).strip(): 
                            opt_found_wmi = config_option
                            logger.debug(f"    Found match for WMI cli_arg '{arg_to_find}' with config option key '{config_key}'")
                            break
                    
                    if opt_found_wmi and 'wmi_class' in opt_found_wmi:
                        wmi_res = query_wmi_class(opt_found_wmi['wmi_class'], target, user, creds.get("password"), creds.get("domain"))
                        status = "error" if wmi_res and isinstance(wmi_res[0], dict) and "Error" in wmi_res[0] else "collected"
                        if status == "error": errors.append(f"WMI {opt_found_wmi['wmi_class']}: {wmi_res[0]['Error']}")
                        wmi_data[arg_to_find] = {"status": status, "count": len(wmi_res) if status=="collected" else 0, "data": wmi_res if status=="collected" else []}
                    else: 
                        wmi_data[arg_to_find] = {"status":"error_unknown_option","count":0,"data":[]}; errors.append(f"Unknown WMI option: '{arg_to_find}'")
                        logger.warning(f"Unknown WMI cli_arg '{arg_to_find}' for target '{target}'. Searched in WMI_OPTIONS. Available cli_args: {[o.get('cli_arg') for o_name, o in current_wmi_options_dict.items()]}")
            
            if reg_args_from_gui:
                self._update_ui(f"Registry for {target} ({len(reg_args_from_gui)} items)", "info", target)
                current_reg_options_dict = REG_OPTIONS
                for arg_idx, arg_to_find in enumerate(reg_args_from_gui):
                    logger.debug(f"  Registry Lookup: Target cli_arg={repr(arg_to_find)} (Item {arg_idx+1}/{len(reg_args_from_gui)})")
                    opt_found_reg = None
                    for config_key, config_option in current_reg_options_dict.items():
                        dict_cli_arg = config_option.get('cli_arg')
                        logger.debug(f"    REG COMPARE LOOP: target_arg={repr(arg_to_find)} (type {type(arg_to_find)}) WITH config_dict_cli_arg={repr(dict_cli_arg)} (type {type(dict_cli_arg)}) from config_option_key '{config_key}'")
                        if dict_cli_arg is not None and str(dict_cli_arg).strip() == str(arg_to_find).strip(): 
                            opt_found_reg = config_option
                            logger.debug(f"    Found match for Registry cli_arg '{arg_to_find}' with config_option_key '{config_key}'")
                            break
                    
                    if opt_found_reg and 'reg_path' in opt_found_reg and 'base_key' in opt_found_reg:
                        reg_res = query_registry_path(opt_found_reg['base_key'], opt_found_reg['reg_path'], target)
                        status = "error" if isinstance(reg_res, dict) and "Error" in reg_res else "collected"
                        if status == "error": errors.append(f"Reg {opt_found_reg['base_key']}\\{opt_found_reg['reg_path']}: {reg_res['Error']}")
                        count = len(reg_res) if status == "collected" else 0 
                        reg_data[arg_to_find] = {"status":status, "count":count, "values":reg_res if status=="collected" else {"Error": reg_res.get("Error", "Unknown registry error")}}
                    else: 
                        reg_data[arg_to_find] = {"status":"error_unknown_option","count":0,"values":{}}; errors.append(f"Unknown Registry option: '{arg_to_find}'")
                        logger.warning(f"Unknown Registry cli_arg '{arg_to_find}' for target '{target}'. Searched in REG_OPTIONS. Available cli_args: {[o.get('cli_arg') for o_name, o in current_reg_options_dict.items()]}")
            
            self.results[target] = {"target":target, "timestamp":datetime.now().isoformat(), "wmi_data":wmi_data, "registry_data":reg_data, "errors":errors}
            status_msg = "ok" if not errors else f"{len(errors)} error(s)"
            self._update_ui(f"{target} scan: {status_msg}", "success" if not errors else "warning", target)
            return True
        except Exception as e:
            err_msg = f"Target {target} processing error: {e}"
            logger.error(err_msg, exc_info=True); self._update_ui(err_msg, "error", target)
            self.results[target] = {"target":target, "timestamp":datetime.now().isoformat(), "errors":[f"Overall error: {e}"]}
            return False
    
    def get_results(self) -> Dict[str, Any]: return self.results
    def is_scan_in_progress(self) -> bool: return self.scan_in_progress
    
    def _generate_reports(self) -> None: 
        if not self.current_scan_config or not self.results: return
        cfg = self.current_scan_config; fmt = cfg.get('output_format','json')
        fname = cfg.get('output_filename','scan_report'); out_dir = cfg.get('output_dir', DEFAULT_SCAN_CONFIG.get('output_dir','output_files'))
        ts = self.start_time.strftime('%Y%m%d_%H%M%S') if self.start_time else uuid.uuid4().hex[:6]
        fpath = os.path.join(out_dir, f"{fname}_{ts}.{fmt}")
        os.makedirs(out_dir, exist_ok=True)
        
        if fmt == 'json':
            initial_json_written_successfully = False
            try:
                with open(fpath, 'w') as f_orch_json:
                    json.dump(self.results, f_orch_json, indent=4) 
                logger.info(f"Orchestrator saved initial JSON (cli_arg keyed) to {fpath} for GUI transformation.")
                self.report_paths[fmt] = fpath 
                self._update_ui(f"Initial JSON report saved by orchestrator: {os.path.basename(fpath)}", "info")
                initial_json_written_successfully = True
            except TypeError as e_type_dump:
                logger.error(f"Orchestrator: TypeError during json.dump to {fpath}. Data may not be serializable: {e_type_dump}", exc_info=True)
                self._update_ui(f"Error: Orchestrator data for JSON report is not serializable. Check logs.", "error")
            except Exception as e_json_dump:
                logger.error(f"Orchestrator: Failed to dump initial JSON to {fpath}: {e_json_dump}", exc_info=True)
                self._update_ui(f"Error saving initial JSON by orchestrator: {e_json_dump}", "error")
            
            if not initial_json_written_successfully:
                 logger.warning(f"Orchestrator FAILED to save initial JSON to {fpath}. GUI will use its fallback path if it needs to create a JSON file.")
                 if fmt in self.report_paths: del self.report_paths[fmt] 
        
    def get_report_paths(self) -> Dict[str, Union[str, List[str]]]: return self.report_paths.copy()

    def _record_scan_history(self) -> None: 
        if not all([self.scan_id, self.current_scan_config, self.start_time, self.results]): return
        try:
            stats = self.get_scan_stats()
            cfg_for_history = self.current_scan_config if self.current_scan_config else {}
            s_cfg = {k:v for k,v in cfg_for_history.items() if k!='credentials'}
            
            res_sum = {t:{"status":"ok" if not d.get("errors") else "error", "err_cnt":len(d.get("errors",[])),
                           "wmi":len(d.get("wmi_data",{})), "reg":len(d.get("registry_data",{}))} 
                       for t,d in self.results.items()}
            rec = {"scan_id":self.scan_id, "timestamp":self.start_time.isoformat(), 
                   "duration_seconds":stats.get("duration_seconds",0), "config":s_cfg,
                   "targets":{"total":stats.get("target_count",0), "successful":stats.get("success_count",0),
                              "failed":stats.get("error_count",0), "target_list":list(self.results.keys())},
                   "report_paths":self.report_paths, 
                   "output_format":cfg_for_history.get('output_format','json'),
                   "results_summary":res_sum}
            if hasattr(self.history_manager, 'record_scan') and callable(self.history_manager.record_scan):
                if self.history_manager.record_scan(rec): logger.info(f"Scan {self.scan_id} recorded.")
                else: logger.error(f"Failed to record scan {self.scan_id}.")
            else:
                logger.warning("HistoryManager or record_scan method not available. Skipping history.")
        except Exception as e: logger.error(f"History recording error: {e}", exc_info=True)

    def get_scan_stats(self) -> Dict[str, Any]: 
        if not self.start_time: return {"status": "No scan run"}
        status = "In progress" if self.scan_in_progress else "Completed"
        stats = {"scan_id":self.scan_id, "status":status, 
                 "start_time":self.start_time.isoformat() if self.start_time else None,
                 "end_time":self.end_time.isoformat() if self.end_time else None,
                 "target_count":len(self.results),
                 "success_count":sum(1 for d in self.results.values() if not d.get("errors")),
                 "error_count":sum(1 for d in self.results.values() if d.get("errors")),
                 "report_paths":self.get_report_paths()}
        if self.end_time and self.start_time: stats["duration_seconds"] = (self.end_time - self.start_time).total_seconds()
        return stats

