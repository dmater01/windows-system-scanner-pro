import json
import os
import logging
from reporting import ReportGenerationService # Assuming reporting.py is in the same directory

# --- Setup a basic logger to see output from reporting.py ---
logger = logging.getLogger("windows_scanner")
logger.setLevel(logging.DEBUG) # Set to DEBUG to capture all levels of messages
# Create a console handler
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)
# Create a formatter
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(module)s - L%(lineno)d - %(message)s')
ch.setFormatter(formatter)
# Add the handler to the logger
if not logger.handlers: # Avoid adding multiple handlers if script is run multiple times
    logger.addHandler(ch)

# --- Test Function ---
def test_xml_generation():
    scan_data_filepath = "sample_scan_data.json" # Your sample JSON scan data file
    output_directory = "test_output"
    base_filename = "test_xml_report"

    # Ensure output directory exists
    if not os.path.exists(output_directory):
        os.makedirs(output_directory)
        logger.info(f"Created output directory: {output_directory}")

    # 1. Load sample scan data
    try:
        with open(scan_data_filepath, 'r', encoding='utf-8') as f:
            scan_data = json.load(f)
        logger.info(f"Successfully loaded scan data from {scan_data_filepath}")
    except FileNotFoundError:
        logger.error(f"Error: Sample scan data file not found at {scan_data_filepath}. Please create it.")
        return
    except json.JSONDecodeError as e:
        logger.error(f"Error decoding JSON from {scan_data_filepath}: {e}")
        return
    except Exception as e:
        logger.error(f"An unexpected error occurred loading scan data: {e}")
        return

    # 2. Attempt to generate the XML report
    logger.info(f"Attempting to generate XML report for {base_filename}...")
    generated_filepath = None
    try:
        # Directly call the static method from ReportGenerationService
        generated_filepath = ReportGenerationService.generate_consolidated_xml_report(
            scan_data=scan_data,
            base_filename=base_filename,
            output_directory=output_directory
        )
    except ImportError as e:
        if 'dicttoxml' in str(e).lower():
            logger.error("ImportError: The 'dicttoxml' library is not installed. Please install it using 'pip install dicttoxml'")
            return
        else:
            logger.error(f"An unexpected ImportError occurred: {e}", exc_info=True)
            return
    except Exception as e:
        # This will catch errors from within generate_consolidated_xml_report if its own try-except doesn't handle them
        # or if there's an issue calling it not caught by the ImportError above.
        logger.error(f"An unexpected error occurred during XML report generation: {e}", exc_info=True)
        return


    # 3. Check result
    if generated_filepath:
        logger.info(f"SUCCESS: XML report generated successfully at: {generated_filepath}")
        print(f"\nXML Report generated: {os.path.abspath(generated_filepath)}")
        print("Please inspect the file for correctness.")
    else:
        logger.error("FAILURE: XML report generation failed. Check logs above for details.")
        print("\nXML Report generation failed. See console output for logs.")

if __name__ == "__main__":
    test_xml_generation()