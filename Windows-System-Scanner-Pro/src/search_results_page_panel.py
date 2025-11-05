"""
Search Results Page for Windows System Scanner Pro (Panel Version)

This module provides the UI for searching and displaying detailed scan
results stored in the database.
"""

import panel as pn
import pandas as pd
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import sys
import os

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

try:
    from src.core_logic.database import DatabaseService
    from src.core_logic.logger import setup_logger
    logger = setup_logger()
    DB_AVAILABLE = True
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    logger.warning("Could not import DatabaseService. Search functionality will be limited.")
    DatabaseService = None
    DB_AVAILABLE = False


def format_timestamp(timestamp_str: Optional[str]) -> str:
    """Safely format an ISO timestamp string."""
    if not timestamp_str:
        return "N/A"
    try:
        return datetime.fromisoformat(timestamp_str).strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return timestamp_str


def extract_system_info(computer_data: Dict[str, Any]) -> Dict[str, str]:
    """
    Directly extracts key system information from WMI data using descriptive keys.
    """
    system_info = {
        "Computer Name": "N/A",
        "Manufacturer": "N/A",
        "Model": "N/A",
        "Domain": "N/A",
        "Operating System": "N/A",
        "OS Version": "N/A",
        "Architecture": "N/A"
    }

    try:
        wmi_data = computer_data.get('data', {}).get('wmi_data', {})

        # Directly access 'computer_system' data if it exists
        if 'computer_system' in wmi_data and wmi_data['computer_system'].get('data'):
            cs_data = wmi_data['computer_system']['data'][0]
            system_info["Computer Name"] = cs_data.get('DNSHostName') or cs_data.get('Name') or 'N/A'
            system_info["Manufacturer"] = cs_data.get('Manufacturer', 'N/A')
            system_info["Model"] = cs_data.get('Model', 'N/A')
            system_info["Domain"] = cs_data.get('Domain', 'N/A')

        # Directly access 'operating_system' data if it exists
        if 'operating_system' in wmi_data and wmi_data['operating_system'].get('data'):
            os_data = wmi_data['operating_system']['data'][0]
            system_info["Operating System"] = os_data.get('Caption', 'N/A')
            system_info["OS Version"] = os_data.get('Version', 'N/A')
            system_info["Architecture"] = os_data.get('OSArchitecture', 'N/A')

        logger.info(f"Extracted system info for: {system_info.get('Computer Name')}")

    except (IndexError, KeyError, TypeError) as e:
        logger.error(f"Error during extraction of system info: {e}", exc_info=True)

    return system_info


def extract_network_info(computer_data: Dict[str, Any]) -> List[Dict[str, str]]:
    """Extracts network configuration information."""
    network_interfaces = []
    try:
        wmi_data = computer_data.get('data', {}).get('wmi_data', {})
        if 'network_config' in wmi_data and wmi_data['network_config'].get('data'):
            for adapter in wmi_data['network_config']['data']:
                if adapter.get('IPEnabled'):
                    network_interfaces.append({
                        "Description": adapter.get("Description", "N/A"),
                        "IP Address": ", ".join(adapter.get("IPAddress", [])),
                        "MAC Address": adapter.get("MACAddress", "N/A"),
                        "Default Gateway": ", ".join(adapter.get("DefaultIPGateway", [])),
                        "DNS Server": ", ".join(adapter.get("DNSServerSearchOrder", [])),
                    })
    except Exception as e:
        logger.error(f"Error extracting network info: {e}", exc_info=True)
    return network_interfaces


