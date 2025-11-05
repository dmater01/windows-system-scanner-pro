"""
Scan History Module for Windows System Scanner Pro

This module provides functionality for storing, retrieving, and managing
scan history information.
"""

import os
import json
import glob
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Union

# Get the configured logger
logger = logging.getLogger("windows_scanner")

class ScanHistoryManager:
    """
    Manages the storage and retrieval of scan history information.
    
    This class provides methods for:
    - Recording scan execution details
    - Retrieving scan history records
    - Searching and filtering scan history
    """
    
    def __init__(self, history_dir: str = "scan_history"):
        """
        Initialize the scan history manager.
        
        Args:
            history_dir: Directory where scan history records are stored
        """
        self.history_dir = history_dir
        self._ensure_history_dir()
        
    def _ensure_history_dir(self) -> None:
        """Ensure the history directory exists."""
        try:
            os.makedirs(self.history_dir, exist_ok=True)
            logger.info(f"Scan history directory ensured: {self.history_dir}")
        except Exception as e:
            logger.error(f"Failed to create scan history directory: {e}", exc_info=True)
            
    def record_scan(self, scan_details: Dict[str, Any]) -> Optional[str]:
        """
        Record details of a completed scan to the history.
        
        Args:
            scan_details: Dictionary containing scan details
                Must include: timestamp, targets, scan_config, results_summary
                
        Returns:
            Path to the saved history record if successful, None otherwise
        """
        try:
            # Ensure we have a timestamp
            if 'timestamp' not in scan_details:
                scan_details['timestamp'] = datetime.now().isoformat()
                
            # Create a unique filename
            scan_id = scan_details.get('scan_id', datetime.now().strftime("%Y%m%d_%H%M%S"))
            filename = f"scan_{scan_id}.json"
            filepath = os.path.join(self.history_dir, filename)
            
            # Write the scan details to the history file
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(scan_details, f, indent=2)
                
            logger.info(f"Recorded scan history: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to record scan history: {e}", exc_info=True)
            return None
            
    def get_scan_history(self, limit: Optional[int] = None, order_by: str = 'timestamp', 
                         order_desc: bool = True) -> List[Dict[str, Any]]:
        """
        Retrieve scan history records, sorted and limited as specified.
        
        Args:
            limit: Maximum number of records to return (None for all)
            order_by: Field to sort by (default: timestamp)
            order_desc: Sort in descending order if True
            
        Returns:
            List of scan history records
        """
        try:
            # Get all history files
            history_files = glob.glob(os.path.join(self.history_dir, "scan_*.json"))
            
            if not history_files:
                logger.info("No scan history records found")
                return []
                
            # Load all history records
            history_records = []
            for file_path in history_files:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        record = json.load(f)
                        # Add the file path for reference
                        record['file_path'] = file_path
                        history_records.append(record)
                except Exception as e:
                    logger.warning(f"Failed to load history record {file_path}: {e}")
                    
            # Sort the records
            if history_records and order_by in history_records[0]:
                history_records.sort(key=lambda x: x.get(order_by, ""), reverse=order_desc)
            
            # Apply limit if specified
            if limit is not None and limit > 0:
                history_records = history_records[:limit]
                
            return history_records
            
        except Exception as e:
            logger.error(f"Failed to retrieve scan history: {e}", exc_info=True)
            return []
            
    def search_scan_history(self, search_criteria: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Search scan history records based on specified criteria.
        
        Args:
            search_criteria: Dictionary of field/value pairs to match
            
        Returns:
            List of matching scan history records
        """
        try:
            # Get all history records
            all_records = self.get_scan_history()
            
            if not all_records:
                return []
                
            # Filter based on search criteria
            matching_records = []
            for record in all_records:
                match = True
                for field, value in search_criteria.items():
                    if field not in record or record[field] != value:
                        match = False
                        break
                
                if match:
                    matching_records.append(record)
                    
            return matching_records
            
        except Exception as e:
            logger.error(f"Failed to search scan history: {e}", exc_info=True)
            return []
            
    def get_scan_details(self, scan_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information for a specific scan.
        
        Args:
            scan_id: ID of the scan to retrieve
            
        Returns:
            Dictionary with scan details if found, None otherwise
        """
        try:
            # Construct the expected file path
            filepath = os.path.join(self.history_dir, f"scan_{scan_id}.json")
            
            # Check if the file exists
            if not os.path.exists(filepath):
                logger.warning(f"Scan record not found: {scan_id}")
                return None
                
            # Load the scan details
            with open(filepath, 'r', encoding='utf-8') as f:
                scan_details = json.load(f)
                
            return scan_details
            
        except Exception as e:
            logger.error(f"Failed to retrieve scan details for {scan_id}: {e}", exc_info=True)
            return None
            
    def delete_scan_record(self, scan_id: str) -> bool:
        """
        Delete a scan history record.
        
        Args:
            scan_id: ID of the scan to delete
            
        Returns:
            True if deleted successfully, False otherwise
        """
        try:
            # Construct the expected file path
            filepath = os.path.join(self.history_dir, f"scan_{scan_id}.json")
            
            # Check if the file exists
            if not os.path.exists(filepath):
                logger.warning(f"Cannot delete scan record, not found: {scan_id}")
                return False
                
            # Delete the file
            os.remove(filepath)
            logger.info(f"Deleted scan history record: {scan_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete scan record {scan_id}: {e}", exc_info=True)
            return False