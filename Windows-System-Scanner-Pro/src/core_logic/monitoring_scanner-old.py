"""
Monitoring Scanner Module for Windows System Scanner Pro

This module provides continuous system monitoring capabilities using
Streamlit fragments for real-time data collection and display.
"""

import logging
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional, Callable
import sys

# Configure logger
logger = logging.getLogger("windows_scanner")

# Import configuration
MONITORING_OPTIONS_FROM_CONFIG = {}
USING_FALLBACK_MONITORING_CONFIG = True

try:
    import src.config as cfg_module
    if hasattr(cfg_module, 'MONITORING_CONFIG') and isinstance(cfg_module.MONITORING_CONFIG, dict):
        MONITORING_OPTIONS_FROM_CONFIG = cfg_module.MONITORING_CONFIG
        USING_FALLBACK_MONITORING_CONFIG = False
        logger.info("Successfully imported MONITORING_CONFIG from src.config")
    else:
        logger.warning("src.config imported but MONITORING_CONFIG not found or not a dict")
except ImportError:
    logger.error("Failed to import src.config for monitoring configuration. Using fallback.")

# Fallback configuration
if USING_FALLBACK_MONITORING_CONFIG:
    MONITORING_OPTIONS_FROM_CONFIG = {
        "collection_interval_seconds": 30,
        "min_interval": 5,
        "max_interval": 60,
        "auto_reconnect": True,
        "data_retention_points": 100,
        "target_local_system": True,
        "target_remote_systems": False,
        "remote_systems_list": [],
        "metrics": {
            "cpu_usage_percent": {"enabled": True, "wmi_class": "Win32_Processor"},
            "memory_usage_percent": {"enabled": True, "wmi_class": "Win32_OperatingSystem"},
            "disk_usage_percent": {"enabled": True, "wmi_class": "Win32_LogicalDisk"},
            "disk_io_read_bytes_per_sec": {"enabled": True, "wmi_class": "Win32_PerfRawData_PerfDisk_LogicalDisk"},
            "disk_io_write_bytes_per_sec": {"enabled": True, "wmi_class": "Win32_PerfRawData_PerfDisk_LogicalDisk"},
            "network_sent_bytes_per_sec": {"enabled": True, "wmi_class": "Win32_PerfRawData_Tcpip_NetworkInterface"},
            "network_recv_bytes_per_sec": {"enabled": True, "wmi_class": "Win32_PerfRawData_Tcpip_NetworkInterface"}
        }
    }

# Import parent ScanOrchestrationService
try:
    from .scan_orchestrator import ScanOrchestrationService
    logger.info("Successfully imported ScanOrchestrationService")

except ImportError as e:
    logger.error(f"Failed to import ScanOrchestrationService: {e}")
    # Create a placeholder for non-Windows or testing environments

    class ScanOrchestrationService:
        def __init__(self, ui_update_callback: Optional[Callable[[str, str, Optional[str]], None]] = None):
            self.ui_update_callback = ui_update_callback

        def _send_ui_update(self, message: str, level: str = "info", target: Optional[str] = None):
            logger.log(getattr(logging, level.upper(), logging.INFO), f"{'[Target: ' + target + '] ' if target else ''}{message}")

# Check Windows API availability
WIN_APIS_AVAILABLE = False
pythoncom = None
win32com_client = None

if sys.platform == "win32":
    try:
        import pythoncom as pc
        import win32com.client as w32c
        pythoncom = pc
        win32com_client = w32c
        WIN_APIS_AVAILABLE = True
        logger.info("Windows APIs available for monitoring")
    except ImportError as e:
        logger.error(f"Windows APIs not available: {e}")
        WIN_APIS_AVAILABLE = False
else:
    logger.warning(f"Non-Windows platform detected: {sys.platform}")


