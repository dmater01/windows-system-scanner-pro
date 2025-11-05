"""
Monitoring Scanner Module for Windows System Scanner Pro

This module provides continuous system monitoring capabilities.
"""

import logging
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional, Callable, Tuple
import sys
import time

# Simplified and direct imports to prevent circular dependencies
from .scan_orchestrator import ScanOrchestrationService
from .monitoring_data import MonitoringDataHandler
from src.config import MONITORING_CONFIG

# Configure logger
logger = logging.getLogger("windows_scanner")

# Check Windows API availability
WIN_APIS_AVAILABLE = False
pythoncom = None
win32com_client = None

if sys.platform == "win32":
    try:
        import pythoncom
        import win32com.client
        WIN_APIS_AVAILABLE = True
        logger.info("Windows APIs are available for monitoring.")
    except ImportError as e:
        logger.error(f"FATAL: pywin32 is not installed or accessible. Monitoring will fail. Error: {e}")
        WIN_APIS_AVAILABLE = False
else:
    logger.warning(f"Non-Windows platform detected ({sys.platform}). Live monitoring will be disabled.")


class MonitoringScanner(ScanOrchestrationService):
    """
    Provides continuous system monitoring capabilities.
    """
    def __init__(self, ui_update_callback: Optional[Callable[[str, str, Optional[str]], None]] = None):
        super().__init__(ui_update_callback)
        self.monitoring_config = MONITORING_CONFIG.copy()
        self.current_metrics: Dict[str, Any] = {}
        self.metrics_history: List[Dict[str, Any]] = []
        self.process_list: List[Dict[str, Any]] = []
        self.wmi_connection = None
        self.target_system = "localhost"
        
        self.data_handler = MonitoringDataHandler()
        logger.info("MonitoringScanner initialized")

    def _establish_wmi_connection(self, target_system: str = "localhost") -> bool:
        """Establishes the WMI connection object. Assumes COM is already initialized."""
        if not WIN_APIS_AVAILABLE:
            return False
        try:
            locator = win32com.client.Dispatch("WbemScripting.SWbemLocator")
            self.wmi_connection = locator.ConnectServer(target_system, "root\\cimv2")
            self.target_system = target_system
            logger.info(f"WMI connection established to {target_system}")
            return True
        except Exception as e:
            logger.error(f"WMI connection failed to {target_system}: {e}")
            self.wmi_connection = None
            return False

    def _collect_cpu_metrics(self) -> Dict[str, Any]:
        if not self.wmi_connection: return {}
        try:
            processors = self.wmi_connection.ExecQuery("SELECT LoadPercentage FROM Win32_Processor")
            load = sum(int(p.LoadPercentage) for p in processors if p.LoadPercentage is not None)
            return {"cpu_usage_percent": round(load / len(list(processors)), 2) if processors else 0.0}
        except Exception as e:
            logger.error(f"CPU metrics collection error: {e}")
            return {"cpu_usage_percent": 0.0}

    def _collect_memory_metrics(self) -> Dict[str, Any]:
        if not self.wmi_connection: return {}
        try:
            os_info = next(iter(self.wmi_connection.ExecQuery("SELECT TotalVisibleMemorySize, FreePhysicalMemory FROM Win32_OperatingSystem")), None)
            if not os_info: return {}
            total = int(os_info.TotalVisibleMemorySize) * 1024
            free = int(os_info.FreePhysicalMemory) * 1024
            if total == 0: return {"memory_usage_percent": 0.0}
            return {"memory_usage_percent": round(((total - free) / total) * 100, 2)}
        except Exception as e:
            logger.error(f"Memory metrics collection error: {e}")
            return {"memory_usage_percent": 0.0}

    def _collect_disk_metrics(self) -> Dict[str, Any]:
        if not self.wmi_connection: return {}
        try:
            total_size, total_free = 0, 0
            logical_disks = self.wmi_connection.ExecQuery("SELECT Size, FreeSpace FROM Win32_LogicalDisk WHERE DriveType=3")
            for disk in logical_disks:
                total_size += int(disk.Size)
                total_free += int(disk.FreeSpace)
            if total_size == 0: return {"disk_usage_percent": 0.0}
            return {"disk_usage_percent": round(((total_size - total_free) / total_size) * 100, 2)}
        except Exception as e:
            logger.error(f"Disk metrics collection error: {e}")
            return {"disk_usage_percent": 0.0}
        
    def _collect_process_metrics(self) -> List[Dict[str, Any]]:
        if not self.wmi_connection: return []
        try:
            query = "SELECT Name, ProcessId, WorkingSetSize FROM Win32_Process"
            processes = self.wmi_connection.ExecQuery(query)
            process_list = []
            for p in processes:
                process_list.append({
                    "name": p.Name,
                    "pid": p.ProcessId,
                    "memory_usage_mb": round(int(p.WorkingSetSize or 0) / (1024*1024), 2)
                })
            return sorted(process_list, key=lambda i: i['memory_usage_mb'], reverse=True)[:10]
        except Exception as e:
            logger.error(f"Process metrics collection error: {e}")
            return []

    def _collect_all_metrics(self):
        """Internal method to gather all system metrics. Assumes a valid WMI connection."""
        metrics_data = {"timestamp": datetime.now(timezone.utc).isoformat()}
        metrics_data.update(self._collect_cpu_metrics())
        metrics_data.update(self._collect_memory_metrics())
        metrics_data.update(self._collect_disk_metrics())
        
        self.current_metrics = metrics_data
        self.process_list = self._collect_process_metrics()
        
        self._add_to_history(self.current_metrics)
        self.data_handler.write_metrics(self.current_metrics)

    def _add_to_history(self, metrics: Dict[str, Any]):
        self.metrics_history.append(metrics)
        retention = self.monitoring_config.get("data_retention_points", 100)
        self.metrics_history = self.metrics_history[-retention:]

    def get_current_metrics(self) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Primary interface for the UI. Manages the full COM and WMI lifecycle on each call for stability.
        """
        try:
            # Step 1: Initialize COM for this thread.
            pythoncom.CoInitialize()

            # Step 2: ALWAYS establish a fresh WMI connection within the COM context.
            if not self._establish_wmi_connection():
                return (self.current_metrics.copy(), self.metrics_history.copy(), self.process_list.copy())
            
            # Step 3: Perform the data collection with the fresh connection.
            self._collect_all_metrics()

            # Step 4: Return the data.
            return (
                self.current_metrics.copy(),
                self.metrics_history.copy(),
                self.process_list.copy()
            )
        finally:
            # Step 5: Clean up by setting the connection to None and uninitializing COM.
            self.wmi_connection = None
            pythoncom.CoUninitialize()