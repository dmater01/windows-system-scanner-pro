import time
import logging
import sys
import os

# Ensure the src directory is in the path
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Basic logger setup for the test
logger = logging.getLogger("windows_scanner")
logger.setLevel(logging.DEBUG)
if not logger.handlers:
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(module)s - L%(lineno)d - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

try:
    from src.core_logic.monitoring_scanner import MonitoringScanner
    print("✅ Successfully imported MonitoringScanner.")
except ImportError as e:
    print(f"❌ FATAL: Could not import MonitoringScanner. Error: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ FATAL: An unexpected error occurred during import: {e}")
    sys.exit(1)

def run_test():
    print("--- Starting Monitoring Backend Test ---")
    scanner = MonitoringScanner()

    print("\n[1] Starting monitoring on localhost...")
    if not scanner.start_monitoring("localhost"):
        print("\n[FAIL] Monitoring failed to start. Aborting test.")
        return

    print("\n[2] Monitoring started. Collecting data for 15 seconds...")
    # Set interval to 1 second for faster testing feedback
    scanner.configure_monitoring_interval(1)

    for i in range(15):
        time.sleep(1)
        scanner.update_metrics()
        metrics = scanner.get_current_metrics()
        print(f"  - Update {i+1}/15:")
        print(f"    - CPU: {metrics.get('cpu_usage_percent', 'N/A')}%")
        print(f"    - Memory: {metrics.get('memory_usage_percent', 'N/A')}%")
        print(f"    - Disk Read B/s: {metrics.get('disk_io_read_bytes_per_sec', 'N/A')}")
        print(f"    - Disk Write B/s: {metrics.get('disk_io_write_bytes_per_sec', 'N/A')}")
        print(f"    - Net Sent B/s: {metrics.get('network_sent_bytes_per_sec', 'N/A')}")
        print(f"    - Net Recv B/s: {metrics.get('network_recv_bytes_per_sec', 'N/A')}")

    print("\n[3] Stopping monitoring...")
    scanner.stop_monitoring()

    print("\n--- Test Finished ---")
    print("Please provide the full output of this script.")

if __name__ == "__main__":
    run_test()