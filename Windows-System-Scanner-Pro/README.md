# Windows System Scanner Pro

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Framework](https://img.shields.io/badge/Framework-Streamlit-red.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A comprehensive Windows system scanning and reporting application designed for System Engineers and IT professionals. It efficiently collects, analyzes, and visualizes system configuration data, featuring advanced machine learning-powered anomaly detection to proactively identify potential issues.

## The Problem

In complex IT environments, maintaining a consistent and secure configuration across numerous Windows machines is a significant challenge. System Engineers need a tool to quickly gather detailed system information, compare configurations, monitor performance, and detect deviations from a baseline without manual effort.

## Key Features

This application provides a suite of tools accessible through an intuitive GUI to address these challenges:

*   ### 🖥️ Comprehensive System Scanning
    *   **Flexible Targeting:** Scan the local machine, remote systems via a list, or entire Active Directory OUs.
    *   **Deep Data Collection:** Gathers extensive data from Windows Management Instrumentation (WMI) and the system Registry.
    *   **Customizable Scans:** Select exactly which data points to collect (e.g., OS info, CPU, services, registry keys).

*   ### 📊 Live Performance Monitoring
    *   A real-time dashboard to monitor the performance of a single Windows machine.
    *   Tracks key metrics with a configurable refresh interval.

*   ### 🤖 ML-Powered Anomaly Detection
    *   Leverages machine learning (Isolation Forest) to analyze scan results and identify machines with unusual configurations.
    *   Pinpoints the specific features (e.g., a rare software version, abnormal resource usage) that make a system anomalous, complete with Z-scores and population means.

*   ### 📈 Interactive Data Visualization
    *   A powerful dashboard for comparing system data across multiple machines from a scan.
    *   Generates interactive charts (using Plotly) for:
        *   **Operating Systems:** Distribution, memory, and architecture.
        *   **Processors:** Core counts, clock speeds, and manufacturers.
        *   **Disk Storage:** Usage breakdowns and free space gauges.
        *   **Network:** Adapter speeds and vendor distribution.
        *   **Software:** Most common applications and software counts per machine.

*   ### 🗄️ Persistent Scan Database
    *   Automatically stores all scan results in a local SQLite database.
    *   Provides a GUI to browse, search, export, and manage historical scan data and sessions.

*   ### 📄 Flexible Reporting
    *   Export scan results into multiple formats, including **JSON**, **CSV**, and **Excel** for external analysis or record-keeping.

## Technology Stack

*   **Backend:** Python 3.11+
*   **GUI:** Streamlit
*   **Database:** SQLite with SQLAlchemy
*   **Data Analysis:** Pandas, Scikit-learn
*   **Visualization:** Plotly

## Getting Started

### Prerequisites

*   Python 3.10 or newer
*   A Windows system is required for full functionality.
*   Administrator privileges are needed for certain WMI and Registry queries.

### Installation & Running

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/your-repo/Windows-System-Scanner-Pro.git
    cd Windows-System-Scanner-Pro
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    # On Windows
    python -m venv venv
    .\venv\Scripts\activate
    ```
    ```bash
    # On macOS/Linux
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install the required dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run the application:**
    ```bash
    streamlit run src/app_gui.py
    ```
    Your web browser will open with the application's GUI.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
