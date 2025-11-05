"""
Anomaly Detection Dashboard for Windows System Scanner Pro

This module provides the UI for analyzing system data with
machine learning-based anomaly detection.
"""

import streamlit as st
import os
import json
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Any, Optional

from src.core_logic.scan_history import ScanHistoryManager
from src.core_logic.anomaly_detection import AnomalyDetector
from src.core_logic.logger import setup_logger

# Setup logging
logger = setup_logger()

def load_scan_data(scan_id: str) -> Optional[Dict[str, Any]]:
    """
    Load scan data from a history record or JSON file.
    
    Args:
        scan_id: ID of the scan to analyze
        
    Returns:
        Dictionary of scan data if found, None otherwise
    """
    try:
        # Initialize history manager to get scan details
        history_manager = ScanHistoryManager()
        scan_details = history_manager.get_scan_details(scan_id)
        
        if not scan_details:
            logger.warning(f"No scan details found for ID: {scan_id}")
            return None
            
        # Check if we have a report path
        if "report_paths" in scan_details and "json" in scan_details["report_paths"]:
            report_path = scan_details["report_paths"]["json"]
            
            # Load the JSON report
            if os.path.exists(report_path):
                with open(report_path, 'r') as f:
                    scan_data = json.load(f)
                logger.info(f"Loaded scan data from {report_path}")
                return scan_data
            else:
                logger.warning(f"Report file not found: {report_path}")
        else:
            logger.warning(f"No JSON report path found for scan {scan_id}")
            
    except Exception as e:
        logger.error(f"Error loading scan data: {e}", exc_info=True)
        
    return None

def format_timestamp(timestamp_str: str) -> str:
    """Convert ISO timestamp to a human-readable format."""
    try:
        dt = datetime.fromisoformat(timestamp_str)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return timestamp_str or "Unknown"

