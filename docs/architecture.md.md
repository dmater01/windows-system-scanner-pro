
-----

# Windows System Scanner Pro Brownfield Enhancement Architecture

**Version:** 1.0
**Date:** September 12, 2025
**Document Owner:** Winston, Architect

-----

## Introduction

This document outlines the architectural approach for enhancing Windows System Scanner Pro with a real-time monitoring dashboard. Its primary goal is to serve as the guiding architectural blueprint for AI-driven development of this new feature while ensuring seamless and safe integration with the existing system.

### Existing Project Analysis

The architecture is based on the previously generated `Brownfield Architecture Document`, which captured the existing state of the application, and the approved `Brownfield PRD` for the monitoring enhancement.

### Change Log

| Change | Date | Version | Description | Author |
| :--- | :--- | :--- | :--- | :--- |
| Initial Draft | 2025-09-12 | 1.0 | Created initial architecture for monitoring enhancement. | Winston |

-----

## Enhancement Scope and Integration Strategy

### Enhancement Overview

  * **Enhancement Type:** New Feature Addition (Real-time Monitoring Dashboard).
  * **Scope:** The enhancement introduces continuous, background data collection, a new real-time visualization dashboard, and a configurable alerting system.
  * **Integration Impact:** **Significant**. This significance is due to the introduction of new architectural patterns (background threading, UI state management within Streamlit) rather than extensive modifications to existing code. The core scanning logic will remain untouched.

### Integration Approach

The core strategy is a **non-disruptive addition** of the monitoring module, leveraging as much of the existing, proven infrastructure as possible.

  * **Code Integration Strategy:** A new `MonitoringScanner` class will inherit from the existing `SystemScanner` to extend its functionality without modifying the core scanning logic. New modules for data handling (`monitoring_data.py`), alerting (`alert_manager.py`), and UI (`monitoring_dashboard.py`) will be added.
  * **Database Integration:** The enhancement will adhere to the existing file-based storage pattern. Time-series monitoring data will be stored as versioned JSON files within a new `output_files/monitoring/` subdirectory. The strategy includes a configurable, automated data retention and cleanup mechanism to manage storage growth from continuous data generation.
  * **UI Integration:** A new "Real-time Monitoring" navigation link will be added to the existing Streamlit sidebar. The new dashboard will adopt all themes and styling from the current `.streamlit/config.toml` to ensure a consistent user experience.

### Compatibility Requirements

Maintaining backward compatibility is a critical constraint.

  * **Existing API Compatibility:** Not applicable as the application has no external APIs.
  * **Data Schema Compatibility:** All existing scan configurations, saved settings, and output files will remain unchanged and fully functional.
  * **UI/UX Consistency:** The new dashboard will follow established UI patterns. All existing user workflows for point-in-time scanning must remain unchanged.
  * **Performance Impact:** The enhancement must not degrade the performance of existing scan operations. Background monitoring must have minimal CPU (\<5%) and memory (\<50MB) overhead.
  * **Threading Compatibility:** The new background monitoring thread will be managed in isolation from the existing synchronous scan operations. The design will ensure no race conditions or conflicts can arise, preserving the stability of the current single-threaded scanning functionality.
  * **Configuration Compatibility:** The existing `config.py` file will be extended with a new, dedicated section for monitoring settings. No existing configuration variables or patterns will be modified, ensuring full compatibility with saved user settings for scans.

-----

## Tech Stack Alignment

The architectural principle for this enhancement is to **leverage the existing, stable technology stack** to the greatest extent possible. This minimizes risk, ensures consistency, and accelerates development. No new major third-party dependencies will be introduced.

### Existing Technology Stack Usage

| Category | Current Technology | Version | Usage in Enhancement | Notes |
| :--- | :--- | :--- | :--- | :--- |
| UI Framework | Streamlit | \~1.20.0 | Will be used to build the new real-time dashboard page and configuration UI. | Ensures visual and interactive consistency. |
| Windows API | pywin32 | \~306 | Will be used by the background thread for continuous metric collection. | Reuses existing patterns for OS interaction. |
| WMI Access | WMI | \~1.5.1 | The primary interface for gathering real-time CPU, memory, and process data. | Leverages the proven `SystemScanner` integration. |
| Reporting | openpyxl | \~3.1.2 | May be used for future "export monitoring data" features, maintaining format consistency. | Not required for MVP but keeps options aligned. |

### New Technology Additions

No new major external libraries or frameworks are required for this enhancement. The implementation will rely on standard Python libraries for threading (`threading` module) and file handling (`json`, `os` modules), which are already part of the core environment.

-----

## Data Models and Schema Changes

### New Data Models

