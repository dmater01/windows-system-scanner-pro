"""
Active Directory Target Management Module for Windows System Scanner Pro

This module provides functionality for enumerating computer accounts from Active Directory.
"""

import sys
from typing import List, Optional, Dict, Any
import logging

# Get the configured logger
logger = logging.getLogger("windows_scanner")

def get_computers_from_ad(ad_path: Optional[str] = None, username: Optional[str] = None, 
                         password: Optional[str] = None) -> List[str]:
    """
    Retrieves a list of computer accounts from Active Directory.
    
    On Windows, this uses ADODB to query the specified AD path or the default naming context.
    On non-Windows platforms, it returns a simulated list for development/testing.
    
    Args:
        ad_path: Optional AD path (LDAP format, e.g., "OU=Servers,DC=corp,DC=example,DC=com")
                If not specified, the default domain context is used
        username: Optional username for AD authentication
        password: Optional password for AD authentication
        
    Returns:
        A list of active (non-disabled) computer account names from AD
        
    Raises:
        ConnectionError: If AD enumeration fails due to connection issues
        Exception: For other unexpected errors during enumeration
    """
    computers = []
    
    if sys.platform != "win32":
        # Development mode for non-Windows platforms (like Replit)
        logger.warning(f"Active Directory enumeration not available on non-Windows platforms. Using simulated data for path: '{ad_path if ad_path else 'Default Domain'}'")
        
        # Simulate AD computers for development/testing
        if ad_path and "testou" in ad_path.lower():
            computers = ["TESTOU-PC01", "TESTOU-PC02", "TESTOU-SRV01", "TESTOU-SRV02"]
        elif ad_path and "servers" in ad_path.lower():
            computers = ["SRV-APP01", "SRV-APP02", "SRV-DB01", "SRV-DB02", "SRV-WEB01"]
        elif ad_path and "workstations" in ad_path.lower():
            computers = ["WS-DEV01", "WS-DEV02", "WS-HR01", "WS-FIN01", "WS-EXEC01", "WS-SALES01"]
        else:
            # Generate some sample computers for the default domain or unknown OU
            computers = [
                "DC01", "DC02", 
                "SRV-APP01", "SRV-DB01", 
                "WS-IT01", "WS-IT02",
                "LAPTOP-MGR01", "LAPTOP-SALES01"
            ]
            
            # Add a few more if no specific path to simulate a larger domain
            if not ad_path:
                computers.extend([
                    "WS-HR01", "WS-HR02",
                    "WS-FIN01", "WS-FIN02",
                    "SRV-WEB01", "SRV-WEB02",
                    "LAPTOP-DEV01", "LAPTOP-DEV02"
                ])
        
        logger.info(f"Simulated {len(computers)} computers for AD path '{ad_path if ad_path else 'Default Domain'}'")
        return computers
    
    # Windows-specific implementation
    effective_ad_path = ad_path
    
    try:
        logger.info(f"Attempting to enumerate AD computers. Path: '{ad_path if ad_path else 'Default Context'}'")
        
        # Import Windows-specific modules
        import pythoncom
        import win32com.client
        import pywintypes

        pythoncom.CoInitialize()  # Initialize COM for this thread
        
        # If no path provided, try to get the default naming context
        if not effective_ad_path:
            try:
                root_dse = win32com.client.GetObject("LDAP://RootDSE")
                effective_ad_path = root_dse.Get("defaultNamingContext")
                logger.info(f"Using default AD naming context: {effective_ad_path}")
            except Exception as e_rootdse:
                logger.error(f"Failed to get default AD naming context: {e_rootdse}", exc_info=True)
                raise ConnectionError("Could not determine default AD naming context.")
        
        # Set up ADODB connection
        conn = win32com.client.Dispatch("ADODB.Connection")
        conn.Provider = "ADsDSOObject"
        
        # Handle authentication
        if username and password:
            logger.info(f"Using provided credentials for user '{username}'")
            # Note: This approach may need adjustment based on domain configuration
            # Set properties using dictionary-style access for COM objects
            conn.Properties("User ID").Value = username
            conn.Properties("Password").Value = password
            conn.Properties("Encrypt Password").Value = True
        
        conn.Open("Active Directory Provider")
        
        # Set up ADODB command
        cmd = win32com.client.Dispatch("ADODB.Command")
        cmd.ActiveConnection = conn
        
        # Query for computers, retrieving name and userAccountControl for filtering
        cmd.CommandText = f"<LDAP://{effective_ad_path}>;(objectClass=computer);name,userAccountControl;subtree"
        
        # Execute the query
        rs, _ = cmd.Execute()
        
        # Process the results
        raw_count = 0
        while not rs.EOF:
            raw_count += 1
            computer_name = rs.Fields.Item("name").Value
            user_account_control = rs.Fields.Item("userAccountControl").Value
            
            # ADS_UF_ACCOUNTDISABLE flag
            ADS_UF_ACCOUNTDISABLE_FLAG = 0x0002
            
            # Only include accounts that are not disabled
            if not (user_account_control & ADS_UF_ACCOUNTDISABLE_FLAG):
                computers.append(str(computer_name))
            else:
                logger.debug(f"Ignoring disabled AD computer: {computer_name}")
            
            rs.MoveNext()
        
        logger.info(f"Found {len(computers)} active computers from AD path '{effective_ad_path}' (processed {raw_count} total)")
        
    except NameError as e:
        # This will occur if COM modules are not properly imported
        logger.error(f"Windows API modules not available: {e}")
        raise Exception(f"Windows API modules required for AD enumeration are not available: {e}")
    
    except Exception as e:
        if 'pywintypes' in sys.modules and isinstance(e, pywintypes.com_error):
            err_msg = e.excepinfo[5] if e.excepinfo and len(e.excepinfo) > 5 else str(e)
            logger.error(f"COM Error querying AD path '{effective_ad_path}': {err_msg}", exc_info=True)
            raise ConnectionError(f"Failed to query AD path '{effective_ad_path}'. Details: {err_msg}")
        else:
            logger.error(f"Unexpected error querying AD path '{effective_ad_path}': {e}", exc_info=True)
            raise Exception(f"An unexpected error occurred during AD enumeration: {e}")
    
    finally:
        # Clean up resources
        if 'conn' in locals() and hasattr(conn, 'State') and conn.State == 1:  # adStateOpen
            conn.Close()
        if 'pythoncom' in sys.modules:
            pythoncom.CoUninitialize()  # Uninitialize COM for this thread
    
    return computers