"""
Configuration Module for Windows System Scanner Pro

This module contains configuration settings for the application, including
options for WMI and Registry scanning.
"""

# WMI Scan Options
WMI_OPTIONS = {
    "computer_system": {
        "description": "Computer System Information",
        "wmi_class": "Win32_ComputerSystem",
        "cli_arg": "s",  # System information
        "default_enabled": True
    },
    "operating_system": {
        "description": "Operating System Details",
        "wmi_class": "Win32_OperatingSystem",
        "cli_arg": "o",  # OS information
        "default_enabled": True
    },
    "processor": {
        "description": "CPU Information",
        "wmi_class": "Win32_Processor",
        "cli_arg": "p",  # Processor
        "default_enabled": True
    },
    "physical_memory": {
        "description": "Physical Memory (RAM)",
        "wmi_class": "Win32_PhysicalMemory",
        "cli_arg": "m",  # Memory
        "default_enabled": True
    },
    "disk_drives": {
        "description": "Disk Drives",
        "wmi_class": "Win32_DiskDrive",
        "cli_arg": "d",  # Disk drives
        "default_enabled": True
    },
    "logical_disks": {
        "description": "Logical Disks",
        "wmi_class": "Win32_LogicalDisk",
        "cli_arg": "l",  # Logical disks
        "default_enabled": True
    },
    "network_adapters": {
        "description": "Network Adapters",
        "wmi_class": "Win32_NetworkAdapter",
        "cli_arg": "n",  # Network adapters
        "default_enabled": True
    },
    "network_config": {
        "description": "Network Configuration",
        "wmi_class": "Win32_NetworkAdapterConfiguration",
        "cli_arg": "c",  # Configuration
        "default_enabled": True
    },
    "bios": {
        "description": "BIOS Information",
        "wmi_class": "Win32_BIOS",
        "cli_arg": "b",  # BIOS
        "default_enabled": False
    },
    "installed_software": {
        "description": "Installed Software",
        "wmi_class": "Win32_Product",
        "cli_arg": "a",  # Applications
        "default_enabled": False
    },
    "startup_commands": {
        "description": "Startup Commands",
        "wmi_class": "Win32_StartupCommand",
        "cli_arg": "u",  # Startup
        "default_enabled": False
    },
    "services": {
        "description": "Windows Services",
        "wmi_class": "Win32_Service",
        "cli_arg": "v",  # Services
        "default_enabled": False
    },
    "processes": {
        "description": "Running Processes",
        "wmi_class": "Win32_Process",
        "cli_arg": "r",  # Running processes
        "default_enabled": False
    },
    "user_accounts": {
        "description": "User Accounts",
        "wmi_class": "Win32_UserAccount",
        "cli_arg": "u",  # Users
        "default_enabled": False
    },
    "shared_resources": {
        "description": "Shared Resources",
        "wmi_class": "Win32_Share",
        "cli_arg": "h",  # Shares
        "default_enabled": False
    },
    "environment_vars": {
        "description": "Environment Variables",
        "wmi_class": "Win32_Environment",
        "cli_arg": "e",  # Environment
        "default_enabled": False
    },
    "security_settings": {
        "description": "Security Settings",
        "wmi_class": "Win32_SecuritySetting",
        "cli_arg": "y",  # Security
        "default_enabled": False
    },
    "event_logs": {
        "description": "Event Logs",
        "wmi_class": "Win32_NTEventlogFile",
        "cli_arg": "g",  # Logs
        "default_enabled": False
    },
    "time_zone": {
        "description": "Time Zone Settings",
        "wmi_class": "Win32_TimeZone",
        "cli_arg": "t",  # Time
        "default_enabled": False
    }
}

# Registry Scan Options
REG_OPTIONS = {
    "windows_version": {
        "description": "Windows Version Information",
        "reg_path": r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",
        "cli_arg": "winver",
        "default_enabled": True
    },
    "installed_programs": {
        "description": "Installed Programs (Uninstall Key)",
        "reg_path": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
        "cli_arg": "uninstall",
        "default_enabled": True
    },
    "startup_items_machine": {
        "description": "Startup Items (HKLM)",
        "reg_path": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run",
        "cli_arg": "hklm_run",
        "default_enabled": True
    },
    "startup_items_user": {
        "description": "Startup Items (HKCU)",
        "reg_path": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run",
        "base_key": "HKCU",
        "cli_arg": "hkcu_run",
        "default_enabled": False
    },
    "environment_vars": {
        "description": "Environment Variables",
        "reg_path": r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
        "cli_arg": "env",
        "default_enabled": False
    },
    "network_interfaces": {
        "description": "Network Interfaces Configuration",
        "reg_path": r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces",
        "cli_arg": "netif",
        "default_enabled": False
    },
    "network_settings": {
        "description": "Network Settings",
        "reg_path": r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters",
        "cli_arg": "netparams",
        "default_enabled": False
    },
    "installed_drivers": {
        "description": "Installed Drivers",
        "reg_path": r"SYSTEM\CurrentControlSet\Services",
        "cli_arg": "drivers",
        "default_enabled": False
    },
    "hardware_profiles": {
        "description": "Hardware Profiles",
        "reg_path": r"SYSTEM\CurrentControlSet\Hardware Profiles",
        "cli_arg": "hwprofiles",
        "default_enabled": False
    },
    "internet_settings": {
        "description": "Internet Settings",
        "reg_path": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Internet Settings",
        "cli_arg": "inet",
        "default_enabled": False
    },
    "security_providers": {
        "description": "Security Providers",
        "reg_path": r"SECURITY\Provider",
        "cli_arg": "secprov",
        "default_enabled": False
    },
    "services": {
        "description": "Services Configuration",
        "reg_path": r"SYSTEM\CurrentControlSet\Services",
        "cli_arg": "services",
        "default_enabled": False
    },
    "windows_defender": {
        "description": "Windows Defender Settings",
        "reg_path": r"SOFTWARE\Microsoft\Windows Defender",
        "cli_arg": "defender",
        "default_enabled": False
    },
    "installed_components": {
        "description": "Installed Components",
        "reg_path": r"SOFTWARE\Microsoft\Active Setup\Installed Components",
        "cli_arg": "components",
        "default_enabled": False
    }
}

# Output file path configuration
OUTPUT_DIR = "output_files"
LOG_DIR = "log_files"

# Default scan configuration 
DEFAULT_SCAN_CONFIG = {
    "scan_local_machine": True,
    "scan_remote_machines": False,
    "remote_machines_list": [],
    "use_credentials": False,
    "username": "",
    "password": "",
    "output_format": "json",  # Options: json, csv, html, xlsx
    "include_timestamp": True,
    "save_results": True
}

# Logging configuration
LOG_CONFIG = {
    "level": "INFO",
    "file_rotation": True,
    "max_file_size_mb": 10,
    "backup_count": 5
}

# Monitoring configuration
MONITORING_CONFIG = {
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
