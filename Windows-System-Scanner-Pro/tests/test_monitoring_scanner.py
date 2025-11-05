"""
Unit Tests for MonitoringScanner Module

Tests the monitoring functionality including continuous data collection,
Streamlit fragment integration, WMI connection handling, and reconnection logic.
"""

import pytest
import unittest.mock as mock
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import sys
import os

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Create a mock ScanOrchestrationService class
class MockScanOrchestrationService:
    def __init__(self, ui_update_callback=None):
        self.ui_update_callback = ui_update_callback

    def _send_ui_update(self, message: str, level: str = "info", target: Optional[str] = None):
        pass

# Mock Windows-specific imports and parent class before importing our module
with mock.patch.dict('sys.modules', {
    'pythoncom': mock.MagicMock(),
    'win32com.client': mock.MagicMock(),
}), mock.patch('src.core_logic.monitoring_scanner.ScanOrchestrationService', MockScanOrchestrationService):
    from src.core_logic.monitoring_scanner import MonitoringScanner


class MockWMIConnection:
    """Mock WMI connection for testing."""

    def __init__(self, fail_queries=False):
        self.fail_queries = fail_queries
        self.query_count = 0

    def ExecQuery(self, query):
        self.query_count += 1

        if self.fail_queries:
            raise Exception("Mock WMI query failure")

        if "Win32_Processor" in query:
            return [MockWMIObject({"LoadPercentage": 25})]
        elif "Win32_OperatingSystem" in query:
            return [MockWMIObject({"TotalVisibleMemorySize": "8000000", "FreePhysicalMemory": "2000000"})]
        elif "Win32_LogicalDisk" in query:
            return [MockWMIObject({"Size": "1000000000", "FreeSpace": "500000000"})]
        else:
            return []


class MockWMIObject:
    """Mock WMI object for testing."""

    def __init__(self, properties):
        for key, value in properties.items():
            setattr(self, key, value)