class SearchResultsPage(pn.viewable.Viewer):
    """
    Search results page for finding computers across scan sessions.
    """

    def __init__(self, **params):
        super().__init__(**params)

        # State
        self.search_results = []

        # Create widgets
        self._create_widgets()

    def _create_widgets(self):
        """Create all UI widgets."""

        # Search input
        self.search_input = pn.widgets.TextInput(
            name='Enter a hostname or IP address to search:',
            placeholder='e.g., DESKTOP-ABC123 or 192.168.1.100',
            sizing_mode='stretch_width'
        )

        # Search button
        self.search_button = pn.widgets.Button(
            name='🔍 Search',
            button_type='primary',
            width=150
        )
        self.search_button.on_click(self._perform_search)

        # Results area
        self.results_area = pn.Column(sizing_mode='stretch_both')

        # Bind Enter key to search
        self.search_input.param.watch(self._on_enter, 'value')

    def _on_enter(self, event):
        """Handle Enter key in search input."""
        if event.new:
            self._perform_search(None)

    def _perform_search(self, event):
        """Perform the search."""
        search_term = self.search_input.value

        if not search_term or not search_term.strip():
            self.results_area.objects = [
                pn.pane.Alert("Please enter a search term.", alert_type='warning')
            ]
            return

        if not DB_AVAILABLE:
            self.results_area.objects = [
                pn.pane.Alert("Database service is not available.", alert_type='danger')
            ]
            return

        try:
            # Perform search
            self.results_area.objects = [
                pn.pane.Markdown("🔍 Searching..."),
                pn.indicators.LoadingSpinner(value=True, size=25)
            ]

            results = DatabaseService.search_computer_data(search_term.strip())
            self.search_results = results

            if results:
                self._display_results(results)
            else:
                self.results_area.objects = [
                    pn.pane.Alert(
                        f"No results found for '{search_term}'.",
                        alert_type='info'
                    )
                ]

        except Exception as e:
            self.results_area.objects = [
                pn.pane.Alert(
                    f"An error occurred during search: {e}",
                    alert_type='danger'
                )
            ]
            logger.error(f"Database search failed for term '{search_term}': {e}", exc_info=True)

    def _display_results(self, results: List[Dict[str, Any]]):
        """Display the search results."""
        components = [
            pn.pane.Alert(
                f"✅ Found {len(results)} scan record(s).",
                alert_type='success'
            ),
            pn.layout.Divider()
        ]

        for result in results:
            computer_data = result.get("computer", {})
            if not computer_data:
                components.append(
                    pn.pane.Alert("Found a result with no computer data.", alert_type='warning')
                )
                continue

            # Extract system info
            system_info = extract_system_info(computer_data)
            hostname = system_info.get("Computer Name", "Unknown Host")
            scan_date = format_timestamp(computer_data.get("scan_timestamp"))

            # Create tabs for this result
            result_card = self._create_result_card(
                hostname,
                scan_date,
                system_info,
                computer_data
            )

            components.append(result_card)

        self.results_area.objects = components

    def _create_result_card(
        self,
        hostname: str,
        scan_date: str,
        system_info: Dict[str, str],
        computer_data: Dict[str, Any]
    ):
        """Create a card for a single search result."""

        # System Info Tab
        system_info_content = []
        for key, value in system_info.items():
            system_info_content.append(
                pn.pane.Markdown(f"**{key}:** {value}")
            )

        system_info_tab = pn.Column(*system_info_content, sizing_mode='stretch_width')

        # Network Tab
        network_info = extract_network_info(computer_data)
        if network_info:
            network_df = pd.DataFrame(network_info)
            network_tab = pn.Column(
                pn.pane.Markdown("### Network Interfaces"),
                pn.widgets.Tabulator(
                    network_df,
                    sizing_mode='stretch_width',
                    page_size=10,
                    show_index=False
                ),
                sizing_mode='stretch_width'
            )
        else:
            network_tab = pn.Column(
                pn.pane.Alert("No active network interfaces found.", alert_type='info')
            )

        # Hardware Tab (placeholder)
        hardware_tab = pn.Column(
            pn.pane.Alert(
                "Hardware detail extraction is not fully implemented in this view.",
                alert_type='info'
            )
        )

        # Raw Data Tab
        raw_data = computer_data.get("data", {})
        raw_data_tab = pn.Column(
            pn.pane.Markdown("### Raw Scan Data"),
            pn.pane.JSON(raw_data, depth=2, theme='light'),
            sizing_mode='stretch_width'
        )

        # Create tabs
        tabs = pn.Tabs(
            ("System Info", system_info_tab),
            ("Network", network_tab),
            ("Hardware", hardware_tab),
            ("Raw Data", raw_data_tab),
            sizing_mode='stretch_both'
        )

        # Create card
        card = pn.Card(
            tabs,
            title=f"🖥️ {hostname} (Scanned on {scan_date})",
            collapsed=False,
            sizing_mode='stretch_width',
            margin=(10, 10)
        )

        return card

    def __panel__(self):
        """Return the Panel layout."""
        if not DB_AVAILABLE:
            return pn.Column(
                pn.pane.Markdown("# 🔎 Search Scan Database"),
                pn.pane.Alert(
                    "Database service is not available. Please check that the database module is properly installed.",
                    alert_type='danger'
                ),
                sizing_mode='stretch_width'
            )

        return pn.Column(
            pn.pane.Markdown("# 🔎 Search Scan Database"),
            pn.pane.Markdown("Search for specific computers across all scan sessions."),
            pn.layout.Divider(),
            pn.Row(
                self.search_input,
                self.search_button,
                sizing_mode='stretch_width'
            ),
            pn.layout.Divider(),
            self.results_area,
            sizing_mode='stretch_both'
        )


def search_results_page():
    """
    Create and return the search results page.

    This function is called from the main app to display the search results page.
    """
    page = SearchResultsPage()
    return page


if __name__ == "__main__":
    # For standalone testing
    pn.extension('tabulator')

    page = SearchResultsPage()

    pn.serve(
        page,
        port=5009,
        title='Search Scan Database',
        show=True
    )