#### **System\_Metrics\_Log**

  * **Purpose:** To capture a snapshot of key system-wide performance metrics at a specific point in time.
  * **Integration:** Snapshots will be aggregated into hourly JSON files named `system_metrics_YYYY-MM-DD-HH.json`.
  * **Key Attributes:**
      * `timestamp`: ISO 8601 formatted timestamp.
      * `system_info`:
          * `hostname`: The name of the scanned system.
          * `collection_interval_seconds`: The data collection frequency at the time of logging.
      * `cpu_usage_percent`: Overall CPU utilization.
      * `memory_usage_percent`: Overall RAM utilization.
      * `disk_usage_percent`: Overall disk space utilization.
      * `disk_io_read_bytes_per_sec`: Disk read speed.
      * `disk_io_write_bytes_per_sec`: Disk write speed.
      * `network_sent_bytes_per_sec`: Network traffic sent.
      * `network_recv_bytes_per_sec`: Network traffic received.

#### **Process\_Data\_Log**

  * **Purpose:** To capture a snapshot of the top N resource-consuming processes.
  * **Integration:** Stored within the same hourly JSON file as the corresponding `System_Metrics_Log` snapshots.
  * **Key Attributes:**
      * An array of process objects, each containing:
          * `process_name`: The name of the executable.
          * `pid`: Process ID.
          * `cpu_percent`: CPU usage attributed to this process.
          * `memory_usage_bytes`: Memory consumption.

### Schema Integration Strategy

Since the application is file-based, all changes are additive to the file system.

  * **Database Changes Required:**
      * **New Directory Structure:** `output_files/monitoring/config/` and `output_files/monitoring/data/YYYY-MM-DD/`.
      * **New File Types:**
          * Hourly data logs: `system_metrics_YYYY-MM-DD-HH.json`.
          * Retention Policy: `retention_policy.json` to control cleanup.
  * **Retention Policy Schema (`retention_policy.json`):**
    ```json
    {
      "retention_days": 7,
      "cleanup_interval_hours": 24
    }
    ```
  * **Backward Compatibility:**
      * This strategy is **100% backward compatible**. The new monitoring data and configuration are stored in separate directories, ensuring that existing scan outputs and workflows are completely unaffected.

-----

## Component Architecture

The enhancement will be implemented by extending the existing modular architecture with new, specialized components.

### New Components

#### **`MonitoringScanner(SystemScanner)`**

  * **Responsibility:** Manages the continuous, background collection of system metrics.
  * **Integration Points:** Inherits from `SystemScanner` to reuse WMI connection logic and credential handling. It will be instantiated and controlled by the Streamlit UI.
  * **Key Interfaces:** `start_monitoring()`, `stop_monitoring()`, `get_current_metrics()`.
  * **Dependencies:** `SystemScanner`, `config.py`, Python's `threading` module.

#### **`monitoring_dashboard.py`**

  * **Responsibility:** A new Streamlit page that presents the real-time visualization of metrics and alerts.
  * **Integration Points:** Will be added to the main application's navigation router. It will read data prepared by `monitoring_data.py`.
  * **Dependencies:** `streamlit`, `monitoring_data.py`, `alert_manager.py`.

#### **`monitoring_data.py`**

  * **Responsibility:** Handles all file I/O for time-series data, including writing new metric snapshots, reading historical data for trend analysis, and executing the data cleanup based on the retention policy.
  * **Integration Points:** Used by `MonitoringScanner` to persist data and by `monitoring_dashboard.py` to retrieve data for display.
  * **Dependencies:** `os`, `json`, `datetime`.

#### **`alert_manager.py`**

  * **Responsibility:** Checks the latest metrics against user-defined thresholds and manages the state of active alerts.
  * **Integration Points:** Consumes metrics from `MonitoringScanner` and provides alert status to `monitoring_dashboard.py`.
  * **Dependencies:** `config.py`.

### Component Interaction Diagram

```mermaid
graph TD
    subgraph "Existing Components"
        A[app_gui.py]
        B(SystemScanner)
    end
    
    subgraph "New Monitoring Module"
        C[monitoring_dashboard.py] -- "Controls" --> D(MonitoringScanner)
        D -- "Writes data via" --> E(monitoring_data.py)
        D -- "Provides metrics to" --> F(alert_manager.py)
        C -- "Reads data from" --> E
        C -- "Displays alerts from" --> F
    end

    D -- "Inherits from" --> B
    A -- "Navigates to" --> C
```

-----

## Source Tree Integration

New files will be integrated into the existing `src/` directory to maintain a consistent structure.

```text
Windows-System-Scanner-Pro/
└── src/
    ├── app_gui.py
    ├── scanner.py
    ├── config.py
    ├── logger.py
    ├── monitoring_dashboard.py  # New UI Page
    ├── monitoring_data.py       # New Data Handler
    └── alert_manager.py         # New Alert Handler
```

-----

## Testing Strategy

The testing strategy must validate the new functionality while ensuring no regressions are introduced to the existing scanning features.

  * **Unit Tests (`pytest`):** New unit tests will be created for `MonitoringScanner` (mocking the parent `SystemScanner`), `monitoring_data.py` (using temporary files), and `alert_manager.py`.
  * **Integration Tests:** A key integration test will run a standard scan operation while the monitoring background thread is active to ensure there is no resource contention or interference.
  * **Regression Tests:** The existing test suite must be run and pass completely after the new monitoring module is integrated.
  * **Performance Tests:** Manual or scripted tests will be conducted to verify that the NFRs for CPU and memory overhead are met.

-----

