"""
Windows System Scanner Pro - Panel-based GUI Application

This module contains the main Panel-based GUI application for the Windows System Scanner Pro.
Converted from Streamlit to Panel for enhanced flexibility and performance.
"""

# --- Step 1: Standard library imports ---
import panel as pn
import param
import os
import sys
import logging
from datetime import datetime
import json
import pandas as pd
import uuid
from typing import Dict, Any, List, Optional

# --- Step 2: Fix the Python Path BEFORE any project imports ---
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# --- Step 3: Set up the logger ---
try:
    from src.core_logic.logger import setup_logger
    logger = setup_logger()
    logger.info("app_gui_panel.py: Logger initialized.")
except ImportError:
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("windows_scanner_fallback")
    logger.warning("Could not import custom logger. Using basic logging.")

# --- Step 4: Import all project modules ---
try:
    from src.config import WMI_OPTIONS, REG_OPTIONS, DEFAULT_SCAN_CONFIG, MONITORING_CONFIG
    from src.core_logic.targets import parse_target_file
    from src.core_logic.credentials import credential_manager
    from src.core_logic.scan_orchestrator import ScanOrchestrationService
    from src.scan_history_page_panel import scan_history_page
    from src.anomaly_detection_page_panel import anomaly_detection_page
    from src.search_results_page_panel import search_results_page
    from src.visualization_page_panel import visualization_page
    from src.database_page_panel import database_page
    from src.monitoring_page_panel import monitoring_page
    logger.info("Successfully imported all project modules.")
except ImportError as e:
    logger.critical(f"A critical module failed to import: {e}", exc_info=True)
    # For now, we'll set placeholder functions
    logger.warning("Some page modules not yet converted. Using placeholders.")
    scan_history_page = lambda: pn.pane.Markdown("# Scan History - Coming Soon")
    anomaly_detection_page = lambda: pn.pane.Markdown("# Anomaly Detection - Coming Soon")
    search_results_page = lambda: pn.pane.Markdown("# Search Results - Coming Soon")
    visualization_page = lambda: pn.pane.Markdown("# Visualizations - Coming Soon")
    database_page = lambda: pn.pane.Markdown("# Database - Coming Soon")
    monitoring_page = lambda: pn.pane.Markdown("# Monitoring - Coming Soon")

# Initialize Panel
pn.extension('plotly', 'tabulator', sizing_mode='stretch_width', notifications=True)


