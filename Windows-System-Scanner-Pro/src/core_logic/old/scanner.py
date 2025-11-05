"""
Scanner Module for Windows System Scanner Pro

*** DEPRECATED MODULE ***
This module is deprecated. Please use scan_orchestrator.py for core scanning functionality.
It is preserved for potential review or utility function salvage but should not be actively used.
*** DEPRECATED MODULE ***

This module contains the core scanning functionality, leveraging WMI,
Registry access, and other Windows-specific APIs to collect system information.
"""

from typing import Dict, Any, List, Optional
import logging
# import wmi # Commented out as core logic is deprecated
# import winreg # Commented out as core logic is deprecated
import platform
import json
import os
from datetime import datetime

# Get the configured logger
logger = logging.getLogger("windows_scanner")

class SystemScanner:
    """
    *** DEPRECATED CLASS ***
    This class is deprecated. Please use ScanOrchestrationService from scan_orchestrator.py.
    *** DEPRECATED CLASS ***

    Main scanner class that provides methods for scanning various aspects
    of a Windows system.
    """

    def __init__(self, local_machine: bool = True, remote_machine: str = None,
                credentials: Optional[Dict[str, str]] = None):
        """
        Initialize the scanner.

        Args:
            local_machine: Whether to scan the local machine or not
            remote_machine: Remote machine name if not scanning local machine
            credentials: Dictionary containing username and password for remote access
        """
        logger.warning("SystemScanner class is DEPRECATED. Use ScanOrchestrationService.")
        self.local_machine = local_machine
        self.remote_machine = remote_machine
        self.credentials = credentials
        self.wmi_connection = None
        self.scan_results = {}

        # # Initialize WMI connection - LOGIC COMMENTED OUT
        # try:
        # if local_machine:
        # self.wmi_connection = wmi.WMI()
        # logger.info("WMI connection established to local machine")
        # elif remote_machine and credentials:
        # username = credentials.get('username', '')
        # password = credentials.get('password', '')
        # self.wmi_connection = wmi.WMI(remote_machine, user=username, password=password)
        # logger.info(f"WMI connection established to remote machine: {remote_machine}")
        # else:
        # logger.error("Invalid scanner configuration: Need either local_machine=True or "
        # "remote_machine and credentials provided")
        # except Exception as e:
        # logger.error(f"Failed to initialize WMI connection: {e}", exc_info=True)
        # raise
        logger.debug("SystemScanner (Deprecated) __init__ called.")

    def scan_wmi_class(self, wmi_class: str) -> List[Dict[str, Any]]:
        """
        Scan a specific WMI class and return the results.

        Args:
            wmi_class: The WMI class to query

        Returns:
            List of dictionaries containing the properties of each instance
        """
        logger.warning(f"SystemScanner.scan_wmi_class (Deprecated) called for {wmi_class}. Returning empty list.")
        # results = []
        # try:
        # if not self.wmi_connection:
        # logger.error("No WMI connection available")
        # return results
        #
        # # Execute the WMI query
        #     wmi_objects = self.wmi_connection.query(f"SELECT * FROM {wmi_class}")
        #
        # # Convert WMI objects to serializable dictionaries
        # for obj in wmi_objects:
        # properties = {}
        # for prop in obj.properties:
        # try:
        # # Some properties might not be directly serializable
        #                         value = getattr(obj, prop)
        # # Convert to string if the value is not a basic type
        # if not isinstance(value, (str, int, float, bool, type(None))):
        #                             value = str(value)
        #                         properties[prop] = value
        # except Exception as e:
        # logger.warning(f"Could not get property {prop} from {wmi_class}: {e}")
        #                         properties[prop] = "ERROR: Could not retrieve"
        #                 results.append(properties)
        #
        # logger.info(f"Successfully scanned WMI class: {wmi_class}, found {len(results)} instances")
        # return results
        #
        # except Exception as e:
        #     logger.error(f"Error scanning WMI class {wmi_class}: {e}", exc_info=True)
        # return results
        return []

    def scan_registry(self, reg_path: str, base_key: int = 0) -> Dict[str, Any]: # base_key default changed
        """
        Scan a specific registry path and return the values.

        Args:
            reg_path: Registry path to scan
            base_key: Base registry key (default: HKEY_LOCAL_MACHINE)

        Returns:
            Dictionary containing registry values
        """
        logger.warning(f"SystemScanner.scan_registry (Deprecated) called for {reg_path}. Returning empty dict.")
        # results = {}
        # try:
        # # Open the registry key
        #     registry_key = winreg.OpenKey(base_key, reg_path)
        #
        # # Get information about the key
        # try:
        #         subkey_count, value_count, modified_time = winreg.QueryInfoKey(registry_key)
        #         results["_info"] = {
        # "subkey_count": subkey_count,
        # "value_count": value_count,
        # "last_modified": modified_time
        #         }
        #
        # # Get values
        #         results["values"] = {}
        # for i in range(value_count):
        # try:
        # name, value, val_type = winreg.EnumValue(registry_key, i)
        # # Convert binary data to string representation
        # if isinstance(value, bytes):
        #                             value = value.hex()
        # # Make sure other types are serializable
        # if not isinstance(value, (str, int, float, bool, type(None))):
        #                             value = str(value)
        #                         results["values"][name] = {
        # "value": value,
        # "type": val_type
        #                         }
        # except Exception as e:
        # logger.warning(f"Error reading registry value at index {i}: {e}")
        #
        # # Get subkeys (names only, not their values)
        #         results["subkeys"] = []
        # for i in range(subkey_count):
        # try:
        #                         subkey_name = winreg.EnumKey(registry_key, i)
        #                         results["subkeys"].append(subkey_name)
        # except Exception as e:
        # logger.warning(f"Error reading registry subkey at index {i}: {e}")
        #
        # except Exception as e:
        # logger.error(f"Error querying registry key info: {e}", exc_info=True)
        #
        # # Close the key
        # winreg.CloseKey(registry_key)
        #
        # logger.info(f"Successfully scanned registry path: {reg_path}")
        # return results
        #
        # except Exception as e:
        #     logger.error(f"Error scanning registry path {reg_path}: {e}", exc_info=True)
        # return results
        return {}

    def run_scan(self, wmi_options: Dict[str, bool], reg_options: Dict[str, bool]) -> Dict[str, Any]:
        """
        Run a full system scan based on the provided options.

        Args:
            wmi_options: Dictionary of WMI classes to scan (key: option_name, value: enabled)
            reg_options: Dictionary of registry paths to scan (key: option_name, value: enabled)

        Returns:
            Dictionary containing all scan results
        """
        logger.warning("SystemScanner.run_scan (Deprecated) called. Returning minimal structure.")
        # # Initialize results structure
        # self.scan_results = {
        # "scan_metadata": {
        # "timestamp": datetime.now().isoformat(),
        # "machine": self.remote_machine if not self.local_machine else platform.node(),
        # "is_local": self.local_machine,
        # "windows_version": platform.platform(),
        # "python_version": platform.python_version()
        #     },
        # "wmi_data": {},
        # "registry_data": {}
        # }
        #
        # # Perform WMI scans
        # for option_name, enabled in wmi_options.items():
        # if enabled and option_name in WMI_CLASSES:
        #         wmi_class = WMI_CLASSES[option_name]
        #         self.scan_results["wmi_data"][option_name] = self.scan_wmi_class(wmi_class)
        #
        # # Perform Registry scans
        # for option_name, enabled in reg_options.items():
        # if enabled and option_name in REG_PATHS:
        #         reg_path = REG_PATHS[option_name]
        #         self.scan_results["registry_data"][option_name] = self.scan_registry(reg_path)
        #
        # return self.scan_results
        return {
            "scan_metadata": {"timestamp": datetime.now().isoformat(), "machine": "deprecated_scanner"},
            "wmi_data": {}, "registry_data": {}
        }

    def save_results(self, output_dir: str = "output_files", filename: str = None) -> str:
        """
        Save scan results to a file.

        Args:
            output_dir: Directory to save the file
            filename: Custom filename (default: auto-generated based on timestamp)

        Returns:
            Path to the saved file
        """
        logger.warning("SystemScanner.save_results (Deprecated) called. No action taken.")
        # if not self.scan_results:
        # logger.warning("No scan results to save")
        # return ""
        #
        # # Create output directory if it doesn't exist
        # os.makedirs(output_dir, exist_ok=True)
        #
        # # Generate filename if not provided
        # if not filename:
        #     timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        #     machine_name = self.remote_machine if not self.local_machine else "local"
        #     filename = f"scan_{machine_name}_{timestamp}.json"
        #
        # # Ensure filename has .json extension
        # if not filename.endswith('.json'):
        # filename += '.json'
        #
        # file_path = os.path.join(output_dir, filename)
        #
        # try:
        # with open(file_path, 'w') as f:
        # json.dump(self.scan_results, f, indent=2)
        # logger.info(f"Scan results saved to {file_path}")
        # return file_path
        # except Exception as e:
        #     logger.error(f"Error saving scan results: {e}", exc_info=True)
        # return ""
        return ""


# # Mapping of option names to WMI classes - COMMENTED OUT
# WMI_CLASSES = {
# "computer_system": "Win32_ComputerSystem",
# "operating_system": "Win32_OperatingSystem",
# "processor": "Win32_Processor",
# "physical_memory": "Win32_PhysicalMemory",
# "disk_drives": "Win32_DiskDrive",
# "logical_disks": "Win32_LogicalDisk",
# "network_adapters": "Win32_NetworkAdapter",
# "network_config": "Win32_NetworkAdapterConfiguration",
# "bios": "Win32_BIOS",
# "installed_software": "Win32_Product",
# "startup_commands": "Win32_StartupCommand",
# "services": "Win32_Service",
# "processes": "Win32_Process",
# "user_accounts": "Win32_UserAccount",
# "shared_resources": "Win32_Share"
# }

# # Mapping of option names to Registry paths - COMMENTED OUT
# REG_PATHS = {
# "windows_version": r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",
# "installed_programs": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
# "startup_items": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run",
# "environment_vars": r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
# "network_interfaces": r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces",
# "installed_drivers": r"SYSTEM\CurrentControlSet\Services"
# }