"""
Target Management Module for Windows System Scanner Pro

This module provides functionality for managing scan target computers,
including parsing target files, domain lookups, and Active Directory integration.
"""

import sys
from typing import List, Optional, IO, Dict, Any
import logging

# Get the configured logger
logger = logging.getLogger("windows_scanner")

# Import Windows-specific modules if on Windows
if sys.platform == "win32":
    try:
        import win32net
        import win32netcon
        import pywintypes
        import pythoncom
        import win32com.client
        import ntsecuritycon
    except ImportError as e:
        logger.warning(f"Could not import Windows-specific modules: {e}")

def parse_target_file(file_io: IO[bytes]) -> List[str]:
    """
    Parses an uploaded text file to extract a list of target computers.
    
    Args:
        file_io: A file-like object containing the uploaded text file
        
    Returns:
        A list of computer hostnames or IP addresses
        
    Raises:
        ValueError: If the file cannot be properly decoded or processed
    """
    targets = []
    try:
        # Read the file content
        file_io.seek(0)  # Reset file pointer to beginning
        content = file_io.read().decode('utf-8')
        lines = content.splitlines()
        for line in lines:
            stripped_line = line.strip()
            if stripped_line and not stripped_line.startswith('#'):  # Ignore empty lines and comments
                targets.append(stripped_line)
        logger.info(f"Successfully parsed {len(targets)} targets from file.")
    except UnicodeDecodeError as e:
        logger.error(f"Error decoding file: {e}")
        raise ValueError("File does not appear to be a valid UTF-8 text file.")
    except Exception as e:
        logger.error(f"An unexpected error occurred during file parsing: {e}")
        raise ValueError(f"Could not process file: {e}")
    return targets

def get_computers_from_domain(domain_name: str, username: Optional[str] = None, 
                             password: Optional[str] = None) -> List[str]:
    """
    Retrieves a list of computers from the specified domain.
    
    On Windows, this uses the NetServerEnum API to query domain controllers.
    On non-Windows platforms, this returns a simulated list for development/testing.
    
    Args:
        domain_name: The name of the domain to query
        username: Optional username for domain authentication
        password: Optional password for domain authentication
        
    Returns:
        A list of computer hostnames in the domain (excluding system accounts ending with $)
        
    Raises:
        ConnectionError: If domain enumeration fails due to connection issues
        Exception: For other unexpected errors during enumeration
    """
    computers = []
    
    if sys.platform != "win32":
        # Development mode for non-Windows platforms (like Replit)
        logger.warning(f"Domain enumeration not available on non-Windows platforms. Using simulated data for '{domain_name}'")
        
        # Simulate domain computers for development/testing
        if domain_name.lower() == "test.local":
            computers = ["PC01", "PC02", "SRV01", "LAPTOP01"]
        elif domain_name.lower() == "corp.example.com":
            computers = ["DESKTOP001", "DESKTOP002", "SERVER001", "SERVER002", "LAPTOP001"]
        else:
            # Generate some sample computers based on domain name prefix
            domain_prefix = domain_name.split('.')[0].upper()
            computers = [
                f"{domain_prefix}-SRV01",
                f"{domain_prefix}-SRV02",
                f"{domain_prefix}-WKS01",
                f"{domain_prefix}-WKS02",
                f"{domain_prefix}-LAPTOP01"
            ]
        
        logger.info(f"Simulated {len(computers)} computers for domain '{domain_name}'")
        return computers
    
    # Windows-specific implementation
    try:
        logger.info(f"Attempting to enumerate computers in domain '{domain_name}'")
        
        # Initialize variables for server enumeration
        resume_handle = 0
        level = 101  # Detailed server info level
        
        # Get primary domain controller
        # In a real implementation, this would use NetGetDCName or similar
        # For now, we assume we can connect to the domain using the domain name
        server = domain_name
        
        # Determine if we need to use credentials
        use_credentials = username is not None and password is not None
        if use_credentials:
            logger.info(f"Using provided credentials for user '{username}'")
            # In a real implementation, this would include logic to establish
            # a secure connection using the credentials
        
        # Loop to retrieve all servers (pagination handling)
        while True:
            try:
                # Call NetServerEnum to get servers in the domain
                # Note: In an actual Windows environment, this would need to be
                # carefully tested with different domain configurations
                entries, total, resume_handle = win32net.NetServerEnum(
                    server, 
                    level,
                    win32netcon.SV_TYPE_ALL,  # Look for all server types
                    domain_name,
                    resume_handle,
                    win32netcon.MAX_PREFERRED_LENGTH
                )
                
                # Process the entries
                for server_info in entries:
                    # Filter out system accounts (ending with $)
                    server_name = server_info['sv101_name']
                    if not server_name.endswith('$'):
                        computers.append(server_name)
                
                # If no more entries, break the loop
                if resume_handle == 0:
                    break
                    
            except pywintypes.error as api_error:
                error_code = api_error.args[0]
                if error_code == 259:  # ERROR_NO_MORE_ITEMS
                    break  # No more items, exit loop
                else:
                    # Re-raise other errors
                    raise
        
        logger.info(f"Found {len(computers)} computers in domain '{domain_name}'")
            
    except NameError as e:
        # This will occur if win32net is not properly imported
        logger.error(f"Windows API modules not available: {e}")
        raise Exception(f"Windows API modules required for domain enumeration are not available: {e}")
        
    except pywintypes.error as e:
        logger.error(f"Windows API Error enumerating domain '{domain_name}': {e}")
        # Handle different error codes with more specific messages
        error_code = e.args[0]
        error_message = e.args[2] if len(e.args) > 2 else str(e)
        
        if error_code in (5, 1326):  # Access denied or logon failure
            raise ConnectionError(f"Access denied to domain '{domain_name}'. Check credentials and permissions.")
        elif error_code in (53, 1722):  # Network path not found or RPC server unavailable
            raise ConnectionError(f"Cannot connect to domain '{domain_name}': {error_message}")
        else:
            raise ConnectionError(f"Failed to enumerate domain '{domain_name}': {error_message}")
    
    except Exception as e:
        logger.error(f"Unexpected error enumerating domain '{domain_name}': {e}", exc_info=True)
        raise Exception(f"Unexpected error during domain enumeration: {e}")
    
    return computers