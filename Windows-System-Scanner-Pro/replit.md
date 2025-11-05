# Windows System Scanner Pro - Architecture Guide

## Overview

Windows System Scanner Pro is a comprehensive tool for scanning, analyzing, and reporting on Windows system configurations. The application leverages Windows Management Instrumentation (WMI), Windows Registry, and other Windows-specific APIs to collect detailed information about hardware, software, and security settings on Windows systems.

The application provides a user-friendly interface built with Streamlit, allowing users to configure scan options, run scans, view results, and generate reports in multiple formats.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

Windows System Scanner Pro follows a modular monolithic architecture, organized into these key layers:

1. **Presentation Layer**: A Streamlit-based GUI that handles user interaction and displays scan results.
2. **Core Logic Layer**: Contains the scanning engine that interfaces with Windows APIs for data collection.
3. **Data Layer**: Handles data transformation and storage for scan results and reports.

The application is designed to run locally on Windows systems, with optional capability to scan remote Windows machines given appropriate credentials. No database is required as the application stores scan results as files in the configured output directory.

## Key Components

### Presentation Layer
- **app_gui.py**: The main Streamlit application that provides the user interface for configuring and running scans, and viewing results.
- **.streamlit/config.toml**: Configuration file for Streamlit theming and server settings.

### Core Logic Layer
- **scanner.py**: Contains the `SystemScanner` class that handles connections to WMI and other Windows APIs, and performs the scanning operations.
- **config.py**: Defines configuration options for WMI and Registry scans, including default settings.
- **logger.py**: Provides logging functionality for the application, writing to both console and rotating log files.

### Data Management
- **output_files/**: Directory for storing scan results in various formats (JSON, CSV, HTML, XLSX).
- **log_files/**: Directory for application logs.

## Data Flow

1. **Scan Configuration**: 
   - User selects scan options through the Streamlit UI
   - Configuration is validated and passed to the scanning engine

2. **Data Collection**:
   - The scanning engine connects to WMI/Registry (local or remote)
   - Requested data is collected according to configuration
   - Results are aggregated and normalized

3. **Results Processing**:
   - Scan data is formatted for display in the UI
   - Reports are generated in selected formats
   - Data is saved to the output directory

## External Dependencies

### Core Dependencies
- **Streamlit (~1.20.0)**: Provides the web-based user interface.
- **pywin32 (~306)**: Enables Windows-specific API access.
- **WMI (~1.5.1)**: Provides access to Windows Management Instrumentation.
- **lxml (~4.9.3)**: Used for XML processing in report generation.
- **openpyxl (~3.1.2)**: Handles Excel file generation for reports.

### Development Dependencies
- **Flake8**: Linting tool for code quality.
- **Black**: Code formatter for consistent style.
- **MyPy**: Static type checker.
- **pytest**: Testing framework.

## Deployment Strategy

The application is designed for local deployment on Windows machines. The deployment process is straightforward:

1. Clone the repository and set up a Python virtual environment
2. Install dependencies via requirements.txt
3. Run the application with `streamlit run src/app_gui.py`

For the Replit environment, the application is configured to deploy using autoscaling and runs via the command specified in the `.replit` file:
```
streamlit run src/app_gui.py --server.port 5000
```

### Data Storage
- Scan results are stored as files in the `output_files/` directory
- Application logs are stored in the `log_files/` directory
- No external database is required for the MVP

### Security Considerations
- The application requires administrator privileges for certain scan operations
- Remote scanning capabilities require proper authentication credentials
- The application does not expose any web APIs or services externally