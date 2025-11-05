"""
Monitoring Data Handling Module for Windows System Scanner Pro

This module is responsible for all file I/O operations related to the
real-time monitoring data. It handles writing metric snapshots, reading
historical data, and managing data retention policies.
"""

import os
import json
import glob
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

# Configure logger
logger = logging.getLogger("windows_scanner")

class MonitoringDataHandler:
    """
    Handles reading and writing of time-series monitoring data.
    """

    def __init__(self, base_data_dir: str = "output_files/monitoring"):
        """
        Initialize the data handler.
        Args:
            base_data_dir (str): The root directory for monitoring data.
        """
        self.base_data_dir = base_data_dir
        self.data_dir = os.path.join(self.base_data_dir, "data")
        self._ensure_directories()
        logger.info(f"MonitoringDataHandler initialized for directory: {self.data_dir}")

    def _ensure_directories(self):
        """Ensure that the necessary directories for storing data exist."""
        try:
            os.makedirs(self.data_dir, exist_ok=True)
        except OSError as e:
            logger.error(f"Failed to create monitoring data directory at {self.data_dir}: {e}", exc_info=True)
            raise

    def get_hourly_filepath(self, timestamp: datetime) -> str:
        """
        Generate a filepath for storing metrics based on the hour.
        Example: .../data/2025-09-15/system_metrics_14.json

        Args:
            timestamp (datetime): The timestamp of the metric snapshot.

        Returns:
            str: The full path to the hourly data file.
        """
        date_str = timestamp.strftime("%Y-%m-%d")
        hour_str = timestamp.strftime("%H")
        daily_dir = os.path.join(self.data_dir, date_str)
        os.makedirs(daily_dir, exist_ok=True)
        return os.path.join(daily_dir, f"system_metrics_{hour_str}.json")

    def write_metrics(self, metrics_data: Dict[str, Any]) -> bool:
        """
        Append a new metrics snapshot to the appropriate hourly data file.

        Args:
            metrics_data (Dict[str, Any]): The metric snapshot to write.

        Returns:
            bool: True if write was successful, False otherwise.
        """
        try:
            timestamp = datetime.now(tz=datetime.now().astimezone().tzinfo)
            filepath = self.get_hourly_filepath(timestamp)

            with open(filepath, "a") as f:
                f.write(json.dumps(metrics_data) + "\n")
            logger.debug(f"Successfully wrote metrics to {filepath}")
            return True
        except (IOError, TypeError) as e:
            logger.error(f"Failed to write metrics to file: {e}", exc_info=True)
            return False

    def read_metrics_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Read the most recent metric snapshots from the log files.

        Args:
            limit (int): The maximum number of recent records to return.

        Returns:
            List[Dict[str, Any]]: A list of the most recent metric data points.
        """
        history = []
        try:
            # Find all potential data files
            search_pattern = os.path.join(self.data_dir, "**", "system_metrics_*.json")
            all_files = glob.glob(search_pattern, recursive=True)

            # Sort files by name, which corresponds to date and hour, descending
            all_files.sort(reverse=True)

            for filepath in all_files:
                if len(history) >= limit:
                    break
                with open(filepath, "r") as f:
                    lines = f.readlines()
                    # Read lines in reverse to get the most recent entries first
                    for line in reversed(lines):
                        if len(history) >= limit:
                            break
                        history.append(json.loads(line))

            # The history is newest-first, so reverse it to get chronological order for charts
            history.reverse()
            return history
        except Exception as e:
            logger.error(f"Failed to read monitoring history: {e}", exc_info=True)
            return []