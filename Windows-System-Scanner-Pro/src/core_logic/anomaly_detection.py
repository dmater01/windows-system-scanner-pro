"""
Anomaly Detection Module for Windows System Scanner Pro

This module provides machine learning-based anomaly detection capabilities
to identify unusual patterns in scan results data.
"""

import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Any, Tuple, Optional, Union
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from collections import defaultdict

# Get the configured logger
logger = logging.getLogger("windows_scanner")

class AnomalyDetector:
    """
    Machine learning-based anomaly detector for system scan results.
    
    This class provides methods to:
    - Process and structure scan data for analysis
    - Train anomaly detection models
    - Identify anomalies in system configurations
    - Explain detected anomalies
    """
    
    def __init__(self, contamination: float = 0.1):
        """
        Initialize the anomaly detector.
        
        Args:
            contamination: Expected proportion of outliers in the data (0.0 to 0.5)
        """
        self.contamination = contamination
        self.models = {}  # Data type -> trained model
        self.scalers = {}  # Data type -> data scaler
        self.feature_names = {}  # Data type -> list of feature names
        self.baseline_stats = {}  # Data type -> feature -> statistics
        logger.info(f"Initialized anomaly detector with contamination={contamination}")
        
    def extract_features(self, scan_data: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
        """
        Extract relevant features from scan data for anomaly detection.
        
        Args:
            scan_data: Dictionary containing scan results for multiple machines
            
        Returns:
            Dictionary mapping data types to DataFrames of extracted features
        """
        feature_dfs = {}
        
        try:
            # Track all observed keys to create consistent feature sets
            all_features = defaultdict(set)
            
            # First pass: collect all possible feature keys for each data category
            for hostname, machine_data in scan_data.items():
                # Process WMI data
                if "wmi_data" in machine_data:
                    for wmi_class, wmi_instances in machine_data["wmi_data"].items():
                        if isinstance(wmi_instances, list):
                            # For each instance in this class, collect all properties
                            for instance in wmi_instances:
                                if isinstance(instance, dict):
                                    all_features[f"wmi_{wmi_class}"].update(instance.keys())
                
                # Process Registry data
                if "registry_data" in machine_data:
                    for reg_key, reg_values in machine_data["registry_data"].items():
                        if isinstance(reg_values, dict):
                            all_features[f"reg_{reg_key}"].update(reg_values.keys())
            
            # Second pass: create properly structured feature DataFrames
            for data_type, features in all_features.items():
                if not features:
                    continue
                    
                # Convert to sorted list for consistent ordering
                feature_list = sorted(list(features))
                rows = []
                
                # Extract the actual feature values for each machine
                for hostname, machine_data in scan_data.items():
                    if data_type.startswith("wmi_"):
                        # Extract WMI class name
                        wmi_class = data_type[4:]  # Remove "wmi_" prefix
                        
                        if "wmi_data" in machine_data and wmi_class in machine_data["wmi_data"]:
                            wmi_instances = machine_data["wmi_data"][wmi_class]
                            
                            # For simplicity, we'll use the first instance for each class
                            # More sophisticated approaches would aggregate multiple instances
                            if isinstance(wmi_instances, list) and wmi_instances:
                                instance = wmi_instances[0]
                                row = {"hostname": hostname}
                                
                                # Extract each feature, using None for missing features
                                for feature in feature_list:
                                    if isinstance(instance, dict):
                                        row[feature] = instance.get(feature)
                                
                                rows.append(row)
                    
                    elif data_type.startswith("reg_"):
                        # Extract Registry key name
                        reg_key = data_type[4:]  # Remove "reg_" prefix
                        
                        if "registry_data" in machine_data and reg_key in machine_data["registry_data"]:
                            reg_values = machine_data["registry_data"][reg_key]
                            
                            if isinstance(reg_values, dict):
                                row = {"hostname": hostname}
                                
                                # Extract each feature, using None for missing features
                                for feature in feature_list:
                                    row[feature] = reg_values.get(feature)
                                
                                rows.append(row)
                
                # Create DataFrame if we have data
                if rows:
                    df = pd.DataFrame(rows)
                    df.set_index("hostname", inplace=True)
                    feature_dfs[data_type] = df
                    
                    # Log the number of features found
                    logger.info(f"Extracted {len(feature_list)} features for {data_type} from {len(rows)} machines")
        
        except Exception as e:
            logger.error(f"Error extracting features: {e}", exc_info=True)
        
        return feature_dfs
    
    def preprocess_data(self, feature_df: pd.DataFrame) -> Tuple[np.ndarray, List[str]]:
        """
        Preprocess features for model training/inference.
        
        Args:
            feature_df: DataFrame containing features
            
        Returns:
            Tuple of (processed feature array, list of feature names)
        """
        # Make a copy to avoid modifying the original
        df = feature_df.copy()
        
        # Select only numeric and boolean columns (convert booleans to 0/1)
        numeric_cols = []
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                numeric_cols.append(col)
            elif pd.api.types.is_bool_dtype(df[col]):
                df[col] = df[col].astype(int)
                numeric_cols.append(col)
                
        # Return early if no numeric features
        if not numeric_cols:
            logger.warning("No numeric features found for anomaly detection")
            return np.array([]), []
            
        # Fill NaN values with mean for each column
        df_numeric = df[numeric_cols].fillna(df[numeric_cols].mean())
        
        # Convert any remaining NaNs to 0 (in case entire column was NaN)
        df_numeric = df_numeric.fillna(0)
        
        # Return the numpy array and feature names
        return df_numeric.values, numeric_cols
    
    def calculate_baseline_stats(self, feature_df: pd.DataFrame, feature_names: List[str]) -> Dict[str, Dict[str, float]]:
        """
        Calculate baseline statistics for features.
        
        Args:
            feature_df: DataFrame containing features
            feature_names: List of feature names to calculate stats for
            
        Returns:
            Dictionary mapping features to their statistics
        """
        stats = {}
        
        for feature in feature_names:
            if feature in feature_df:
                feature_data = feature_df[feature]
                
                # Skip non-numeric features
                if not pd.api.types.is_numeric_dtype(feature_data):
                    continue
                
                # Calculate basic statistics
                stats[feature] = {
                    "mean": feature_data.mean(),
                    "median": feature_data.median(),
                    "std": feature_data.std(),
                    "min": feature_data.min(),
                    "max": feature_data.max()
                }
        
        return stats
    
    def train(self, scan_data: Dict[str, Any]) -> None:
        """
        Train anomaly detection models on the provided scan data.
        
        Args:
            scan_data: Dictionary containing scan results for multiple machines
        """
        try:
            # Extract features from scan data
            feature_dfs = self.extract_features(scan_data)
            
            if not feature_dfs:
                logger.warning("No features extracted from scan data, cannot train models")
                return
                
            # Train a model for each data type
            for data_type, df in feature_dfs.items():
                logger.info(f"Training anomaly detection model for {data_type} with {df.shape[0]} samples")
                
                # Preprocess the data
                X, feature_names = self.preprocess_data(df)
                
                if X.size == 0:
                    logger.warning(f"No usable numeric features for {data_type}, skipping")
                    continue
                
                # Store feature names for later interpretation
                self.feature_names[data_type] = feature_names
                
                # Calculate baseline statistics for interpreting anomalies
                self.baseline_stats[data_type] = self.calculate_baseline_stats(df, feature_names)
                
                # Standardize the features
                scaler = StandardScaler()
                X_scaled = scaler.fit_transform(X)
                self.scalers[data_type] = scaler
                
                # Train an Isolation Forest model
                model = IsolationForest(
                    contamination=self.contamination,
                    random_state=42,
                    n_estimators=100
                )
                model.fit(X_scaled)
                
                # Store the trained model
                self.models[data_type] = model
                
                logger.info(f"Successfully trained model for {data_type} with {len(feature_names)} features")
                
        except Exception as e:
            logger.error(f"Error training anomaly detection models: {e}", exc_info=True)
    
    def detect_anomalies(self, scan_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Detect anomalies in scan data using trained models.
        
        Args:
            scan_data: Dictionary containing scan results
            
        Returns:
            Dictionary with anomaly results for each machine
        """
        results = {}
        
        try:
            # Extract features from scan data
            feature_dfs = self.extract_features(scan_data)
            
            if not feature_dfs:
                logger.warning("No features extracted from scan data, cannot detect anomalies")
                return {}
                
            # Check for anomalies in each data type
            for data_type, df in feature_dfs.items():
                # Skip if no model was trained for this data type
                if data_type not in self.models or data_type not in self.scalers:
                    logger.warning(f"No trained model available for {data_type}, skipping")
                    continue
                
                # Preprocess the data
                X, feature_names = self.preprocess_data(df)
                
                if X.size == 0:
                    logger.warning(f"No usable numeric features for {data_type}, skipping")
                    continue
                
                # Standardize the features
                X_scaled = self.scalers[data_type].transform(X)
                
                # Get anomaly predictions (-1 for outliers, 1 for inliers)
                model = self.models[data_type]
                predictions = model.predict(X_scaled)
                
                # Get anomaly scores (negative values indicate outliers, lower is more anomalous)
                anomaly_scores = model.decision_function(X_scaled)
                
                # Find the anomalous machines
                hostnames = df.index.tolist()
                
                # For machines with anomalies, calculate feature importance
                for i, hostname in enumerate(hostnames):
                    if hostname not in results:
                        results[hostname] = {
                            "is_anomalous": False,
                            "anomalies": []
                        }
                    
                    # Check if anomaly was detected
                    if predictions[i] == -1:
                        # Record that this machine has anomalies
                        results[hostname]["is_anomalous"] = True
                        
                        # Create anomaly metadata
                        anomaly_info = {
                            "data_type": data_type,
                            "anomaly_score": float(anomaly_scores[i]),
                            "anomalous_features": self._identify_anomalous_features(
                                df.loc[hostname], data_type, X_scaled[i], feature_names
                            )
                        }
                        
                        # Add to the list of anomalies for this machine
                        results[hostname]["anomalies"].append(anomaly_info)
            
            # Sort anomalies by severity (most anomalous first)
            for hostname in results:
                if results[hostname]["anomalies"]:
                    results[hostname]["anomalies"].sort(
                        key=lambda x: x["anomaly_score"]
                    )
                    
            logger.info(f"Completed anomaly detection for {len(results)} machines")
                    
        except Exception as e:
            logger.error(f"Error detecting anomalies: {e}", exc_info=True)
        
        return results
    
    def _identify_anomalous_features(
        self, 
        machine_data: pd.Series, 
        data_type: str, 
        scaled_values: np.ndarray, 
        feature_names: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Identify which features are most anomalous.
        
        Args:
            machine_data: Series containing the machine's data
            data_type: Type of data being analyzed
            scaled_values: Standardized feature values
            feature_names: Names of the features
            
        Returns:
            List of dicts with anomalous feature information
        """
        anomalous_features = []
        
        # Get the baseline stats for this data type
        baseline = self.baseline_stats.get(data_type, {})
        
        # Check each feature for extreme values
        for i, feature_name in enumerate(feature_names):
            # Skip if feature not in baseline
            if feature_name not in baseline:
                continue
                
            # Get the standardized value
            scaled_value = scaled_values[i]
            
            # Values beyond 2.5 standard deviations might be anomalous
            if abs(scaled_value) > 2.5:
                raw_value = machine_data[feature_name]
                feature_stats = baseline[feature_name]
                
                # Calculate z-score from raw data
                z_score = (raw_value - feature_stats["mean"]) / feature_stats["std"] if feature_stats["std"] > 0 else 0
                
                # Determine if value is high or low
                direction = "high" if z_score > 0 else "low"
                
                # Add this feature to the anomalous features
                anomalous_features.append({
                    "feature": feature_name,
                    "value": float(raw_value) if isinstance(raw_value, (int, float)) else str(raw_value),
                    "z_score": float(z_score),
                    "direction": direction,
                    "typical_range": [
                        float(feature_stats["mean"] - 2 * feature_stats["std"]),
                        float(feature_stats["mean"] + 2 * feature_stats["std"])
                    ],
                    "population_mean": float(feature_stats["mean"]),
                    "population_median": float(feature_stats["median"])
                })
        
        # Sort by absolute z-score (most extreme first)
        anomalous_features.sort(key=lambda x: abs(x["z_score"]), reverse=True)
        
        return anomalous_features