class WindowsScannerApp(param.Parameterized):
    """
    Main application class for Windows System Scanner Pro using Panel.

    This class manages the application state, UI components, and navigation.
    """

    # Navigation state
    current_page = param.Selector(
        default="Scanner",
        objects=["Scanner", "Monitoring", "Scan History", "Anomaly Detection",
                 "Search Results", "Visualizations", "Database"],
        doc="Current active page"
    )

    # Scanner configuration
    scan_local_machine = param.Boolean(default=True, doc="Scan local machine")
    scan_remote_machines = param.Boolean(default=False, doc="Scan remote machines")
    using_credentials = param.Boolean(default=False, doc="Use credentials for remote scan")
    target_source_type = param.Selector(
        default="Text File",
        objects=["Text File", "Domain", "Active Directory"],
        doc="Target source type"
    )

    # Scan state
    scan_running = param.Boolean(default=False, doc="Is scan currently running")

    # Export options
    export_format_selection = param.Selector(
        default="JSON",
        objects=["JSON", "CSV", "Excel"],
        doc="Export format"
    )
    output_filename_base = param.String(default="scan_report", doc="Output filename base")

    # Monitoring configuration
    monitoring_active = param.Boolean(default=False, doc="Is monitoring active")
    monitoring_target = param.String(default="localhost", doc="Monitoring target")
    monitoring_use_creds = param.Boolean(default=False, doc="Use credentials for monitoring")
    monitoring_interval_seconds = param.Integer(
        default=MONITORING_CONFIG.get("collection_interval_seconds", 10),
        bounds=(5, 60),
        doc="Monitoring refresh interval"
    )

    def __init__(self, **params):
        super().__init__(**params)

        # Initialize application state
        self.active_target_list = []
        self.active_target_source = None
        self.last_scan_results = None

        # WMI and Registry options
        safe_wmi_options = WMI_OPTIONS if isinstance(WMI_OPTIONS, dict) else {}
        safe_reg_options = REG_OPTIONS if isinstance(REG_OPTIONS, dict) else {}

        self.selected_wmi_options = {
            k: d.get('default_enabled', False)
            for k, d in safe_wmi_options.items()
        }
        self.selected_registry_options = {
            k: d.get('default_enabled', False)
            for k, d in safe_reg_options.items()
        }

        # Credentials
        self.domain_name = ""
        self.scan_user = ""
        self.scan_pass = ""
        self.monitoring_domain = ""
        self.monitoring_user = ""
        self.monitoring_pass = ""

        # Create UI components
        self._create_widgets()
        self._create_layout()

    def _create_widgets(self):
        """Create all UI widgets."""

        # Navigation
        self.nav_radio = pn.widgets.RadioButtonGroup(
            name='Navigation',
            options=["Scanner", "Monitoring", "Scan History", "Anomaly Detection",
                    "Search Results", "Visualizations", "Database"],
            value=self.current_page,
            button_type='primary'
        )
        self.nav_radio.param.watch(self._on_nav_change, 'value')

        # Scanner page widgets
        self.scan_local_check = pn.widgets.Checkbox(
            name='Scan Local Machine',
            value=self.scan_local_machine
        )
        self.scan_remote_check = pn.widgets.Checkbox(
            name='Scan Remote Machines',
            value=self.scan_remote_machines
        )
        self.using_creds_check = pn.widgets.Checkbox(
            name='Use Credentials',
            value=self.using_credentials
        )

        self.domain_input = pn.widgets.TextInput(
            name='Domain (optional)',
            placeholder='Enter domain'
        )
        self.user_input = pn.widgets.TextInput(
            name='Username',
            placeholder='Enter username'
        )
        self.pass_input = pn.widgets.PasswordInput(
            name='Password',
            placeholder='Enter password'
        )

        self.target_source_radio = pn.widgets.RadioBoxGroup(
            name='Target Source:',
            options=["Text File", "Domain", "Active Directory"],
            value=self.target_source_type,
            inline=False
        )

        self.file_input = pn.widgets.FileInput(
            name='Upload Target File (.txt)',
            accept='.txt'
        )
        self.file_input.param.watch(self._on_file_upload, 'value')

        # WMI Options
        self.wmi_all_btn = pn.widgets.Button(name='Select All WMI', button_type='success')
        self.wmi_none_btn = pn.widgets.Button(name='Deselect All WMI', button_type='warning')
        self.wmi_all_btn.on_click(self._select_all_wmi)
        self.wmi_none_btn.on_click(self._deselect_all_wmi)

        self.wmi_checkboxes = {}
        for k, opt in WMI_OPTIONS.items():
            cb = pn.widgets.Checkbox(
                name=opt.get('description'),
                value=self.selected_wmi_options[k]
            )
            cb.param.watch(lambda event, key=k: self._on_wmi_change(key, event.new), 'value')
            self.wmi_checkboxes[k] = cb

        # Registry Options
        self.reg_all_btn = pn.widgets.Button(name='Select All Registry', button_type='success')
        self.reg_none_btn = pn.widgets.Button(name='Deselect All Registry', button_type='warning')
        self.reg_all_btn.on_click(self._select_all_registry)
        self.reg_none_btn.on_click(self._deselect_all_registry)

        self.reg_checkboxes = {}
        for k, opt in REG_OPTIONS.items():
            cb = pn.widgets.Checkbox(
                name=opt.get('description'),
                value=self.selected_registry_options[k]
            )
            cb.param.watch(lambda event, key=k: self._on_reg_change(key, event.new), 'value')
            self.reg_checkboxes[k] = cb

        # Export Options
        self.export_format_select = pn.widgets.Select(
            name='Export Format:',
            options=['JSON', 'CSV', 'Excel'],
            value=self.export_format_selection
        )
        self.output_filename_input = pn.widgets.TextInput(
            name='Output Filename Base:',
            value=self.output_filename_base
        )

        # Run Scan Button
        self.run_scan_btn = pn.widgets.Button(
            name='Run Scan',
            button_type='primary',
            width=200
        )
        self.run_scan_btn.on_click(self._run_scan)

        # Monitoring widgets
        self.monitoring_target_input = pn.widgets.TextInput(
            name='Target System',
            value=self.monitoring_target,
            placeholder='localhost or remote hostname/IP'
        )
        self.monitoring_use_creds_check = pn.widgets.Checkbox(
            name='Use Credentials for Remote System',
            value=self.monitoring_use_creds
        )
        self.monitoring_domain_input = pn.widgets.TextInput(
            name='Domain (optional)',
            placeholder='Enter domain'
        )
        self.monitoring_user_input = pn.widgets.TextInput(
            name='Username',
            placeholder='Enter username'
        )
        self.monitoring_pass_input = pn.widgets.PasswordInput(
            name='Password',
            placeholder='Enter password'
        )
        self.monitoring_interval_slider = pn.widgets.IntSlider(
            name='Refresh Interval (seconds)',
            start=MONITORING_CONFIG.get("min_interval", 5),
            end=MONITORING_CONFIG.get("max_interval", 60),
            step=5,
            value=self.monitoring_interval_seconds
        )

        self.start_monitoring_btn = pn.widgets.Button(
            name='🚀 Start Monitoring',
            button_type='primary',
            width=200
        )
        self.start_monitoring_btn.on_click(self._start_monitoring)

        self.stop_monitoring_btn = pn.widgets.Button(
            name='🛑 Stop Monitoring',
            button_type='danger',
            width=200
        )
        self.stop_monitoring_btn.on_click(self._stop_monitoring)

    def _on_nav_change(self, event):
        """Handle navigation change."""
        self.current_page = event.new
        self._update_main_content()

    def _on_file_upload(self, event):
        """Handle file upload."""
        if event.new is not None:
            try:
                # Parse the uploaded file
                import io
                file_content = io.BytesIO(event.new)
                self.active_target_list = parse_target_file(file_content)
                pn.state.notifications.success(
                    f'{len(self.active_target_list)} targets loaded.',
                    duration=3000
                )
            except Exception as e:
                pn.state.notifications.error(f'Error parsing file: {e}', duration=5000)
                logger.error(f"Error parsing target file: {e}", exc_info=True)

    def _on_wmi_change(self, key, value):
        """Handle WMI option change."""
        self.selected_wmi_options[key] = value

    def _on_reg_change(self, key, value):
        """Handle Registry option change."""
        self.selected_registry_options[key] = value

    def _select_all_wmi(self, event):
        """Select all WMI options."""
        for k in WMI_OPTIONS:
            self.selected_wmi_options[k] = True
            self.wmi_checkboxes[k].value = True

    def _deselect_all_wmi(self, event):
        """Deselect all WMI options."""
        for k in WMI_OPTIONS:
            self.selected_wmi_options[k] = False
            self.wmi_checkboxes[k].value = False

    def _select_all_registry(self, event):
        """Select all Registry options."""
        for k in REG_OPTIONS:
            self.selected_registry_options[k] = True
            self.reg_checkboxes[k].value = True

    def _deselect_all_registry(self, event):
        """Deselect all Registry options."""
        for k in REG_OPTIONS:
            self.selected_registry_options[k] = False
            self.reg_checkboxes[k].value = False

    def _run_scan(self, event):
        """Execute the scan."""
        if self.scan_running:
            return

        self.scan_running = True
        self.run_scan_btn.disabled = True
        self.run_scan_btn.name = 'Scanning...'

        try:
            # Build scan configuration
            scan_config = {
                "scan_local_machine": self.scan_local_check.value,
                "scan_remote_machines": self.scan_remote_check.value,
                "targets": self.active_target_list,
                "wmi_options": [k for k, v in self.selected_wmi_options.items() if v],
                "registry_options": [k for k, v in self.selected_registry_options.items() if v],
                "output_format": self.export_format_select.value.lower(),
                "output_filename": self.output_filename_input.value,
            }

            if self.using_creds_check.value:
                scan_config["credentials"] = {
                    "username": self.user_input.value,
                    "password": self.pass_input.value,
                    "domain": self.domain_input.value,
                }

            # Execute scan
            pn.state.notifications.info('Starting scan...', duration=2000)
            orchestrator = ScanOrchestrationService()
            orchestrator.configure_scan(scan_config)
            orchestrator.start_scan_batch()
            self.last_scan_results = orchestrator.get_results()

            pn.state.notifications.success('Scan completed successfully!', duration=5000)
            self._update_scanner_page()

        except Exception as e:
            logger.error(f"Scan failed: {e}", exc_info=True)
            pn.state.notifications.error(f'Scan failed: {e}', duration=5000)

        finally:
            self.scan_running = False
            self.run_scan_btn.disabled = False
            self.run_scan_btn.name = 'Run Scan'

    def _start_monitoring(self, event):
        """Start monitoring."""
        self.monitoring_active = True
        self._update_main_content()

    def _stop_monitoring(self, event):
        """Stop monitoring."""
        self.monitoring_active = False
        self._update_main_content()

    def _create_scanner_sidebar(self):
        """Create the sidebar for the scanner page."""

        # Remote authentication widgets (conditional)
        remote_auth = pn.Column()
        if self.scan_remote_check.value:
            creds_widgets = pn.Column()
            if self.using_creds_check.value:
                creds_widgets.extend([
                    self.domain_input,
                    self.user_input,
                    self.pass_input
                ])

            target_source_widgets = pn.Column()
            if self.target_source_radio.value == "Text File":
                target_source_widgets.append(self.file_input)

            remote_auth.extend([
                pn.pane.Markdown("### Remote Authentication"),
                self.using_creds_check,
                creds_widgets,
                self.target_source_radio,
                target_source_widgets
            ])

        # Bind checkbox changes to update sidebar
        self.scan_remote_check.param.watch(lambda e: self._update_sidebar(), 'value')
        self.using_creds_check.param.watch(lambda e: self._update_sidebar(), 'value')
        self.target_source_radio.param.watch(lambda e: self._update_sidebar(), 'value')

        return pn.Column(
            pn.pane.Markdown("## Scan Configuration"),
            pn.pane.Markdown("### Target Selection"),
            self.scan_local_check,
            self.scan_remote_check,
            remote_auth,
            pn.pane.Markdown("### WMI Options"),
            pn.Row(self.wmi_all_btn, self.wmi_none_btn),
            pn.Card(
                *list(self.wmi_checkboxes.values()),
                title="WMI Details",
                collapsed=True
            ),
            pn.pane.Markdown("### Registry Options"),
            pn.Row(self.reg_all_btn, self.reg_none_btn),
            pn.Card(
                *list(self.reg_checkboxes.values()),
                title="Registry Details",
                collapsed=True
            ),
            pn.pane.Markdown("### Output Options"),
            self.export_format_select,
            self.output_filename_input,
            pn.layout.Divider(),
            self.run_scan_btn,
            width=350,
            scroll=True
        )

    def _create_monitoring_sidebar(self):
        """Create the sidebar for the monitoring page."""

        creds_widgets = pn.Column()
        if self.monitoring_use_creds_check.value:
            creds_widgets.extend([
                self.monitoring_domain_input,
                self.monitoring_user_input,
                self.monitoring_pass_input
            ])

        self.monitoring_use_creds_check.param.watch(lambda e: self._update_sidebar(), 'value')

        monitoring_btn = self.stop_monitoring_btn if self.monitoring_active else self.start_monitoring_btn

        return pn.Column(
            pn.pane.Markdown("## Monitoring Configuration"),
            self.monitoring_target_input,
            self.monitoring_use_creds_check,
            creds_widgets,
            self.monitoring_interval_slider,
            pn.layout.Divider(),
            monitoring_btn,
            width=350
        )

    def _update_sidebar(self):
        """Update the sidebar based on current page and state."""
        if self.current_page == "Scanner":
            self.sidebar.objects = [self._create_scanner_sidebar()]
        elif self.current_page == "Monitoring":
            self.sidebar.objects = [self._create_monitoring_sidebar()]
        else:
            self.sidebar.objects = [pn.pane.Markdown(f"## {self.current_page}")]

    def _create_scanner_page(self):
        """Create the scanner page content."""
        if self.scan_running:
            return pn.Column(
                pn.pane.Markdown("## Scanner"),
                pn.indicators.LoadingSpinner(value=True, size=50),
                pn.pane.Markdown("**Scan is in progress... Please wait.**"),
                sizing_mode='stretch_width'
            )
        elif self.last_scan_results:
            return pn.Column(
                pn.pane.Markdown("## Scanner"),
                pn.pane.Alert("✅ Scan completed successfully!", alert_type="success"),
                pn.Card(
                    pn.pane.JSON(self.last_scan_results, depth=2, theme='light'),
                    title="Scan Results Summary",
                    collapsed=False
                ),
                sizing_mode='stretch_width'
            )
        else:
            return pn.Column(
                pn.pane.Markdown("## Scanner"),
                pn.pane.Alert(
                    "ℹ️ Configure and run a new scan using the controls in the sidebar.",
                    alert_type="info"
                ),
                sizing_mode='stretch_width'
            )

    def _update_scanner_page(self):
        """Update the scanner page after scan completion."""
        self._update_main_content()

    def _update_main_content(self):
        """Update the main content area based on current page."""
        if self.current_page == "Scanner":
            self.main_content.objects = [self._create_scanner_page()]
        elif self.current_page == "Monitoring":
            self.main_content.objects = [monitoring_page()]
        elif self.current_page == "Scan History":
            self.main_content.objects = [scan_history_page()]
        elif self.current_page == "Anomaly Detection":
            self.main_content.objects = [anomaly_detection_page()]
        elif self.current_page == "Search Results":
            self.main_content.objects = [search_results_page()]
        elif self.current_page == "Visualizations":
            self.main_content.objects = [visualization_page()]
        elif self.current_page == "Database":
            self.main_content.objects = [database_page()]

        # Update sidebar
        self._update_sidebar()

    def _create_layout(self):
        """Create the main application layout."""

        # Header
        header = pn.Row(
            pn.pane.Markdown("# 🖥️ Windows System Scanner Pro", sizing_mode='stretch_width'),
            sizing_mode='stretch_width',
            styles={'background': '#1E88E5', 'color': 'white', 'padding': '10px'}
        )

        # Navigation
        nav_row = pn.Row(
            self.nav_radio,
            sizing_mode='stretch_width',
            styles={'padding': '10px', 'background': '#f0f0f0'}
        )

        # Sidebar (dynamic based on current page)
        self.sidebar = pn.Column(width=350, scroll=True)

        # Main content area (dynamic based on current page)
        self.main_content = pn.Column(sizing_mode='stretch_both')

        # Initialize content
        self._update_main_content()

        # Main layout with sidebar
        main_layout = pn.Row(
            self.sidebar,
            pn.layout.Divider(),
            self.main_content,
            sizing_mode='stretch_both'
        )

        # Complete template
        self.layout = pn.Column(
            header,
            nav_row,
            main_layout,
            sizing_mode='stretch_both'
        )

    def view(self):
        """Return the application layout."""
        return self.layout


def create_app():
    """Create and return the Panel application."""
    app = WindowsScannerApp()
    return app.view()


if __name__ == "__main__":
    # Create the application
    app_instance = WindowsScannerApp()

    # Serve the application
    pn.serve(
        app_instance.view(),
        port=5000,
        address='0.0.0.0',
        title='Windows System Scanner Pro',
        show=True,
        autoreload=True
    )
elif __name__.startswith('bokeh'):
    # For deployment with bokeh serve
    create_app().servable()
