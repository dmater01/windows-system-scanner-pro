# Scan Report: scan_report_consolidated_detailed

**Generated on:** 2025-09-17 14:41:28

**Total Systems Scanned:** 2

---

## System: 10.60.2.183

**Scan Timestamp:** 2025-09-17T14:40:43.684834

### System Information

| Attribute | Value |
|-----------|-------|
| Computer Name | 10.60.2.183 |
| Manufacturer | SimuCorp |
| Model | VirtualSystem |
| Domain | N/A |
| Operating System | N/A |
| OS Version | N/A |
| Architecture | N/A |

### WMI Data Summary

| WMI Class | Status | Items | Details |
|-----------|--------|-------|----------|
| Win32_ComputerSystem | ✅ collected | 1 | 1 items |
| Win32_OperatingSystem | ✅ collected | 1 | 1 items |
| Win32_Processor | ✅ collected | 1 | 1 items |
| Win32_PhysicalMemory | ✅ collected | 1 | 1 items |
| Win32_DiskDrive | ✅ collected | 1 | 1 items |
| Win32_LogicalDisk | ✅ collected | 1 | 1 items |
| Win32_NetworkAdapter | ✅ collected | 1 | 1 items |
| Win32_NetworkAdapterConfiguration | ✅ collected | 1 | 1 items |
| Win32_BIOS | ✅ collected | 1 | 1 items |
| Win32_Product | ✅ collected | 1 | 1 items |
| Win32_UserAccount | ✅ collected | 1 | 1 items |
| Win32_Service | ✅ collected | 1 | 1 items |
| Win32_Process | ✅ collected | 1 | 1 items |
| Win32_Share | ✅ collected | 1 | 1 items |
| Win32_Environment | ✅ collected | 1 | 1 items |
| Win32_SecuritySetting | ✅ collected | 1 | 1 items |
| Win32_NTEventlogFile | ✅ collected | 1 | 1 items |
| Win32_TimeZone | ✅ collected | 1 | 1 items |

### Registry Data Summary

| Registry Path | Status | Values | Details |
|---------------|--------|--------|----------|
| `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion` | ✅ collected | 1 | 1 values |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall` | ✅ collected | 1 | 1 values |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run` | ✅ collected | 1 | 1 values |
| `HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment` | ✅ collected | 1 | 1 values |
| `HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces` | ✅ collected | 1 | 1 values |
| `HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters` | ✅ collected | 1 | 1 values |
| `HKLM\SYSTEM\CurrentControlSet\Services` | ✅ collected | 1 | 1 values |
| `HKLM\SYSTEM\CurrentControlSet\Hardware Profiles` | ✅ collected | 1 | 1 values |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Internet Settings` | ✅ collected | 1 | 1 values |
| `HKLM\SECURITY\Provider` | ✅ collected | 1 | 1 values |
| `HKLM\SOFTWARE\Microsoft\Windows Defender` | ✅ collected | 1 | 1 values |
| `HKLM\SOFTWARE\Microsoft\Active Setup\Installed Components` | ✅ collected | 1 | 1 values |

### Errors Encountered

1. `WMI Connection Error (cimv2): WMI Connection COM Error to root\cimv2: HRESULT: -0x7ffdfff7, Source: SWbemLocator, Detail: The RPC server is unavailable. `

---

## System: localhost

**Scan Timestamp:** 2025-09-17T14:41:09.305900

### System Information

| Attribute | Value |
|-----------|-------|
| Computer Name | C:\WINDOWS\System32\Winevt\Logs\Application.evtx |
| Manufacturer | None |
| Model | N/A |
| Domain | N/A |
| Operating System | Microsoft Windows 11 Enterprise |
| OS Version | 10.0.26100 |
| Architecture | 64-bit |

### Network Configuration

#### Network Adapter 1

| Property | Value |
|----------|-------|
| Description | Realtek USB GbE Family Controller #4 |
| IP Address | 10.65.192.98 |
| MAC Address | 70:B5:E8:03:18:A7 |
| DHCP Enabled | Yes |
| Default Gateway | 10.65.192.1 |

### Hardware Specifications

| Component | Details |
|-----------|----------|
| Processor | Intel(R) Core(TM) Ultra 5 125H |
| Total Memory | 31.46 GB |
| Number of Processors | 1 |
| System Type | x64-based PC |

### WMI Data Summary

| WMI Class | Status | Items | Details |
|-----------|--------|-------|----------|
| Win32_ComputerSystem | ✅ collected | 1 | 1 items |
| Win32_OperatingSystem | ✅ collected | 1 | 1 items |
| Win32_Processor | ✅ collected | 1 | 1 items |
| Win32_PhysicalMemory | ✅ collected | 1 | 1 items |
| Win32_DiskDrive | ✅ collected | 1 | 1 items |
| Win32_LogicalDisk | ✅ collected | 1 | 1 items |
| Win32_NetworkAdapter | ✅ collected | 20 | 20 items |
| Win32_NetworkAdapterConfiguration | ✅ collected | 20 | 20 items |
| Win32_BIOS | ✅ collected | 1 | 1 items |
| Win32_Product | ✅ collected | 71 | 71 items |
| Win32_UserAccount | ✅ collected | 15 | 15 items |
| Win32_Service | ✅ collected | 316 | 316 items |
| Win32_Process | ✅ collected | 317 | 317 items |
| Win32_Share | ✅ collected | 3 | 3 items |
| Win32_Environment | ✅ collected | 26 | 26 items |
| Win32_SecuritySetting | ❌ error_query | 0 | WMI query COM Error for Win32_SecuritySetting on localhost: HRESULT: -0x7ffbefdc, Source: N/A, Description: (-2147217372, 'OLE error 0x80041024', None, None) |
| Win32_NTEventlogFile | ✅ collected | 17 | 17 items |
| Win32_TimeZone | ✅ collected | 1 | 1 items |

### Registry Data Summary

| Registry Path | Status | Values | Details |
|---------------|--------|--------|----------|
| `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion` | ✅ collected | 33 | 33 values |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall` | ✅ collected | 0 | 0 values |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run` | ✅ collected | 5 | 5 values |
| `HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment` | ✅ collected | 18 | 18 values |
| `HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces` | ✅ collected | 0 | 0 values |
| `HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters` | ✅ collected | 18 | 18 values |
| `HKLM\SYSTEM\CurrentControlSet\Services` | ✅ collected | 0 | 0 values |
| `HKLM\SYSTEM\CurrentControlSet\Hardware Profiles` | ✅ collected | 0 | 0 values |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Internet Settings` | ✅ collected | 5 | 5 values |
| `HKLM\SECURITY\Provider` | ❌ error_not_found_or_access | 0 | [WinError 2] The system cannot find the file specified |
| `HKLM\SOFTWARE\Microsoft\Windows Defender` | ✅ collected | 21 | 21 values |
| `HKLM\SOFTWARE\Microsoft\Active Setup\Installed Components` | ✅ collected | 0 | 0 values |

### Errors Encountered

1. `WMI Win32_SecuritySetting: WMI query COM Error for Win32_SecuritySetting on localhost: HRESULT: -0x7ffbefdc, Source: N/A, Description: (-2147217372, 'OLE error 0x80041024', None, None)`
2. `Registry Security Providers: [WinError 2] The system cannot find the file specified`

---

*Report generated by Windows System Scanner Pro*