class TestMonitoringScanner:
    """Test suite for MonitoringScanner class."""

    @pytest.fixture
    def scanner(self):
        """Create a MonitoringScanner instance for testing."""
        return MonitoringScanner()

    def test_init(self, scanner):
        """Test MonitoringScanner initialization."""
        assert not scanner.monitoring_active
        assert scanner.collection_interval == 30
        assert scanner.target_system == "localhost"
        assert scanner.current_metrics == {}
        assert scanner.metrics_history == []
        assert scanner.wmi_connection is None

    def test_configure_monitoring_interval_valid(self, scanner):
        """Test valid monitoring interval configuration."""
        # Test valid interval
        assert scanner.configure_monitoring_interval(15)
        assert scanner.collection_interval == 15
        assert scanner.monitoring_config["collection_interval_seconds"] == 15

    def test_configure_monitoring_interval_invalid(self, scanner):
        """Test invalid monitoring interval configuration."""
        # Test intervals outside valid range
        assert not scanner.configure_monitoring_interval(3)  # Too low
        assert not scanner.configure_monitoring_interval(70)  # Too high
        assert scanner.collection_interval == 30  # Should remain unchanged

    @mock.patch('src.core_logic.monitoring_scanner.WIN_APIS_AVAILABLE', True)
    @mock.patch('src.core_logic.monitoring_scanner.pythoncom')
    @mock.patch('src.core_logic.monitoring_scanner.win32com_client')
    def test_establish_wmi_connection_localhost(self, mock_win32com, mock_pythoncom, scanner):
        """Test WMI connection to localhost."""
        mock_locator = mock.MagicMock()
        mock_connection = MockWMIConnection()
        mock_locator.ConnectServer.return_value = mock_connection
        mock_win32com.Dispatch.return_value = mock_locator

        result = scanner._establish_wmi_connection("localhost")

        assert result is True
        assert scanner.wmi_connection == mock_connection
        assert scanner.target_system == "localhost"
        mock_pythoncom.CoInitialize.assert_called_once()
        mock_locator.ConnectServer.assert_called_once_with(".", "root\\cimv2")

    @mock.patch('src.core_logic.monitoring_scanner.WIN_APIS_AVAILABLE', True)
    @mock.patch('src.core_logic.monitoring_scanner.pythoncom')
    @mock.patch('src.core_logic.monitoring_scanner.win32com_client')
    @mock.patch('src.core_logic.monitoring_scanner.credential_manager')
    def test_establish_wmi_connection_remote_with_credentials(self, mock_cred_mgr, mock_win32com, mock_pythoncom, scanner):
        """Test WMI connection to remote system with credentials."""
        # Setup mock credential manager
        mock_cred_mgr.has_credentials.return_value = True
        mock_cred_mgr.get_credential_tuple.return_value = ("testuser", "testpass", "testdomain")

        mock_locator = mock.MagicMock()
        mock_connection = MockWMIConnection()
        mock_locator.ConnectServer.return_value = mock_connection
        mock_win32com.Dispatch.return_value = mock_locator

        result = scanner._establish_wmi_connection("remote-server")

        assert result is True
        assert scanner.wmi_connection == mock_connection
        assert scanner.target_system == "remote-server"
        mock_locator.ConnectServer.assert_called_once_with(
            "remote-server", "root\\cimv2", "testdomain\\testuser", "testpass"
        )

    def test_establish_wmi_connection_no_win_apis(self, scanner):
        """Test WMI connection when Windows APIs are not available."""
        with mock.patch('src.core_logic.monitoring_scanner.WIN_APIS_AVAILABLE', False):
            result = scanner._establish_wmi_connection("localhost")
            assert result is False

    def test_collect_cpu_metrics(self, scanner):
        """Test CPU metrics collection."""
        scanner.wmi_connection = MockWMIConnection()
        metrics = scanner._collect_cpu_metrics()

        assert "cpu_usage_percent" in metrics
        assert metrics["cpu_usage_percent"] == 25.0
        assert isinstance(metrics["cpu_usage_percent"], float)

    def test_collect_memory_metrics(self, scanner):
        """Test memory metrics collection."""
        scanner.wmi_connection = MockWMIConnection()
        metrics = scanner._collect_memory_metrics()

        assert "memory_usage_percent" in metrics
        assert metrics["memory_usage_percent"] == 75.0  # (8000000-2000000)/8000000 * 100
        assert isinstance(metrics["memory_usage_percent"], float)

    def test_collect_disk_metrics(self, scanner):
        """Test disk metrics collection."""
        scanner.wmi_connection = MockWMIConnection()
        metrics = scanner._collect_disk_metrics()

        assert "disk_usage_percent" in metrics
        assert "disk_io_read_bytes_per_sec" in metrics
        assert "disk_io_write_bytes_per_sec" in metrics
        assert metrics["disk_usage_percent"] == 50.0  # (1000000000-500000000)/1000000000 * 100

    def test_collect_network_metrics(self, scanner):
        """Test network metrics collection."""
        scanner.wmi_connection = MockWMIConnection()
        metrics = scanner._collect_network_metrics()

        assert "network_sent_bytes_per_sec" in metrics
        assert "network_recv_bytes_per_sec" in metrics
        assert isinstance(metrics["network_sent_bytes_per_sec"], float)
        assert isinstance(metrics["network_recv_bytes_per_sec"], float)

    def test_collect_all_metrics(self, scanner):
        """Test comprehensive metrics collection."""
        scanner.wmi_connection = MockWMIConnection()
        scanner.target_system = "test-server"
        scanner.collection_interval = 15

        metrics = scanner._collect_all_metrics()

        assert "timestamp" in metrics
        assert "system_info" in metrics
        assert "cpu_usage_percent" in metrics
        assert "memory_usage_percent" in metrics
        assert "disk_usage_percent" in metrics

        # Verify system info
        system_info = metrics["system_info"]
        assert system_info["hostname"] == "test-server"
        assert system_info["collection_interval_seconds"] == 15

        # Verify timestamp format
        timestamp = metrics["timestamp"]
        assert isinstance(timestamp, str)
        # Should be valid ISO format
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))

    @mock.patch('src.core_logic.monitoring_scanner.WIN_APIS_AVAILABLE', True)
    @mock.patch('src.core_logic.monitoring_scanner.pythoncom')
    @mock.patch('src.core_logic.monitoring_scanner.win32com_client')
    def test_start_monitoring_success(self, mock_win32com, mock_pythoncom, scanner):
        """Test successful monitoring start."""
        mock_locator = mock.MagicMock()
        mock_connection = MockWMIConnection()
        mock_locator.ConnectServer.return_value = mock_connection
        mock_win32com.Dispatch.return_value = mock_locator

        result = scanner.start_monitoring("test-system")

        assert result is True
        assert scanner.monitoring_active is True
        assert scanner.target_system == "test-system"
        assert scanner.last_collection_time is not None
        assert len(scanner.current_metrics) > 0
        assert len(scanner.metrics_history) == 1

    def test_start_monitoring_already_active(self, scanner):
        """Test starting monitoring when already active."""
        scanner.monitoring_active = True
        result = scanner.start_monitoring("test-system")
        assert result is False

    @mock.patch('src.core_logic.monitoring_scanner.WIN_APIS_AVAILABLE', True)
    @mock.patch('src.core_logic.monitoring_scanner.pythoncom')
    def test_stop_monitoring_success(self, mock_pythoncom, scanner):
        """Test successful monitoring stop."""
        scanner.monitoring_active = True
        scanner.wmi_connection = MockWMIConnection()

        result = scanner.stop_monitoring()

        assert result is True
        assert scanner.monitoring_active is False
        assert scanner.wmi_connection is None
        mock_pythoncom.CoUninitialize.assert_called_once()

    def test_stop_monitoring_not_active(self, scanner):
        """Test stopping monitoring when not active."""
        result = scanner.stop_monitoring()
        assert result is False

    def test_update_metrics_not_active(self, scanner):
        """Test metrics update when monitoring not active."""
        result = scanner.update_metrics()
        assert result is False

    @mock.patch('src.core_logic.monitoring_scanner.datetime')
    def test_update_metrics_too_soon(self, mock_datetime, scanner):
        """Test metrics update when called too soon."""
        # Setup time mocking to simulate recent collection
        base_time = datetime.now()
        scanner.monitoring_active = True
        scanner.last_collection_time = base_time
        scanner.collection_interval = 30

        # Mock current time to be just 10 seconds later (less than interval)
        mock_datetime.now.return_value = base_time.replace(second=base_time.second + 10)

        result = scanner.update_metrics()
        assert result is True  # Should return True but not collect new data

    def test_update_metrics_with_reconnection(self, scanner):
        """Test metrics update with auto-reconnection logic."""
        scanner.monitoring_active = True
        scanner.wmi_connection = None  # Simulate lost connection
        scanner.monitoring_config["auto_reconnect"] = True

        with mock.patch.object(scanner, '_establish_wmi_connection', return_value=False) as mock_reconnect:
            result = scanner.update_metrics()
            assert result is False
            mock_reconnect.assert_called_once()

    def test_add_to_history_with_retention(self, scanner):
        """Test adding metrics to history with retention policy."""
        scanner.monitoring_config["data_retention_points"] = 3

        # Add 5 metrics (more than retention limit)
        for i in range(5):
            metrics = {"timestamp": f"2023-01-0{i+1}T12:00:00Z", "cpu_usage_percent": float(i * 10)}
            scanner._add_to_history(metrics)

        # Should only keep the last 3
        assert len(scanner.metrics_history) == 3
        assert scanner.metrics_history[0]["cpu_usage_percent"] == 20.0  # 3rd entry
        assert scanner.metrics_history[-1]["cpu_usage_percent"] == 40.0  # 5th entry

    def test_get_current_metrics(self, scanner):
        """Test getting current metrics."""
        test_metrics = {"cpu_usage_percent": 50.0, "memory_usage_percent": 60.0}
        scanner.current_metrics = test_metrics

        result = scanner.get_current_metrics()

        assert result == test_metrics
        assert result is not scanner.current_metrics  # Should be a copy

    def test_get_metrics_history(self, scanner):
        """Test getting metrics history."""
        # Add some test data
        test_metrics = [
            {"timestamp": "2023-01-01T12:00:00Z", "cpu_usage_percent": 10.0},
            {"timestamp": "2023-01-01T12:01:00Z", "cpu_usage_percent": 20.0},
            {"timestamp": "2023-01-01T12:02:00Z", "cpu_usage_percent": 30.0}
        ]
        scanner.metrics_history = test_metrics

        # Test without limit
        result = scanner.get_metrics_history()
        assert result == test_metrics
        assert result is not scanner.metrics_history  # Should be a copy

        # Test with limit
        result_limited = scanner.get_metrics_history(limit=2)
        assert len(result_limited) == 2
        assert result_limited == test_metrics[-2:]  # Should get last 2

    def test_is_monitoring_active(self, scanner):
        """Test monitoring active status check."""
        assert scanner.is_monitoring_active() is False

        scanner.monitoring_active = True
        assert scanner.is_monitoring_active() is True

    def test_get_monitoring_config(self, scanner):
        """Test getting monitoring configuration."""
        result = scanner.get_monitoring_config()

        assert isinstance(result, dict)
        assert "collection_interval_seconds" in result
        assert "min_interval" in result
        assert "max_interval" in result
        assert result is not scanner.monitoring_config  # Should be a copy

    def test_wmi_query_failure_handling(self, scanner):
        """Test handling of WMI query failures."""
        scanner.wmi_connection = MockWMIConnection(fail_queries=True)

        # All metric collection methods should handle failures gracefully
        cpu_metrics = scanner._collect_cpu_metrics()
        memory_metrics = scanner._collect_memory_metrics()
        disk_metrics = scanner._collect_disk_metrics()
        network_metrics = scanner._collect_network_metrics()

        assert cpu_metrics["cpu_usage_percent"] == 0.0
        assert memory_metrics["memory_usage_percent"] == 0.0
        assert disk_metrics["disk_usage_percent"] == 0.0
        assert network_metrics["network_sent_bytes_per_sec"] == 0.0
        assert network_metrics["network_recv_bytes_per_sec"] == 0.0

    def test_collect_process_metrics(self, scanner):
        """Test process metrics collection."""
        # Create mock process data
        mock_processes = [
            MockWMIObject({
                "Name": "chrome.exe",
                "ProcessId": "1234",
                "WorkingSetSize": "104857600",  # 100MB
                "CreationDate": "20251215120000.000000+000",
                "CommandLine": "chrome.exe --some-args"
            }),
            MockWMIObject({
                "Name": "notepad.exe",
                "ProcessId": "5678",
                "WorkingSetSize": "10485760",  # 10MB
                "CreationDate": "20251215130000.000000+000",
                "CommandLine": "notepad.exe"
            }),
            MockWMIObject({
                "Name": "System Idle Process",  # Should be filtered out
                "ProcessId": "0",
                "WorkingSetSize": "0",
                "CreationDate": None,
                "CommandLine": None
            })
        ]

        # Mock WMI connection that returns process data
        scanner.wmi_connection = MockWMIConnection()
        scanner.wmi_connection.ExecQuery = lambda query: mock_processes

        process_metrics = scanner._collect_process_metrics()

        assert len(process_metrics) == 2  # System Idle Process should be filtered out
        assert process_metrics[0]["process_name"] == "chrome.exe"
        assert process_metrics[0]["pid"] == 1234
        assert process_metrics[0]["memory_usage_mb"] == 100.0
        assert process_metrics[1]["process_name"] == "notepad.exe"
        assert process_metrics[1]["memory_usage_mb"] == 10.0

    def test_collect_process_metrics_no_connection(self, scanner):
        """Test process metrics collection when WMI connection is not available."""
        scanner.wmi_connection = None
        process_metrics = scanner._collect_process_metrics()
        assert process_metrics == []

    def test_collect_process_metrics_wmi_failure(self, scanner):
        """Test process metrics collection when WMI query fails."""
        scanner.wmi_connection = MockWMIConnection(fail_queries=True)
        process_metrics = scanner._collect_process_metrics()
        assert process_metrics == []

    def test_collect_all_metrics_includes_processes(self, scanner):
        """Test that _collect_all_metrics includes process data."""
        scanner.wmi_connection = MockWMIConnection()

        # Mock the process collection to return test data
        test_processes = [{"process_name": "test.exe", "pid": 123, "memory_usage_mb": 50.0}]
        scanner._collect_process_metrics = lambda: test_processes

        metrics = scanner._collect_all_metrics()

        assert "process_list" in metrics
        assert metrics["process_list"] == test_processes
        assert len(metrics["process_list"]) == 1
        assert metrics["process_list"][0]["process_name"] == "test.exe"

    def test_get_current_process_data(self, scanner):
        """Test getting current process data."""
        # Set up test data
        test_processes = [
            {"process_name": "chrome.exe", "pid": 1234, "memory_usage_mb": 100.0},
            {"process_name": "notepad.exe", "pid": 5678, "memory_usage_mb": 10.0}
        ]
        scanner.current_metrics = {"process_list": test_processes}

        result = scanner.get_current_process_data()

        assert len(result) == 2
        assert result[0]["process_name"] == "chrome.exe"
        assert result is not scanner.current_metrics["process_list"]  # Should be a copy

    def test_get_current_process_data_no_data(self, scanner):
        """Test getting current process data when no data available."""
        scanner.current_metrics = {}
        result = scanner.get_current_process_data()
        assert result == []

    def test_get_process_history(self, scanner):
        """Test getting process history data."""
        # Set up test history data
        test_history = [
            {
                "timestamp": "2023-01-01T12:00:00Z",
                "process_list": [{"process_name": "chrome.exe", "memory_usage_mb": 100.0}]
            },
            {
                "timestamp": "2023-01-01T12:01:00Z",
                "process_list": [{"process_name": "firefox.exe", "memory_usage_mb": 200.0}]
            }
        ]
        scanner.metrics_history = test_history

        result = scanner.get_process_history()

        assert len(result) == 2
        assert result[0]["timestamp"] == "2023-01-01T12:00:00Z"
        assert result[0]["process_list"][0]["process_name"] == "chrome.exe"
        assert result[1]["process_list"][0]["process_name"] == "firefox.exe"

    def test_get_process_history_with_limit(self, scanner):
        """Test getting process history with limit."""
        test_history = [
            {"timestamp": "2023-01-01T12:00:00Z", "process_list": [{"process_name": "app1.exe"}]},
            {"timestamp": "2023-01-01T12:01:00Z", "process_list": [{"process_name": "app2.exe"}]},
            {"timestamp": "2023-01-01T12:02:00Z", "process_list": [{"process_name": "app3.exe"}]}
        ]
        scanner.metrics_history = test_history

        result = scanner.get_process_history(limit=2)

        assert len(result) == 2
        # Should get the last 2 entries
        assert result[0]["process_list"][0]["process_name"] == "app2.exe"
        assert result[1]["process_list"][0]["process_name"] == "app3.exe"

    def test_process_data_sorting_and_filtering(self, scanner):
        """Test process data sorting functionality."""
        test_processes = [
            {"process_name": "chrome.exe", "pid": 1234, "memory_usage_mb": 100.0, "cpu_percent": 5.0},
            {"process_name": "notepad.exe", "pid": 5678, "memory_usage_mb": 10.0, "cpu_percent": 1.0},
            {"process_name": "firefox.exe", "pid": 9999, "memory_usage_mb": 200.0, "cpu_percent": 10.0}
        ]

        # Test sorting by memory (descending)
        sorted_by_memory = sorted(test_processes, key=lambda x: x["memory_usage_mb"], reverse=True)
        assert sorted_by_memory[0]["process_name"] == "firefox.exe"
        assert sorted_by_memory[1]["process_name"] == "chrome.exe"
        assert sorted_by_memory[2]["process_name"] == "notepad.exe"

        # Test sorting by name (ascending)
        sorted_by_name = sorted(test_processes, key=lambda x: x["process_name"])
        assert sorted_by_name[0]["process_name"] == "chrome.exe"
        assert sorted_by_name[1]["process_name"] == "firefox.exe"
        assert sorted_by_name[2]["process_name"] == "notepad.exe"

        # Test filtering by name
        filtered = [p for p in test_processes if "chrome" in p["process_name"].lower()]
        assert len(filtered) == 1
        assert filtered[0]["process_name"] == "chrome.exe"


if __name__ == "__main__":
    pytest.main([__file__])