def anomaly_detection_page():
    """
    Display the anomaly detection dashboard.
    
    This function renders the anomaly detection UI, allowing users to:
    - Select scan data to analyze
    - Run anomaly detection algorithms
    - View and interpret detected anomalies
    """
    st.title("Anomaly Detection Dashboard")
    
    # Describe the feature
    st.write("""
    Analyze scan results using machine learning to identify unusual system configurations 
    and potential issues. Select a completed scan to analyze.
    """)
    
    # Initialize history manager
    history_manager = ScanHistoryManager()
    
    # Get available scans from history
    available_scans = history_manager.get_scan_history(limit=20)
    
    if not available_scans:
        st.info("No scan history found. Complete a scan first to use the anomaly detection feature.")
        return
    
    # Create a selection list for available scans
    scan_options = []
    for scan in available_scans:
        # Get basic scan info
        scan_id = scan.get("scan_id", "Unknown")
        timestamp = format_timestamp(scan.get("timestamp", ""))
        target_count = scan.get("targets", {}).get("total", 0)
        
        # Create a display name
        display_name = f"{timestamp} - {target_count} targets (ID: {scan_id})"
        scan_options.append({"display": display_name, "id": scan_id})
    
    # Allow user to select a scan
    selected_scan_display = st.selectbox(
        "Select a scan to analyze:",
        options=[option["display"] for option in scan_options],
        index=0
    )
    
    # Get the scan ID from the selection
    selected_scan_id = next(
        (option["id"] for option in scan_options if option["display"] == selected_scan_display),
        None
    )
    
    if selected_scan_id:
        # Configuration options
        with st.expander("Anomaly Detection Configuration", expanded=False):
            contamination = st.slider(
                "Expected anomaly percentage (contamination):",
                min_value=0.01,
                max_value=0.3,
                value=0.1,
                step=0.01,
                help="The expected percentage of machines with unusual configuration. Higher values will flag more machines as anomalous."
            )
            
            st.write("##### Data Types to Analyze")
            analyze_wmi = st.checkbox("WMI Data", value=True)
            analyze_registry = st.checkbox("Registry Data", value=True)
        
        # Button to run analysis
        if st.button("Run Anomaly Detection", key="run_anomaly_detection"):
            # Load the selected scan data
            scan_data = load_scan_data(selected_scan_id)
            
            if not scan_data:
                st.error("Could not load scan data. Ensure the scan has a JSON report.")
            else:
                # Show a progress message
                with st.spinner("Analyzing system data for anomalies..."):
                    try:
                        # Initialize the anomaly detector
                        detector = AnomalyDetector(contamination=contamination)
                        
                        # Extract features and train the model
                        st.info("Training anomaly detection model on scan data...")
                        detector.train(scan_data)
                        
                        # Detect anomalies
                        st.info("Detecting anomalies in system configurations...")
                        anomaly_results = detector.detect_anomalies(scan_data)
                        
                        # Display results
                        if not anomaly_results:
                            st.warning("No results generated from anomaly detection.")
                        else:
                            # Determine machines with anomalies
                            anomalous_machines = [
                                hostname for hostname, result in anomaly_results.items()
                                if result.get("is_anomalous", False)
                            ]
                            
                            # Display summary
                            st.subheader("Anomaly Detection Results")
                            total_machines = len(anomaly_results)
                            anomaly_count = len(anomalous_machines)
                            
                            # Create metrics
                            col1, col2, col3 = st.columns(3)
                            col1.metric("Total Machines", total_machines)
                            col2.metric("Machines with Anomalies", anomaly_count)
                            col3.metric("Anomaly Rate", f"{(anomaly_count / total_machines * 100):.1f}%")
                            
                            # Create tabs for different views
                            result_tabs = st.tabs(["Anomalous Machines", "All Results"])
                            
                            # Tab for anomalous machines
                            with result_tabs[0]:
                                if not anomalous_machines:
                                    st.info("No anomalies detected in the scan data.")
                                else:
                                    st.write(f"Found {len(anomalous_machines)} machines with unusual configurations:")
                                    
                                    # Display each anomalous machine
                                    for hostname in anomalous_machines:
                                        machine_results = anomaly_results[hostname]
                                        
                                        with st.expander(f"Machine: {hostname}", expanded=False):
                                            # Display anomaly details for this machine
                                            for anomaly in machine_results.get("anomalies", []):
                                                data_type = anomaly.get("data_type", "Unknown")
                                                score = anomaly.get("anomaly_score", 0.0)
                                                
                                                st.markdown(f"##### Anomaly detected in {data_type}")
                                                st.write(f"Anomaly score: {score:.3f}")
                                                
                                                # Display anomalous features
                                                features = anomaly.get("anomalous_features", [])
                                                if features:
                                                    # Create a DataFrame for better display
                                                    feature_data = {
                                                        "Feature": [],
                                                        "Value": [],
                                                        "Population Mean": [],
                                                        "Z-Score": [],
                                                        "Status": []
                                                    }
                                                    
                                                    for feature in features:
                                                        feature_data["Feature"].append(feature.get("feature", ""))
                                                        feature_data["Value"].append(feature.get("value", ""))
                                                        feature_data["Population Mean"].append(feature.get("population_mean", ""))
                                                        
                                                        z_score = feature.get("z_score", 0)
                                                        feature_data["Z-Score"].append(f"{z_score:.2f}")
                                                        
                                                        # Add a status description
                                                        if z_score > 0:
                                                            status = f"Unusually high" if z_score > 3 else "Higher than normal"
                                                        else:
                                                            status = f"Unusually low" if z_score < -3 else "Lower than normal"
                                                            
                                                        feature_data["Status"].append(status)
                                                    
                                                    # Display as a table with color highlighting
                                                    df = pd.DataFrame(feature_data)
                                                    
                                                    # Add visualization of the anomalies with a horizontal bar chart
                                                    if len(df) > 0:
                                                        chart_data = pd.DataFrame({
                                                            "Feature": df["Feature"],
                                                            "Z-Score": [float(z.replace("−", "-")) if isinstance(z, str) else z for z in df["Z-Score"]]
                                                        })
                                                        
                                                        # Create a bar chart of z-scores
                                                        st.bar_chart(
                                                            chart_data.set_index("Feature"),
                                                            color=["#FF5555" if abs(z) > 3 else "#FFA500" for z in chart_data["Z-Score"]]
                                                        )
                                                        
                                                    # Show the detailed data table
                                                    st.dataframe(df, use_container_width=True)
                                                    
                                                    # Provide an explanation
                                                    if len(features) > 0:
                                                        top_feature = features[0]
                                                        feature_name = top_feature.get("feature", "")
                                                        direction = top_feature.get("direction", "")
                                                        
                                                        explanation = f"This machine has a {direction} value for '{feature_name}' "
                                                        explanation += f"compared to other machines in the scan."
                                                        
                                                        st.info(explanation)
                                                else:
                                                    st.write("No specific anomalous features identified.")
                            
                            # Tab for all results
                            with result_tabs[1]:
                                # Create a summary table of all machines
                                summary_data = {
                                    "Hostname": [],
                                    "Anomalous": [],
                                    "Anomaly Count": [],
                                    "Most Anomalous Data Type": []
                                }
                                
                                for hostname, result in anomaly_results.items():
                                    is_anomalous = result.get("is_anomalous", False)
                                    anomalies = result.get("anomalies", [])
                                    
                                    summary_data["Hostname"].append(hostname)
                                    summary_data["Anomalous"].append("Yes" if is_anomalous else "No")
                                    summary_data["Anomaly Count"].append(len(anomalies))
                                    
                                    if anomalies:
                                        most_anomalous = anomalies[0].get("data_type", "Unknown")
                                        summary_data["Most Anomalous Data Type"].append(most_anomalous)
                                    else:
                                        summary_data["Most Anomalous Data Type"].append("None")
                                
                                # Display the summary table
                                summary_df = pd.DataFrame(summary_data)
                                st.dataframe(summary_df)
                    
                    except Exception as e:
                        logger.error(f"Error during anomaly detection: {e}", exc_info=True)
                        st.error(f"An error occurred during anomaly detection: {str(e)}")
    else:
        st.warning("No scan selected. Please select a scan to analyze.")

if __name__ == "__main__":
    anomaly_detection_page()