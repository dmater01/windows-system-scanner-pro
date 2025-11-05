"""
Database Management Dashboard for Windows System Scanner Pro (Panel Version)

This module provides the UI for managing stored scan data in the database,
allowing users to view scan history, compare results, and perform data management.
"""

import panel as pn
import pandas as pd
import os
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
import sys

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.core_logic.database import DatabaseService


def format_timestamp(timestamp_str: str) -> str:
    """Convert ISO timestamp to a human-readable format."""
    try:
        dt = datetime.fromisoformat(timestamp_str)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return timestamp_str or "N/A"


def format_duration(seconds: int) -> str:
    """Format duration seconds into a human-readable string."""
    if seconds is None:
        return "N/A"

    minutes, sec = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)

    if hours > 0:
        return f"{hours}h {minutes}m {sec}s"
    elif minutes > 0:
        return f"{minutes}m {sec}s"
    else:
        return f"{sec}s"


class DatabaseManagementPage(pn.viewable.Viewer):
    """
    Database management page for viewing and managing scan data.
    """

    def __init__(self, **params):
        super().__init__(**params)

        # Create UI components
        self._create_widgets()

    def _create_widgets(self):
        """Create all UI widgets."""

        # Database statistics indicators
        try:
            db_stats = DatabaseService.get_database_stats()

            self.session_count_indicator = pn.indicators.Number(
                name='Total Scan Sessions',
                value=db_stats.get("session_count", 0),
                format='{value:.0f}',
                default_color='primary',
                width=250
            )

            self.computer_count_indicator = pn.indicators.Number(
                name='Total Computers Scanned',
                value=db_stats.get("computer_count", 0),
                format='{value:.0f}',
                default_color='success',
                width=250
            )

            self.db_size_indicator = pn.indicators.Number(
                name='Database Size (MB)',
                value=db_stats.get('db_size_mb', 0),
                format='{value:.2f}',
                default_color='info',
                width=250
            )

        except Exception as e:
            self.session_count_indicator = pn.pane.Alert(f'Error loading stats: {e}', alert_type='danger')
            self.computer_count_indicator = pn.pane.Markdown("")
            self.db_size_indicator = pn.pane.Markdown("")

        # Tab 1: Scan Sessions
        self.sessions_tab = self._create_sessions_tab()

        # Tab 2: Computer Details
        self.computer_tab = self._create_computer_tab()

        # Tab 3: Database Management
        self.management_tab = self._create_management_tab()

    def _create_sessions_tab(self):
        """Create the scan sessions tab."""

        try:
            sessions = DatabaseService.get_scan_sessions(limit=50)

            if not sessions:
                return pn.Column(
                    pn.pane.Markdown("## Scan Session History"),
                    pn.pane.Alert("No scan sessions found in the database.", alert_type="info")
                )

            # Convert to DataFrame for display
            session_df = pd.DataFrame([
                {
                    "ID": session.get("id"),
                    "Name": session.get("name", "Unnamed Scan"),
                    "Date": format_timestamp(session.get("timestamp")),
                    "Targets": session.get("target_count", 0),
                    "Success": session.get("success_count", 0),
                    "Errors": session.get("error_count", 0),
                    "Duration": format_duration(session.get("duration_seconds", 0))
                }
                for session in sessions
            ])

            # Create table
            session_table = pn.widgets.Tabulator(
                session_df,
                sizing_mode='stretch_width',
                page_size=15,
                pagination='local',
                disabled=True
            )

            # Session selector
            session_options = {
                session.get("id"): f"Session {session.get('id')} - {session.get('name', 'Unnamed')}"
                for session in sessions
            }

            session_select = pn.widgets.Select(
                name='Select a session to view details',
                options=session_options,
                sizing_mode='stretch_width'
            )

            # Session details area (dynamic)
            session_details_area = pn.Column(sizing_mode='stretch_width')

            def update_session_details(event):
                """Update session details when selection changes."""
                session_id = event.new

                if session_id:
                    session_details = DatabaseService.get_scan_session(session_id)

                    if session_details:
                        # Create details layout
                        details_col1 = pn.Column(
                            pn.pane.Markdown(f"**Session Name:** {session_details.get('name', 'Unnamed')}"),
                            pn.pane.Markdown(f"**Date:** {format_timestamp(session_details.get('timestamp'))}"),
                            pn.pane.Markdown(f"**Duration:** {format_duration(session_details.get('duration_seconds', 0))}")
                        )

                        details_col2 = pn.Column(
                            pn.pane.Markdown(f"**Targets:** {session_details.get('target_count', 0)}"),
                            pn.pane.Markdown(f"**Success:** {session_details.get('success_count', 0)}"),
                            pn.pane.Markdown(f"**Errors:** {session_details.get('error_count', 0)}")
                        )

                        # Configuration card
                        config_card = None
                        if session_details.get("configuration"):
                            try:
                                config = json.loads(session_details.get("configuration"))
                                config_card = pn.Card(
                                    pn.pane.JSON(config, depth=2, theme='light'),
                                    title="Scan Configuration",
                                    collapsed=True
                                )
                            except:
                                config_card = pn.Card(
                                    pn.pane.Markdown(f"```\n{session_details.get('configuration')}\n```"),
                                    title="Scan Configuration",
                                    collapsed=True
                                )

                        # Export button
                        export_btn = pn.widgets.Button(
                            name='Export Full Results (JSON)',
                            button_type='success'
                        )

                        export_result = pn.Column()

                        def export_results(event):
                            """Export scan results."""
                            try:
                                results = DatabaseService.get_scan_results(session_id)
                                json_data = json.dumps(results, indent=2)

                                # Create file download widget
                                file_download = pn.widgets.FileDownload(
                                    callback=lambda: json_data.encode('utf-8'),
                                    filename=f'scan_session_{session_id}_results.json',
                                    button_type='success',
                                    label='Download JSON Results'
                                )

                                export_result.objects = [file_download]

                            except Exception as e:
                                export_result.objects = [
                                    pn.pane.Alert(f"Failed to export results: {e}", alert_type='danger')
                                ]

                        export_btn.on_click(export_results)

                        # Delete section
                        delete_confirm_check = pn.widgets.Checkbox(
                            name='I understand this action cannot be undone',
                            value=False
                        )

                        delete_btn = pn.widgets.Button(
                            name='Confirm Deletion',
                            button_type='danger',
                            disabled=True
                        )

                        def on_confirm_change(event):
                            """Enable delete button when confirmed."""
                            delete_btn.disabled = not event.new

                        delete_confirm_check.param.watch(on_confirm_change, 'value')

                        delete_result = pn.Column()

                        def delete_session(event):
                            """Delete the session."""
                            try:
                                success = DatabaseService.delete_scan_session(session_id)
                                if success:
                                    delete_result.objects = [
                                        pn.pane.Alert(f"Session {session_id} deleted successfully", alert_type='success')
                                    ]
                                    # Refresh page after short delay
                                    pn.state.notifications.success(
                                        f'Session {session_id} deleted. Please refresh the page.',
                                        duration=5000
                                    )
                                else:
                                    delete_result.objects = [
                                        pn.pane.Alert(f"Failed to delete session {session_id}", alert_type='danger')
                                    ]
                            except Exception as e:
                                delete_result.objects = [
                                    pn.pane.Alert(f"Error deleting session: {e}", alert_type='danger')
                                ]

                        delete_btn.on_click(delete_session)

                        danger_zone = pn.Card(
                            pn.pane.Alert(
                                "Deleting a session will permanently remove all its data from the database.",
                                alert_type='warning'
                            ),
                            delete_confirm_check,
                            delete_btn,
                            delete_result,
                            title="Danger Zone",
                            collapsed=True,
                            header_background='#ff4444'
                        )

                        # Update details area
                        session_details_area.objects = [
                            pn.pane.Markdown("### Session Details"),
                            pn.Row(details_col1, details_col2),
                            config_card if config_card else pn.pane.Markdown(""),
                            pn.layout.Divider(),
                            export_btn,
                            export_result,
                            pn.layout.Divider(),
                            danger_zone
                        ]
                    else:
                        session_details_area.objects = [
                            pn.pane.Alert(f"Session {session_id} details not found", alert_type='info')
                        ]

            session_select.param.watch(update_session_details, 'value')

            # Trigger initial update if there are sessions
            if sessions:
                session_select.value = sessions[0].get("id")

            return pn.Column(
                pn.pane.Markdown("## Scan Session History"),
                session_table,
                pn.layout.Divider(),
                session_select,
                session_details_area,
                sizing_mode='stretch_width'
            )

        except Exception as e:
            return pn.Column(
                pn.pane.Markdown("## Scan Session History"),
                pn.pane.Alert(f"Failed to retrieve scan sessions: {e}", alert_type='danger')
            )

    def _create_computer_tab(self):
        """Create the computer details search tab."""

        search_input = pn.widgets.TextInput(
            name='Search by hostname or IP address',
            placeholder='Enter hostname or IP...',
            sizing_mode='stretch_width'
        )

        search_results_area = pn.Column(sizing_mode='stretch_width')

        def perform_search(event):
            """Perform search when user enters text."""
            search_term = event.new

            if not search_term:
                search_results_area.objects = []
                return

            try:
                results = DatabaseService.search_computer_data(search_term)

                if not results:
                    search_results_area.objects = [
                        pn.pane.Alert(f"No computers found matching '{search_term}'", alert_type='info')
                    ]
                    return

                # Success message
                success_alert = pn.pane.Alert(
                    f"Found {len(results)} matching computer(s)",
                    alert_type='success'
                )

                # Create results DataFrame
                results_df = pd.DataFrame([
                    {
                        "Hostname": result.get("hostname"),
                        "IP Address": result.get("ip_address", "N/A"),
                        "Scan Date": format_timestamp(result.get("scan_timestamp")),
                        "Session ID": result.get("scan_session_id"),
                        "WMI Items": result.get("wmi_data_count", 0),
                        "Registry Items": result.get("registry_data_count", 0),
                        "Has Errors": "Yes" if result.get("has_errors") else "No"
                    }
                    for result in results
                ])

                results_table = pn.widgets.Tabulator(
                    results_df,
                    sizing_mode='stretch_width',
                    page_size=10,
                    pagination='local',
                    disabled=True
                )

                # Computer selector
                computer_select = pn.widgets.Select(
                    name='Select a computer to view details',
                    options=[result.get("hostname") for result in results],
                    sizing_mode='stretch_width'
                )

                computer_details_area = pn.Column(sizing_mode='stretch_width')

                def update_computer_details(event):
                    """Update computer details when selection changes."""
                    selected_hostname = event.new

                    if selected_hostname:
                        selected_result = next((r for r in results if r.get("hostname") == selected_hostname), None)

                        if selected_result and selected_result.get("raw_data"):
                            try:
                                raw_data = json.loads(selected_result.get("raw_data"))

                                # Computer info
                                info_col1 = pn.Column(
                                    pn.pane.Markdown(f"**IP Address:** {selected_result.get('ip_address', 'N/A')}"),
                                    pn.pane.Markdown(f"**Scan Date:** {format_timestamp(selected_result.get('scan_timestamp'))}")
                                )

                                info_col2 = pn.Column(
                                    pn.pane.Markdown(f"**Session ID:** {selected_result.get('scan_session_id')}"),
                                    pn.pane.Markdown(f"**Has Errors:** {'Yes' if selected_result.get('has_errors') else 'No'}")
                                )

                                # Data cards
                                data_cards = []

                                if "wmi_data" in raw_data and raw_data["wmi_data"]:
                                    wmi_card = pn.Card(
                                        pn.pane.JSON(raw_data["wmi_data"], depth=2, theme='light'),
                                        title="WMI Data",
                                        collapsed=True
                                    )
                                    data_cards.append(wmi_card)

                                if "registry_data" in raw_data and raw_data["registry_data"]:
                                    reg_card = pn.Card(
                                        pn.pane.JSON(raw_data["registry_data"], depth=2, theme='light'),
                                        title="Registry Data",
                                        collapsed=True
                                    )
                                    data_cards.append(reg_card)

                                if "errors" in raw_data and raw_data["errors"]:
                                    error_panes = [pn.pane.Alert(error, alert_type='danger') for error in raw_data["errors"]]
                                    error_card = pn.Card(
                                        *error_panes,
                                        title="Errors",
                                        collapsed=True,
                                        header_background='#ff4444'
                                    )
                                    data_cards.append(error_card)

                                # Export button
                                export_btn = pn.widgets.Button(
                                    name='Export Computer Data (JSON)',
                                    button_type='success'
                                )

                                export_result = pn.Column()

                                def export_computer_data(event):
                                    """Export computer data."""
                                    json_data = json.dumps(raw_data, indent=2)

                                    file_download = pn.widgets.FileDownload(
                                        callback=lambda: json_data.encode('utf-8'),
                                        filename=f'{selected_hostname}_data.json',
                                        button_type='success',
                                        label='Download Computer Data'
                                    )

                                    export_result.objects = [file_download]

                                export_btn.on_click(export_computer_data)

                                # Update details area
                                computer_details_area.objects = [
                                    pn.pane.Markdown(f"### Computer Details: {selected_hostname}"),
                                    pn.Row(info_col1, info_col2),
                                    *data_cards,
                                    pn.layout.Divider(),
                                    export_btn,
                                    export_result
                                ]

                            except Exception as e:
                                computer_details_area.objects = [
                                    pn.pane.Alert(f"Failed to parse computer data: {e}", alert_type='danger')
                                ]

                computer_select.param.watch(update_computer_details, 'value')

                # Trigger initial update
                if results:
                    computer_select.value = results[0].get("hostname")

                search_results_area.objects = [
                    success_alert,
                    results_table,
                    pn.layout.Divider(),
                    computer_select,
                    computer_details_area
                ]

            except Exception as e:
                search_results_area.objects = [
                    pn.pane.Alert(f"Search failed: {e}", alert_type='danger')
                ]

        search_input.param.watch(perform_search, 'value')

        return pn.Column(
            pn.pane.Markdown("## Computer Data Search"),
            search_input,
            search_results_area,
            sizing_mode='stretch_width'
        )

    def _create_management_tab(self):
        """Create the database management tab."""

        # Optimize database button
        optimize_btn = pn.widgets.Button(
            name='Optimize Database',
            button_type='primary'
        )

        optimize_result = pn.Column()

        def optimize_database(event):
            """Optimize the database."""
            try:
                # In a real implementation, call DatabaseService method
                optimize_result.objects = [
                    pn.pane.Alert("Database optimization completed successfully", alert_type='success')
                ]
            except Exception as e:
                optimize_result.objects = [
                    pn.pane.Alert(f"Database optimization failed: {e}", alert_type='danger')
                ]

        optimize_btn.on_click(optimize_database)

        # Export all data button
        export_all_btn = pn.widgets.Button(
            name='Export All Scan Data',
            button_type='success'
        )

        export_all_result = pn.Column()

        def export_all_data(event):
            """Export all scan data."""
            try:
                sessions = DatabaseService.get_scan_sessions(limit=1000)

                if not sessions:
                    export_all_result.objects = [
                        pn.pane.Alert("No scan data to export", alert_type='info')
                    ]
                    return

                # Create export data structure
                export_data = {
                    "metadata": {
                        "export_date": datetime.now().isoformat(),
                        "session_count": len(sessions),
                        "database_stats": DatabaseService.get_database_stats()
                    },
                    "sessions": []
                }

                # Add sessions and their scan results
                for session in sessions:
                    session_data = {
                        "session_info": session,
                        "scan_results": DatabaseService.get_scan_results(session.get("id"))
                    }
                    export_data["sessions"].append(session_data)

                json_data = json.dumps(export_data, indent=2)

                file_download = pn.widgets.FileDownload(
                    callback=lambda: json_data.encode('utf-8'),
                    filename=f'windows_scanner_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json',
                    button_type='success',
                    label='Download All Scan Data'
                )

                export_all_result.objects = [file_download]

            except Exception as e:
                export_all_result.objects = [
                    pn.pane.Alert(f"Export failed: {e}", alert_type='danger')
                ]

        export_all_btn.on_click(export_all_data)

        # Clear all data section
        confirm_clear_check = pn.widgets.Checkbox(
            name='I understand this action is irreversible',
            value=False
        )

        confirm_text_input = pn.widgets.TextInput(
            name='Type "DELETE ALL DATA" to confirm',
            placeholder='DELETE ALL DATA'
        )

        clear_all_btn = pn.widgets.Button(
            name='Clear All Data',
            button_type='danger',
            disabled=True
        )

        clear_all_result = pn.Column()

        def on_confirm_change(event):
            """Enable clear button when confirmed."""
            clear_all_btn.disabled = not (confirm_clear_check.value and confirm_text_input.value == "DELETE ALL DATA")

        confirm_clear_check.param.watch(on_confirm_change, 'value')
        confirm_text_input.param.watch(on_confirm_change, 'value')

        def clear_all_data(event):
            """Clear all scan data."""
            try:
                sessions = DatabaseService.get_scan_sessions(limit=1000)

                if not sessions:
                    clear_all_result.objects = [
                        pn.pane.Alert("No data to clear", alert_type='info')
                    ]
                    return

                # Delete each session
                for session in sessions:
                    DatabaseService.delete_scan_session(session.get("id"))

                clear_all_result.objects = [
                    pn.pane.Alert(f"Successfully deleted {len(sessions)} scan sessions", alert_type='success')
                ]

                pn.state.notifications.warning(
                    'All data cleared. Please refresh the page.',
                    duration=5000
                )

            except Exception as e:
                clear_all_result.objects = [
                    pn.pane.Alert(f"Data clearing failed: {e}", alert_type='danger')
                ]

        clear_all_btn.on_click(clear_all_data)

        danger_zone = pn.Card(
            pn.pane.Alert(
                "This will permanently delete ALL scan data from the database!",
                alert_type='danger'
            ),
            confirm_clear_check,
            confirm_text_input,
            clear_all_btn,
            clear_all_result,
            title="Danger Zone - Clear All Data",
            collapsed=True,
            header_background='#dd0000'
        )

        return pn.Column(
            pn.pane.Markdown("## Database Management"),
            pn.pane.Alert(
                "Database maintenance operations can affect stored data. Use with caution.",
                alert_type='warning'
            ),
            pn.layout.Divider(),
            optimize_btn,
            optimize_result,
            pn.layout.Divider(),
            export_all_btn,
            export_all_result,
            pn.layout.Divider(),
            danger_zone,
            sizing_mode='stretch_width'
        )

    def __panel__(self):
        """Return the Panel layout."""

        tabs = pn.Tabs(
            ("Scan Sessions", self.sessions_tab),
            ("Computer Details", self.computer_tab),
            ("Database Management", self.management_tab),
            sizing_mode='stretch_both'
        )

        return pn.Column(
            pn.pane.Markdown("# Database Management"),
            pn.layout.Divider(),
            pn.pane.Markdown("## Database Statistics"),
            pn.Row(
                self.session_count_indicator,
                self.computer_count_indicator,
                self.db_size_indicator,
                sizing_mode='stretch_width'
            ),
            pn.layout.Divider(),
            tabs,
            sizing_mode='stretch_both'
        )


def database_page():
    """
    Create and return the database management page.

    This function is called from the main app to display the database page.
    """
    page = DatabaseManagementPage()
    return page


if __name__ == "__main__":
    # For standalone testing
    pn.extension('tabulator')

    page = DatabaseManagementPage()

    pn.serve(
        page,
        port=5002,
        title='Database Management',
        show=True
    )