class MonitoringScanner(ScanOrchestrationService):
    """
    Provides continuous system monitoring capabilities using Streamlit fragments
    for real-time data collection and display without threading dependencies.
    """

    def __init__(self, ui_update_callback: Optional[Callable[[str, str, Optional[str]], None]] = None):
        super().__init__(ui_update_callback)
        self.monitoring_active = False
        self.monitoring_config = MONITORING_OPTIONS_FROM_CONFIG.copy()
        self.current_metrics: Dict[str, Any] = {}
        self.metrics_history: List[Dict[str, Any]] = []
        self.wmi_connection = None
        self.target_system = "localhost"
        self.collection_interval = self.monitoring_config.get("collection_interval_seconds", 30)
        self.last_collection_time: Optional[datetime] = None

        logger.info("MonitoringScanner initialized")

    def configure_monitoring_interval(self, interval_seconds: int) -> bool:
        """
        Configure the monitoring collection interval.

        Args:
            interval_seconds: Collection interval in seconds (5-60)

        Returns:
            bool: True if successfully configured
        """
        min_interval = self.monitoring_config.get("min_interval", 5)
        max_interval = self.monitoring_config.get("max_interval", 60)

        if not (min_interval <= interval_seconds <= max_interval):
            self._send_ui_update(
                f"Invalid interval: {interval_seconds}s. Must be between {min_interval}-{max_interval}s",
                "error"
            )
            return False

        self.collection_interval = interval_seconds
        self.monitoring_config["collection_interval_seconds"] = interval_seconds
        self._send_ui_update(f"Monitoring interval set to {interval_seconds} seconds", "info")
        return True

    def _establish_wmi_connection(self, target_system: str = "localhost") -> bool:
        """
        Establish WMI connection to target system.

        Args:
            target_system: Target system hostname or IP

        Returns:
            bool: True if connection successful
        """
        if not WIN_APIS_AVAILABLE:
            logger.warning("WMI connection attempted but Windows APIs not available")
            return False

        try:
            pythoncom.CoInitialize()
            locator = win32com_client.Dispatch("WbemScripting.SWbemLocator")

            if target_system in ["localhost", "127.0.0.1", "."]:
                self.wmi_connection = locator.ConnectServer(".", "root\\cimv2")
            else:
                # For remote connections, use existing credential patterns from parent class
                try:
                    # Import and check for existing credentials from parent's credential management
                    from .credentials import credential_manager
                    if credential_manager.has_credentials():
                        creds = credential_manager.get_credential_tuple()
                        username, password, domain = creds

                        # Format username with domain if provided
                        if domain:
                            full_username = f"{domain}\\{username}"
                        else:
                            full_username = username

                        self.wmi_connection = locator.ConnectServer(
                            target_system,
                            "root\\cimv2",
                            full_username,
                            password
                        )
                        self._send_ui_update(
                            f"WMI connection established to {target_system} with credentials",
                            "info",
                            target_system
                        )
                    else:
                        # Try without credentials (may work for domain-joined machines)
                        self.wmi_connection = locator.ConnectServer(target_system, "root\\cimv2")
                        self._send_ui_update(
                            f"WMI connection established to {target_system} (no credentials)",
                            "info",
                            target_system
                        )
                except ImportError:
                    logger.warning("Could not import credential_manager, trying without credentials")
                    self.wmi_connection = locator.ConnectServer(target_system, "root\\cimv2")

            self.target_system = target_system
            return True

        except Exception as e:
            self._send_ui_update(f"WMI connection failed to {target_system}: {str(e)}", "error", target_system)
            logger.error(f"WMI connection error: {e}", exc_info=True)
            return False

    def _collect_cpu_metrics(self) -> Dict[str, float]:
        """Collect CPU usage metrics."""
        if not self.wmi_connection:
            return {"cpu_usage_percent": 0.0}

        try:
            processors = self.wmi_connection.ExecQuery("SELECT LoadPercentage FROM Win32_Processor")
            total_load = 0
            processor_count = 0

            for processor in processors:
                if processor.LoadPercentage is not None:
                    total_load += int(processor.LoadPercentage)
                    processor_count += 1

            cpu_usage = total_load / processor_count if processor_count > 0 else 0.0
            return {"cpu_usage_percent": round(cpu_usage, 2)}

        except Exception as e:
            logger.error(f"CPU metrics collection error: {e}")
            return {"cpu_usage_percent": 0.0}

    def _collect_memory_metrics(self) -> Dict[str, float]:
        """Collect memory usage metrics."""
        if not self.wmi_connection:
            return {"memory_usage_percent": 0.0}

        try:
            os_info = self.wmi_connection.ExecQuery("SELECT TotalVisibleMemorySize, FreePhysicalMemory FROM Win32_OperatingSystem")

            for os in os_info:
                if os.TotalVisibleMemorySize and os.FreePhysicalMemory:
                    total_memory = int(os.TotalVisibleMemorySize)
                    free_memory = int(os.FreePhysicalMemory)
                    used_memory = total_memory - free_memory
                    usage_percent = (used_memory / total_memory) * 100
                    return {"memory_usage_percent": round(usage_percent, 2)}

            return {"memory_usage_percent": 0.0}

        except Exception as e:
            logger.error(f"Memory metrics collection error: {e}")
            return {"memory_usage_percent": 0.0}

    def _collect_disk_metrics(self) -> Dict[str, float]:
        """Collect disk usage and I/O metrics."""
        if not self.wmi_connection:
            return {
                "disk_usage_percent": 0.0,
                "disk_io_read_bytes_per_sec": 0.0,
                "disk_io_write_bytes_per_sec": 0.0
            }

        metrics = {
            "disk_usage_percent": 0.0,
            "disk_io_read_bytes_per_sec": 0.0,
            "disk_io_write_bytes_per_sec": 0.0
        }

        try:
            # Disk usage
            disks = self.wmi_connection.ExecQuery("SELECT Size, FreeSpace FROM Win32_LogicalDisk WHERE DriveType=3")
            total_size = 0
            total_free = 0

            for disk in disks:
                if disk.Size and disk.FreeSpace:
                    total_size += int(disk.Size)
                    total_free += int(disk.FreeSpace)

            if total_size > 0:
                usage_percent = ((total_size - total_free) / total_size) * 100
                metrics["disk_usage_percent"] = round(usage_percent, 2)

            # Disk I/O (simplified - would need performance counters for accurate per-second data)
            # For now, returning 0 as placeholder for proper performance counter implementation

        except Exception as e:
            logger.error(f"Disk metrics collection error: {e}")

        return metrics

    def _collect_network_metrics(self) -> Dict[str, float]:
        """Collect network traffic metrics."""
        if not self.wmi_connection:
            return {
                "network_sent_bytes_per_sec": 0.0,
                "network_recv_bytes_per_sec": 0.0
            }

        try:
            # Simplified network metrics - would need performance counters for accurate per-second data
            # For now, returning 0 as placeholder for proper performance counter implementation
            return {
                "network_sent_bytes_per_sec": 0.0,
                "network_recv_bytes_per_sec": 0.0
            }

        except Exception as e:
            logger.error(f"Network metrics collection error: {e}")
            return {
                "network_sent_bytes_per_sec": 0.0,
                "network_recv_bytes_per_sec": 0.0
            }

    def _collect_process_metrics(self) -> List[Dict[str, Any]]:
        """Collect top process metrics by CPU and memory usage."""
        if not self.wmi_connection:
            return []

        try:
            # Query Win32_Process for process information
            processes = self.wmi_connection.ExecQuery(
                "SELECT Name, ProcessId, PageFileUsage, WorkingSetSize, CreationDate, CommandLine "
                "FROM Win32_Process"
            )

            process_list = []
            for process in processes:
                try:
                    # Skip system idle process and processes without memory usage
                    if (not process.Name
                            or process.Name.lower() == "system idle process"
                            or not process.WorkingSetSize):
                        continue

                    # Convert WMI date to datetime
                    start_time = None
                    if process.CreationDate:
                        try:
                            # WMI date format: YYYYMMDDHHMMSS.mmmmmm+UUU
                            date_str = str(process.CreationDate)[:14]
                            start_time = datetime.strptime(date_str, "%Y%m%d%H%M%S").isoformat()
                        except Exception:
                            start_time = None

                    process_data = {
                        "process_name": process.Name or "Unknown",
                        "pid": int(process.ProcessId) if process.ProcessId else 0,
                        "memory_usage_bytes": int(process.WorkingSetSize) if process.WorkingSetSize else 0,
                        "memory_usage_mb": round(int(process.WorkingSetSize) / (1024 * 1024), 2) if process.WorkingSetSize else 0,
                        "start_time": start_time,
                        "command_line": process.CommandLine[:100] if process.CommandLine else ""  # Truncate long command lines
                    }

                    # Get CPU percentage (simplified - would need performance counters for accurate CPU%)
                    # For now, using a placeholder since Win32_Process doesn't provide real-time CPU%
                    process_data["cpu_percent"] = 0.0

                    process_list.append(process_data)

                except Exception as e:
                    logger.debug(f"Error processing individual process: {e}")
                    continue

            # Sort by memory usage (descending) and return top 10
            process_list.sort(key=lambda x: x["memory_usage_bytes"], reverse=True)
            return process_list[:10]

        except Exception as e:
            logger.error(f"Process metrics collection error: {e}")
            return []

    def _collect_all_metrics(self) -> Dict[str, Any]:
        """
        Collect all enabled monitoring metrics.

        Returns:
            Dict containing collected metrics with timestamp and system info
        """
        timestamp = datetime.now(timezone.utc).isoformat()

        metrics_data = {
            "timestamp": timestamp,
            "system_info": {
                "hostname": self.target_system,
                "collection_interval_seconds": self.collection_interval
            }
        }

        # Collect each metric type if enabled
        enabled_metrics = self.monitoring_config.get("metrics", {})

        if enabled_metrics.get("cpu_usage_percent", {}).get("enabled", True):
            metrics_data.update(self._collect_cpu_metrics())

        if enabled_metrics.get("memory_usage_percent", {}).get("enabled", True):
            metrics_data.update(self._collect_memory_metrics())

        if any(enabled_metrics.get(key, {}).get("enabled", True) for key in
               ["disk_usage_percent", "disk_io_read_bytes_per_sec", "disk_io_write_bytes_per_sec"]):
            metrics_data.update(self._collect_disk_metrics())

        if any(enabled_metrics.get(key, {}).get("enabled", True) for key in
               ["network_sent_bytes_per_sec", "network_recv_bytes_per_sec"]):
            metrics_data.update(self._collect_network_metrics())

        # Collect process data
        metrics_data["process_list"] = self._collect_process_metrics()

        return metrics_data

    def get_current_metrics(self) -> Dict[str, Any]:
        """
        Get the most recent metrics data.

        Returns:
            Dict containing current metrics or empty dict if no data
        """
        return self.current_metrics.copy() if self.current_metrics else {}

    def start_monitoring(self, target_system: str = "localhost") -> bool:
        """
        Begin continuous monitoring data collection.

        Args:
            target_system: Target system to monitor

        Returns:
            bool: True if monitoring started successfully
        """
        if self.monitoring_active:
            self._send_ui_update("Monitoring already active", "warning")
            return False

        # Establish WMI connection
        if not self._establish_wmi_connection(target_system):
            return False

        self.monitoring_active = True
        self.last_collection_time = datetime.now()

        # Collect initial metrics
        try:
            self.current_metrics = self._collect_all_metrics()
            self._add_to_history(self.current_metrics)
            self._send_ui_update("Monitoring started successfully", "info", target_system)
            return True

        except Exception as e:
            self._send_ui_update(f"Failed to start monitoring: {str(e)}", "error", target_system)
            self.monitoring_active = False
            return False

    def stop_monitoring(self) -> bool:
        """
        Stop continuous monitoring.

        Returns:
            bool: True if monitoring stopped successfully
        """
        if not self.monitoring_active:
            self._send_ui_update("Monitoring not active", "warning")
            return False

        self.monitoring_active = False
        self.wmi_connection = None

        try:
            if WIN_APIS_AVAILABLE:
                pythoncom.CoUninitialize()
        except Exception:
            pass  # Ignore cleanup errors

        self._send_ui_update("Monitoring stopped", "info", self.target_system)
        return True

    def update_metrics(self) -> bool:
        """
        Update metrics data - designed to be called by Streamlit fragments.

        Returns:
            bool: True if metrics updated successfully
        """
        if not self.monitoring_active:
            return False

        current_time = datetime.now()
        if (self.last_collection_time
                and (current_time - self.last_collection_time).total_seconds() < self.collection_interval):
            return True  # Not time for update yet

        try:
            # Attempt reconnection if needed
            if not self.wmi_connection and self.monitoring_config.get("auto_reconnect", True):
                if not self._establish_wmi_connection(self.target_system):
                    return False

            self.current_metrics = self._collect_all_metrics()
            self._add_to_history(self.current_metrics)
            self.last_collection_time = current_time

            return True

        except Exception as e:
            self._send_ui_update(f"Metrics update failed: {str(e)}", "error", self.target_system)
            logger.error(f"Metrics update error: {e}", exc_info=True)

            # Try to reconnect on failure
            if self.monitoring_config.get("auto_reconnect", True):
                self.wmi_connection = None

            return False

    def _add_to_history(self, metrics: Dict[str, Any]) -> None:
        """Add metrics to history with retention policy."""
        self.metrics_history.append(metrics)

        # Maintain retention limit
        retention_limit = self.monitoring_config.get("data_retention_points", 100)
        if len(self.metrics_history) > retention_limit:
            self.metrics_history = self.metrics_history[-retention_limit:]

    def get_metrics_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get historical metrics data.

        Args:
            limit: Maximum number of historical points to return

        Returns:
            List of historical metrics data
        """
        if limit:
            return self.metrics_history[-limit:] if self.metrics_history else []
        return self.metrics_history.copy()

    def is_monitoring_active(self) -> bool:
        """Check if monitoring is currently active."""
        return self.monitoring_active

    def get_monitoring_config(self) -> Dict[str, Any]:
        """Get current monitoring configuration."""
        return self.monitoring_config.copy()

    def get_current_process_data(self) -> List[Dict[str, Any]]:
        """
        Get the most recent process data.

        Returns:
            List of current process information or empty list if no data
        """
        if self.current_metrics and "process_list" in self.current_metrics:
            return self.current_metrics["process_list"].copy()
        return []

    def get_process_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get historical process data from metrics history.

        Args:
            limit: Maximum number of historical points to return

        Returns:
            List of historical process data
        """
        process_history = []
        history = self.get_metrics_history(limit)

        for entry in history:
            if "process_list" in entry and entry["process_list"]:
                process_history.append({
                    "timestamp": entry.get("timestamp"),
                    "process_list": entry["process_list"]
                })

        return process_history
