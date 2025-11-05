"""
Credentials Management Module for Windows System Scanner Pro

This module provides secure handling of authentication credentials for remote scanning.
"""

import logging
from typing import Dict, Optional, Any, Tuple

# Get the configured logger
logger = logging.getLogger("windows_scanner")

class CredentialManager:
    """
    Manages authentication credentials for remote system scanning.
    
    This class provides methods for securely handling Windows authentication 
    credentials while ensuring they're never logged in plaintext and are 
    properly cleared from memory when no longer needed.
    """
    
    def __init__(self):
        """Initialize the credential manager."""
        self._credentials = {}
        logger.debug("CredentialManager initialized")
    
    def set_credentials(self, username: str, password: str, domain: Optional[str] = None) -> None:
        """
        Set authentication credentials for remote scanning.
        
        Args:
            username: Windows account username
            password: Windows account password
            domain: Optional domain name for the credentials
        """
        if not username or not password:
            logger.warning("Attempted to set empty credentials")
            return
        
        # Store credentials in memory - in a real app, consider more secure storage methods
        self._credentials = {
            "username": username,
            "password": password,
            "domain": domain
        }
        
        # Log credential storage (without the actual values)
        if domain:
            logger.info(f"Credentials set for user '{domain}\\{username}' (password masked)")
        else:
            logger.info(f"Credentials set for user '{username}' (password masked)")
    
    def has_credentials(self) -> bool:
        """Check if credentials are currently set."""
        return bool(self._credentials and "username" in self._credentials and "password" in self._credentials)
    
    def get_credentials(self) -> Dict[str, str]:
        """
        Retrieve the stored credentials.
        
        Returns:
            A dictionary containing username, password, and optional domain
        """
        return self._credentials.copy() if self._credentials else {}
    
    def get_credential_tuple(self) -> Tuple[str, str, Optional[str]]:
        """
        Retrieve the stored credentials as a tuple (username, password, domain).
        
        Returns:
            A tuple of (username, password, domain or None)
        """
        if not self.has_credentials():
            return ("", "", None)
        
        return (
            self._credentials.get("username", ""),
            self._credentials.get("password", ""),
            self._credentials.get("domain", None)
        )
    
    def clear_credentials(self) -> None:
        """
        Securely clear the stored credentials from memory.
        
        This should be called after the credentials are no longer needed.
        """
        if self._credentials:
            self._credentials.clear()
            logger.info("Credentials cleared from memory")
    
    def __del__(self):
        """Ensure credentials are cleared when the object is garbage collected."""
        self.clear_credentials()


# Create a singleton instance
credential_manager = CredentialManager()