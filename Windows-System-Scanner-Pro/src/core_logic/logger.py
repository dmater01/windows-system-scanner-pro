# src/core_logic/logger.py
import logging
import sys
import os
from logging.handlers import RotatingFileHandler

# Attempt to import LOG_DIR and LOG_CONFIG from src.config
# If this fails, use sensible defaults.
try:
    from src.config import LOG_DIR, LOG_CONFIG
except ImportError:
    # Define fallbacks if src.config or its specific variables are not found
    LOG_DIR = "log_files" # Default log directory
    LOG_CONFIG = {
        "level": "DEBUG", # Default log level
        "file_max_bytes": 5 * 1024 * 1024, # 5 MB
        "file_backup_count": 2
    }
    # Log a warning that fallbacks are being used for logger config
    _temp_logger = logging.getLogger("windows_scanner_logger_setup_fallback")
    if not _temp_logger.handlers:
        _ch = logging.StreamHandler(sys.stdout)
        _ch.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        _temp_logger.addHandler(_ch)
    _temp_logger.warning("Could not import LOG_DIR or LOG_CONFIG from src.config. Using default values for logger setup.")


def setup_logger():
    """
    Configures and returns the main application logger.
    """
    logger = logging.getLogger("windows_scanner")

    # Clear existing handlers to prevent duplication if called multiple times,
    # especially in environments like Streamlit that might re-run scripts.
    if logger.hasHandlers():
        logger.handlers.clear()

    log_level_str = LOG_CONFIG.get("level", "INFO").upper()
    log_level = getattr(logging, log_level_str, logging.INFO)
    
    # --- CRITICAL FOR DEBUGGING ---
    # Override to DEBUG for detailed tracing during development.
    # Comment out or set to a higher level for production.
    effective_log_level = logging.DEBUG 
    logger.setLevel(effective_log_level)
    # --- END CRITICAL FOR DEBUGGING ---

    # Define a more detailed formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(module)s - %(funcName)s - L%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console Handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(effective_log_level) # Ensure console handler also sees DEBUG messages
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    # Optional: File Handler (with rotation)
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        log_file_name = LOG_CONFIG.get("filename", "app_scan.log")
        log_file_path = os.path.join(LOG_DIR, log_file_name)
        
        # Use RotatingFileHandler
        max_bytes = int(LOG_CONFIG.get("file_max_bytes", 5 * 1024 * 1024)) # Default 5MB
        backup_count = int(LOG_CONFIG.get("file_backup_count", 2))
        
        fh = RotatingFileHandler(log_file_path, maxBytes=max_bytes, backupCount=backup_count, encoding='utf-8')
        fh.setLevel(effective_log_level) # Ensure file handler also sees DEBUG
        fh.setFormatter(formatter)
        logger.addHandler(fh)
        logger.info(f"File logging configured at: {log_file_path}")
    except Exception as e_file_handler:
        logger.error(f"Failed to configure file logging: {e_file_handler}", exc_info=True)

    logger.info(f"Logger '{logger.name}' initialized. Effective level: {logging.getLevelName(logger.getEffectiveLevel())}.")
    
    # Final check and critical message if DEBUG is not effective
    if logger.getEffectiveLevel() > logging.DEBUG:
        critical_msg = (
            f"CRITICAL LOGGER SETUP ISSUE in logger.py: The 'windows_scanner' logger's effective level is "
            f"{logging.getLevelName(logger.getEffectiveLevel())}, which is HIGHER than DEBUG. "
            f"Detailed trace logs WILL BE SUPPRESSED. Please ensure your LOG_CONFIG in config.py "
            f"sets the level to 'DEBUG' or that this override is active."
        )
        print(critical_msg, file=sys.stderr) # Print to stderr to ensure visibility
        logger.critical(critical_msg) # Also log it via the logger

    return logger

if __name__ == '__main__':
    # Example of how to use the logger
    # This part will only run if logger.py is executed directly
    logger = setup_logger()
    logger.debug("This is a debug message from logger.py direct execution.")
    logger.info("This is an info message from logger.py direct execution.")
    logger.warning("This is a warning message from logger.py direct execution.")
    logger.error("This is an error message from logger.py direct execution.")
    logger.critical("This is a critical message from logger.py direct execution.")
    print(f"Logger '{logger.name}' effective level for direct execution: {logging.getLevelName(logger.getEffectiveLevel())}")