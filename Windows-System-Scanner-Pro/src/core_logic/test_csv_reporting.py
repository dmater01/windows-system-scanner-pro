import json
import os
import logging
from reporting import ReportGenerationService # Assuming reporting.py is in the same directory

# --- Setup a basic logger to see output from reporting.py ---
logger = logging.getLogger("windows_scanner")
logger.setLevel(logging.DEBUG)
if not logger.handlers: # Avoid adding multiple handlers
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(module)s - L%(lineno)d - %(message)s')
    ch.setFormatter(formatter)
    logger.addHandler(ch)

# --- Test Function ---
def test_csv_generation():
    scan_data_filepath = "sample_scan_data.json"
    output_directory = "test_output" # Will be created if it doesn't exist
    base_filename = "test_csv_report"

    if not os.path.exists(output_directory):
        os.makedirs(output_directory)
        logger.info(f"Created output directory: {output_directory}")

    try:
        with open(scan_data_filepath, 'r', encoding='utf-8') as f:
            scan_data = json.load(f)
        logger.info(f"Successfully loaded scan data from {scan_data_filepath}")
    except FileNotFoundError:
        logger.error(f"Error: Sample scan data file not found at {scan_data_filepath}.")
        return
    except json.JSONDecodeError as e:
        logger.error(f"Error decoding JSON from {scan_data_filepath}: {e}")
        return
    except Exception as e:
        logger.error(f"An unexpected error occurred loading scan data: {e}")
        return

    logger.info(f"Attempting to generate CSV report for {base_filename}...")
    generated_filepath = None
    try:
        generated_filepath = ReportGenerationService.generate_consolidated_csv_report(
            scan_data=scan_data,
            base_filename=base_filename,
            output_directory=output_directory
        )
    except ImportError as e:
        if 'pandas' in str(e).lower():
            logger.error("ImportError: The 'pandas' library is not installed. Please install it using 'pip install pandas'")
        else:
            logger.error(f"An unexpected ImportError occurred: {e}", exc_info=True)
        return
    except Exception as e:
        logger.error(f"An unexpected error occurred during CSV report generation call: {e}", exc_info=True)
        return

    if generated_filepath:
        logger.info(f"SUCCESS: CSV report generation attempted. File at: {generated_filepath}")
        print(f"\nCSV Report generated/attempted: {os.path.abspath(generated_filepath)}")
        print("Please inspect the file for correctness. Note the 'placeholder' status of this function in logs.")
    else:
        logger.error("FAILURE: CSV report generation failed or returned no path. Check logs above for details (e.g., missing pandas).")
        print("\nCSV Report generation failed. See console output for logs.")

if __name__ == "__main__":
    test_csv_generation()