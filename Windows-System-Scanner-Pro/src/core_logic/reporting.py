"""
Reporting Module for Windows System Scanner Pro

This module provides functionality for generating consolidated reports
in various formats from scan results data.
"""

import os
import json
import logging
import datetime
from typing import Dict, Any, Optional, List, Union

# Get the configured logger
logger = logging.getLogger("windows_scanner")

class ReportGenerationService:
    """
    Provides report generation functionality for scan results in various formats.
    
    This service can generate consolidated reports from scan data in formats
    including JSON, XML, HTML, CSV, Excel, and Markdown.
    """
    
    @staticmethod
    def generate_consolidated_json_report(
        scan_data: Dict[str, Any],
        base_filename: str,
        output_directory: str = "output_files"
    ) -> Optional[str]:
        """
        Generate a consolidated JSON report from scan results.
        """
        filepath = "" 
        try:
            ReportGenerationService._create_output_directory_if_not_exists(output_directory)
            
            if base_filename.lower().endswith('.json'):
                actual_base_filename = base_filename[:-5]
            else:
                actual_base_filename = base_filename
            
            filename = f"{actual_base_filename}.json"
            filepath = ReportGenerationService._get_unique_filename(output_directory, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(scan_data, f, indent=4)
            
            logger.info(f"Successfully generated JSON report: {filepath}")
            return filepath
        
        except FileNotFoundError as e_fnf: 
            logger.error(f"Failed to create output directory for JSON report '{base_filename}': {e_fnf}", exc_info=True)
            raise 
        except PermissionError as e_perm: 
            logger.error(f"Permission denied writing JSON report '{filepath}': {e_perm}", exc_info=True)
            raise 
        except Exception as e:
            logger.error(f"Error generating JSON report for {base_filename} (path: {filepath}): {str(e)}", exc_info=True)
            return None

    @staticmethod
    def generate_consolidated_xml_report(
        scan_data: Dict[str, Any],
        base_filename: str,
        output_directory: str = "output_files"
    ) -> Optional[str]:
        """
        Generate a consolidated XML report from scan results.
        """
        try:
            from dicttoxml import dicttoxml 
        except ImportError:
            logger.critical("The 'dicttoxml' library is required for XML report generation but is not installed. Please run: pip install dicttoxml")
            raise 

        filepath = "" 
        try:
            ReportGenerationService._create_output_directory_if_not_exists(output_directory)
            
            if base_filename.lower().endswith('.xml'):
                actual_base_filename = base_filename[:-4]
            else:
                actual_base_filename = base_filename
            
            filename = f"{actual_base_filename}.xml"
            filepath = ReportGenerationService._get_unique_filename(output_directory, filename)

            logger.debug(f"Attempting to convert scan_data to XML for: {filepath}")
            
            xml_data = dicttoxml(scan_data, custom_root='ScanResults', attr_type=False)
            xml_data_decoded = xml_data.decode('utf-8') 

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(xml_data_decoded)
            
            logger.info(f"Successfully generated XML report: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Error generating XML report for {base_filename} (path: {filepath}): {str(e)}", exc_info=True)
            return None

    @staticmethod
    def generate_consolidated_html_report(
        scan_data: Dict[str, Any],
        base_filename: str,
        output_directory: str = "output_files"
    ) -> Optional[str]:
        """
        Generate a consolidated HTML report from scan results.
        """
        filepath = "" 
        try:
            ReportGenerationService._create_output_directory_if_not_exists(output_directory)
            
            if base_filename.lower().endswith('.html'):
                actual_base_filename = base_filename[:-5]
            else:
                actual_base_filename = base_filename
            
            filename = f"{actual_base_filename}.html"
            filepath = ReportGenerationService._get_unique_filename(output_directory, filename)

            html_content = f"""
            <html>
            <head>
                <title>Scan Report: {actual_base_filename}</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    h1 {{ color: #333; }}
                    h2 {{ color: #555; border-bottom: 1px solid #eee; padding-bottom: 5px; }}
                    h3 {{ color: #777; }}
                    pre {{ background-color: #f4f4f4; padding: 10px; border: 1px solid #ddd; overflow-x: auto; white-space: pre-wrap; word-wrap: break-word; }}
                    table {{ border-collapse: collapse; width: 100%; margin-bottom: 20px; }}
                    th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; vertical-align: top; }}
                    th {{ background-color: #f9f9f9; }}
                    .error {{ color: red; font-weight: bold; }}
                    .collected {{ color: green; }}
                </style>
            </head>
            <body>
                <h1>Scan Report: {actual_base_filename}</h1>
                <p>Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            """

            for host, data in scan_data.items():
                html_content += f"<h2>Host: {host}</h2>"
                html_content += f"<p>Scan Timestamp: {data.get('timestamp', 'N/A')}</p>"

                if "wmi_data" in data and isinstance(data["wmi_data"], dict):
                    html_content += "<h3>WMI Data</h3>"
                    for wmi_class, wmi_details in data["wmi_data"].items():
                        status = wmi_details.get('status', 'unknown')
                        status_class = 'collected' if status == 'collected' else 'error' if 'error' in status else ''
                        html_content += f"<h4>{wmi_class} (Status: <span class='{status_class}'>{status}</span>, Count: {wmi_details.get('count', 0)})</h4>"
                        if wmi_details.get("data") and isinstance(wmi_details["data"], list):
                            for item in wmi_details["data"]:
                                html_content += "<pre>" + json.dumps(item, indent=2) + "</pre>"
                        elif wmi_details.get("error"):
                             html_content += f"<p class='error'>Error: {wmi_details['error']}</p>"
                
                if "registry_data" in data and isinstance(data["registry_data"], dict):
                    html_content += "<h3>Registry Data</h3>"
                    for reg_path, reg_details in data["registry_data"].items():
                        status = reg_details.get('status', 'unknown')
                        status_class = 'collected' if status == 'collected' else 'error' if 'error' in status else ''
                        html_content += f"<h4>{reg_path} (Status: <span class='{status_class}'>{status}</span>, Count: {reg_details.get('count', 0)})</h4>"
                        if reg_details.get("values") and isinstance(reg_details["values"], dict) and not reg_details["values"].get("Error"): # Check if 'values' is a dict and not an error message
                            html_content += "<pre>" + json.dumps(reg_details["values"], indent=2) + "</pre>"
                        elif reg_details.get("error"): # Explicit error field
                             html_content += f"<p class='error'>Error: {reg_details['error']}</p>"
                        elif isinstance(reg_details.get("values"), dict) and reg_details["values"].get("Error"): # Error inside values
                             html_content += f"<p class='error'>Error: {reg_details['values']['Error']}</p>"


                if "errors" in data and data["errors"]: # General errors for the host
                    html_content += "<h3>General Errors for Host</h3><ul>"
                    for error_item in data["errors"]:
                         html_content += f"<li class='error'>{error_item}</li>"
                    html_content += "</ul>"
            
            html_content += """
            </body>
            </html>
            """

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"Successfully generated HTML report: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Error generating HTML report for {base_filename} (path: {filepath}): {str(e)}", exc_info=True)
            return None

    @staticmethod
    def generate_consolidated_markdown_report(
        scan_data: Dict[str, Any],
        base_filename: str,
        output_directory: str = "output_files"
    ) -> Optional[str]:
        """
        Generate a consolidated Markdown report from scan results with enhanced system information.
        """
        filepath = ""
        try:
            ReportGenerationService._create_output_directory_if_not_exists(output_directory)
            
            if base_filename.lower().endswith('.md'):
                actual_base_filename = base_filename[:-3]
            else:
                actual_base_filename = base_filename
            
            filename = f"{actual_base_filename}.md"
            filepath = ReportGenerationService._get_unique_filename(output_directory, filename)

            # Generate enhanced Markdown content
            markdown_content = f"# Scan Report: {actual_base_filename}\n\n"
            markdown_content += f"**Generated on:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            markdown_content += f"**Total Systems Scanned:** {len(scan_data)}\n\n"
            markdown_content += "---\n\n"

            for host, data in scan_data.items():
                markdown_content += f"## System: {host}\n\n"
                markdown_content += f"**Scan Timestamp:** {data.get('timestamp', 'N/A')}\n\n"

                # Extract enhanced system information (using same logic as search results)
                system_info = ReportGenerationService._extract_system_info_for_markdown(data)
                
                if any(value != "N/A" for value in system_info.values()):
                    markdown_content += "### System Information\n\n"
                    markdown_content += "| Attribute | Value |\n"
                    markdown_content += "|-----------|-------|\n"
                    for key, value in system_info.items():
                        markdown_content += f"| {key} | {value} |\n"
                    markdown_content += "\n"

                # Network information
                network_info = ReportGenerationService._extract_network_info_for_markdown(data)
                if network_info:
                    markdown_content += "### Network Configuration\n\n"
                    for i, adapter in enumerate(network_info, 1):
                        markdown_content += f"#### Network Adapter {i}\n\n"
                        markdown_content += "| Property | Value |\n"
                        markdown_content += "|----------|-------|\n"
                        for key, value in adapter.items():
                            markdown_content += f"| {key} | {value} |\n"
                        markdown_content += "\n"

                # Hardware information
                hardware_info = ReportGenerationService._extract_hardware_info_for_markdown(data)
                if any(value != "N/A" for value in hardware_info.values()):
                    markdown_content += "### Hardware Specifications\n\n"
                    markdown_content += "| Component | Details |\n"
                    markdown_content += "|-----------|----------|\n"
                    for key, value in hardware_info.items():
                        markdown_content += f"| {key} | {value} |\n"
                    markdown_content += "\n"

                # WMI Data Summary
                if "wmi_data" in data and isinstance(data["wmi_data"], dict):
                    wmi_summary = ReportGenerationService._get_wmi_summary_for_markdown(data["wmi_data"])
                    if wmi_summary:
                        markdown_content += "### WMI Data Summary\n\n"
                        markdown_content += "| WMI Class | Status | Items | Details |\n"
                        markdown_content += "|-----------|--------|-------|----------|\n"
                        for wmi_info in wmi_summary:
                            status_icon = "✅" if wmi_info["status"] == "collected" else "❌"
                            markdown_content += f"| {wmi_info['class']} | {status_icon} {wmi_info['status']} | {wmi_info['count']} | {wmi_info['details']} |\n"
                        markdown_content += "\n"

                # Registry Data Summary
                if "registry_data" in data and isinstance(data["registry_data"], dict):
                    reg_summary = ReportGenerationService._get_registry_summary_for_markdown(data["registry_data"])
                    if reg_summary:
                        markdown_content += "### Registry Data Summary\n\n"
                        markdown_content += "| Registry Path | Status | Values | Details |\n"
                        markdown_content += "|---------------|--------|--------|----------|\n"
                        for reg_info in reg_summary:
                            status_icon = "✅" if reg_info["status"] == "collected" else "❌"
                            markdown_content += f"| `{reg_info['path']}` | {status_icon} {reg_info['status']} | {reg_info['count']} | {reg_info['details']} |\n"
                        markdown_content += "\n"

                # Errors section
                if "errors" in data and data["errors"]:
                    markdown_content += "### Errors Encountered\n\n"
                    for i, error in enumerate(data["errors"], 1):
                        markdown_content += f"{i}. `{error}`\n"
                    markdown_content += "\n"

                markdown_content += "---\n\n"

            # Footer
            markdown_content += "*Report generated by Windows System Scanner Pro*\n"

            # Write to file
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
            
            logger.info(f"Successfully generated Markdown report: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Error generating Markdown report for {base_filename} (path: {filepath}): {str(e)}", exc_info=True)
            return None

    @staticmethod
    def _extract_system_info_for_markdown(scan_data: Dict[str, Any]) -> Dict[str, str]:
        """Extract system information from scan data for Markdown report (same logic as search results)."""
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
            wmi_data = scan_data.get('wmi_data', {})
            
            # Look through character keys for computer system data
            for key, value in wmi_data.items():
                if isinstance(value, dict) and 'data' in value:
                    data_entries = value.get('data', [])
                    if isinstance(data_entries, list) and len(data_entries) > 0:
                        first_entry = data_entries[0]
                        if isinstance(first_entry, dict):
                            # Check if this looks like computer system data
                            computer_system_indicators = ['Name', 'DNSHostName', 'Manufacturer', 'Model', 'Domain']
                            if any(indicator in first_entry for indicator in computer_system_indicators):
                                name = (first_entry.get('DNSHostName') or 
                                       first_entry.get('Name') or 
                                       first_entry.get('Caption', 'N/A'))
                                system_info["Computer Name"] = name
                                system_info["Manufacturer"] = first_entry.get('Manufacturer', 'N/A')
                                system_info["Model"] = first_entry.get('Model', 'N/A')
                                system_info["Domain"] = first_entry.get('Domain', 'N/A')
                                
                            # Check if this looks like OS data
                            os_indicators = ['Caption', 'Version', 'OSArchitecture']
                            if any(indicator in first_entry for indicator in os_indicators) and 'Windows' in str(first_entry.get('Caption', '')):
                                system_info["Operating System"] = first_entry.get('Caption', 'N/A')
                                system_info["OS Version"] = first_entry.get('Version', 'N/A')
                                system_info["Architecture"] = first_entry.get('OSArchitecture', 'N/A')
        
        except Exception as e:
            logger.debug(f"Error extracting system info for Markdown: {e}")
        
        return system_info

    @staticmethod
    def _extract_network_info_for_markdown(scan_data: Dict[str, Any]) -> List[Dict[str, str]]:
        """Extract network information for Markdown report."""
        network_adapters = []
        
        try:
            wmi_data = scan_data.get('wmi_data', {})
            
            for key, value in wmi_data.items():
                if isinstance(value, dict) and 'data' in value:
                    data_entries = value.get('data', [])
                    if isinstance(data_entries, list):
                        for entry in data_entries:
                            if isinstance(entry, dict):
                                network_indicators = ['IPAddress', 'MACAddress', 'IPEnabled', 'Description']
                                if any(indicator in entry for indicator in network_indicators) and entry.get('IPEnabled'):
                                    adapter_info = {
                                        "Description": entry.get('Description', 'N/A'),
                                        "IP Address": ', '.join(entry.get('IPAddress', [])) if entry.get('IPAddress') else 'N/A',
                                        "MAC Address": entry.get('MACAddress', 'N/A'),
                                        "DHCP Enabled": 'Yes' if entry.get('DHCPEnabled') else 'No',
                                        "Default Gateway": ', '.join(entry.get('DefaultIPGateway', [])) if entry.get('DefaultIPGateway') else 'N/A'
                                    }
                                    network_adapters.append(adapter_info)
                        
        except Exception as e:
            logger.debug(f"Error extracting network info for Markdown: {e}")
        
        return network_adapters

    @staticmethod
    def _extract_hardware_info_for_markdown(scan_data: Dict[str, Any]) -> Dict[str, str]:
        """Extract hardware information for Markdown report."""
        hardware_info = {
            "Processor": "N/A",
            "Total Memory": "N/A",
            "Number of Processors": "N/A",
            "System Type": "N/A"
        }
        
        try:
            wmi_data = scan_data.get('wmi_data', {})
            
            for key, value in wmi_data.items():
                if isinstance(value, dict) and 'data' in value:
                    data_entries = value.get('data', [])
                    if isinstance(data_entries, list) and len(data_entries) > 0:
                        first_entry = data_entries[0]
                        if isinstance(first_entry, dict):
                            # Check for processor data
                            if 'Name' in first_entry and ('Intel' in str(first_entry.get('Name', '')) or 'AMD' in str(first_entry.get('Name', ''))):
                                hardware_info["Processor"] = first_entry.get('Name', 'N/A')
                            
                            # Check for memory information
                            if 'TotalPhysicalMemory' in first_entry:
                                total_memory = first_entry.get('TotalPhysicalMemory')
                                if total_memory:
                                    memory_gb = round(int(total_memory) / (1024**3), 2)
                                    hardware_info["Total Memory"] = f"{memory_gb} GB"
                            
                            # Check for processor count and system type
                            if 'NumberOfProcessors' in first_entry:
                                hardware_info["Number of Processors"] = str(first_entry.get('NumberOfProcessors', 'N/A'))
                            if 'SystemType' in first_entry:
                                hardware_info["System Type"] = first_entry.get('SystemType', 'N/A')
                        
        except Exception as e:
            logger.debug(f"Error extracting hardware info for Markdown: {e}")
        
        return hardware_info

    @staticmethod
    def _get_wmi_summary_for_markdown(wmi_data: Dict[str, Any]) -> List[Dict[str, str]]:
        """Generate WMI summary for Markdown report."""
        summary = []
        
        for wmi_class, wmi_details in wmi_data.items():
            if isinstance(wmi_details, dict):
                status = wmi_details.get('status', 'unknown')
                count = wmi_details.get('count', 0)
                error = wmi_details.get('error', '')
                
                details = f"{count} items" if status == 'collected' else error or 'No data'
                
                summary.append({
                    'class': wmi_class,
                    'status': status,
                    'count': str(count),
                    'details': details
                })
        
        return summary

    @staticmethod
    def _get_registry_summary_for_markdown(registry_data: Dict[str, Any]) -> List[Dict[str, str]]:
        """Generate Registry summary for Markdown report."""
        summary = []
        
        for reg_path, reg_details in registry_data.items():
            if isinstance(reg_details, dict):
                status = reg_details.get('status', 'unknown')
                values = reg_details.get('values', {})
                count = len(values) if isinstance(values, dict) and not values.get('Error') else 0
                error = reg_details.get('error', '')
                
                if isinstance(values, dict) and values.get('Error'):
                    error = values['Error']
                
                details = f"{count} values" if status == 'collected' else error or 'No data'
                
                summary.append({
                    'path': reg_path,
                    'status': status,
                    'count': str(count),
                    'details': details
                })
        
        return summary

    @staticmethod
    def _flatten_scan_data_for_tabular(scan_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Helper function to flatten scan_data for CSV/Excel.
        """
        all_data_flat = []
        for host, host_data in scan_data.items():
            base_info = {"Host": host, "Timestamp": host_data.get("timestamp")}
            
            # Flatten WMI data
            if "wmi_data" in host_data and isinstance(host_data["wmi_data"], dict):
                for wmi_class, wmi_details in host_data["wmi_data"].items():
                    if wmi_details.get("status") == "collected" and wmi_details.get("data") and isinstance(wmi_details["data"], list):
                        for item_index, item in enumerate(wmi_details["data"]):
                            flat_item = {**base_info, "DataType": "WMI", "Category": wmi_class, "ItemIndex": item_index + 1, "Status": "Collected"}
                            if isinstance(item, dict):
                                for k, v in item.items():
                                    flat_item[f"WMI_{k}"] = str(v) if isinstance(v, (list, dict)) else v
                            else: 
                                flat_item["WMI_Value"] = str(item) if isinstance(item, (list, dict)) else item
                            all_data_flat.append(flat_item)
                    elif wmi_details.get("status") != "collected" or wmi_details.get("error"):
                         all_data_flat.append({
                             **base_info, 
                             "DataType": "WMI", "Category": wmi_class, 
                             "Status": wmi_details.get("status", "error"), 
                             "Error": wmi_details.get("error", "Unknown WMI error")
                        })
            
            # Flatten Registry data
            if "registry_data" in host_data and isinstance(host_data["registry_data"], dict):
                 for reg_path, reg_details in host_data["registry_data"].items():
                    if reg_details.get("status") == "collected" and reg_details.get("values") and isinstance(reg_details["values"], dict) and not reg_details["values"].get("Error"):
                        # For collected registry data, create one row per registry path, with values as columns
                        flat_item_reg_path = {**base_info, "DataType": "Registry", "Category": reg_path, "Status": "Collected"}
                        for k,v in reg_details["values"].items():
                            flat_item_reg_path[f"RegValue_{k}"] = str(v) if isinstance(v, (list,dict)) else v
                        all_data_flat.append(flat_item_reg_path)
                    elif reg_details.get("status") != "collected" or reg_details.get("error") or (isinstance(reg_details.get("values"), dict) and reg_details["values"].get("Error")):
                         error_message = reg_details.get("error", "Unknown registry error")
                         if isinstance(reg_details.get("values"), dict) and reg_details["values"].get("Error"):
                             error_message = reg_details["values"]["Error"]
                         all_data_flat.append({
                             **base_info, 
                             "DataType": "Registry", "Category": reg_path, 
                             "Status": reg_details.get("status", "error"), 
                             "Error": error_message
                        })
            
            # General host errors
            if "errors" in host_data and isinstance(host_data["errors"], list):
                for error_index, error_item in enumerate(host_data["errors"]): 
                    all_data_flat.append({**base_info, "DataType": "GeneralHostError", "ErrorIndex": error_index + 1, "Error": error_item, "Status": "Error"})
        return all_data_flat

    @staticmethod
    def generate_consolidated_csv_report(
        scan_data: Dict[str, Any],
        base_filename: str,
        output_directory: str = "output_files"
    ) -> Optional[str]:
        """
        Generate a consolidated CSV report from scan results.
        """
        logger.info("Attempting CSV report generation. Note: Complex nested data will be flattened.")
        filepath = "" 
        try:
            import pandas as pd 
        except ImportError:
            logger.critical("The 'pandas' library is required for CSV report generation. Please run: pip install pandas")
            return None 

        try:
            ReportGenerationService._create_output_directory_if_not_exists(output_directory)
            if base_filename.lower().endswith('.csv'):
                actual_base_filename = base_filename[:-4]
            else:
                actual_base_filename = base_filename
            filename = f"{actual_base_filename}.csv"
            filepath = ReportGenerationService._get_unique_filename(output_directory, filename)

            all_data_flat = ReportGenerationService._flatten_scan_data_for_tabular(scan_data)
            
            if not all_data_flat:
                logger.warning(f"No data was flattened for CSV report: {base_filename}. Creating a report with a message.")
                df = pd.DataFrame([{"Host": "N/A", "Timestamp": "N/A", "DataType": "Info", "Message": "No processable data found for CSV report."}])
            else:
                df = pd.DataFrame(all_data_flat)

            df.to_csv(filepath, index=False, encoding='utf-8')
            logger.info(f"Successfully generated CSV report: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Error during CSV report generation for {base_filename} (path: {filepath}): {str(e)}", exc_info=True)
            return None

    @staticmethod
    def generate_consolidated_excel_report(
        scan_data: Dict[str, Any],
        base_filename: str,
        output_directory: str = "output_files"
    ) -> Optional[str]:
        """
        Generate a consolidated Excel report from scan results.
        """
        logger.info("Attempting Excel report generation. Note: Complex nested data will be flattened into sheets.")
        filepath = "" 
        try:
            import pandas as pd 
        except ImportError:
            logger.critical("The 'pandas' library is required for Excel report generation. Please run: pip install pandas openpyxl")
            return None 
        
        try:
            import openpyxl # Check for the Excel engine
        except ImportError:
            logger.critical("The 'openpyxl' library is required for Excel report generation with pandas. Please run: pip install openpyxl")
            return None

        try:
            ReportGenerationService._create_output_directory_if_not_exists(output_directory)
            
            if base_filename.lower().endswith('.xlsx'):
                actual_base_filename = base_filename[:-5]
            else:
                actual_base_filename = base_filename
            filename = f"{actual_base_filename}.xlsx"
            filepath = ReportGenerationService._get_unique_filename(output_directory, filename)

            all_data_flat = ReportGenerationService._flatten_scan_data_for_tabular(scan_data)
            summary_data = [] 

            for host, host_data in scan_data.items():
                summary_data.append({
                    "Host": host, 
                    "Timestamp": host_data.get("timestamp"),
                    "WMI_Classes_Scanned": len(host_data.get("wmi_data", {})),
                    "Registry_Paths_Scanned": len(host_data.get("registry_data", {})),
                    "Host_Errors_Count": len(host_data.get("errors", []))
                })
            
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer: 
                if all_data_flat:
                    df_details = pd.DataFrame(all_data_flat)
                    df_details.to_excel(writer, sheet_name='Detailed Scan Data', index=False)
                else: 
                    pd.DataFrame([{"Host": "N/A", "Timestamp": "N/A", "DataType": "Info", "Message": "No detailed data available for Excel report."}]).to_excel(writer, sheet_name='Detailed Scan Data', index=False)

                if summary_data:
                    df_summary = pd.DataFrame(summary_data)
                    df_summary.to_excel(writer, sheet_name='Scan Summary', index=False)
                else:
                     pd.DataFrame([{"Message": "No summary data available."}]).to_excel(writer, sheet_name='Scan Summary', index=False)
            
            logger.info(f"Successfully generated Excel report: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Error during Excel report generation for {base_filename} (path: {filepath}): {str(e)}", exc_info=True)
            return None

    @staticmethod
    def _create_output_directory_if_not_exists(output_directory: str) -> None:
        """Create the output directory if it doesn't exist."""
        try:
            if not os.path.exists(output_directory):
                os.makedirs(output_directory)
                logger.info(f"Created output directory: {output_directory}")
        except Exception as e:
            logger.error(f"Failed to create output directory '{output_directory}': {e}", exc_info=True)
            raise FileNotFoundError(f"Failed to create output directory '{output_directory}': {e}")


    @staticmethod
    def _get_unique_filename(output_dir: str, filename: str) -> str:
        """Generate a unique filename by appending a counter if the file already exists."""
        base, ext = os.path.splitext(filename)
        counter = 1
        unique_filepath = os.path.join(output_dir, filename)
        while os.path.exists(unique_filepath):
            unique_filepath = os.path.join(output_dir, f"{base}_{counter}{ext}")
            counter += 1
        return unique_filepath

    @classmethod
    def generate_consolidated_report(
        cls, 
        scan_data: Dict[str, Any], 
        format_type: str, 
        base_filename: str, 
        output_directory: str = "output_files"
    ) -> Optional[str]:
        """
        Generate a consolidated report in the specified format.
        """
        try:
            report_generators = {
                'json': cls.generate_consolidated_json_report,
                'xml': cls.generate_consolidated_xml_report,
                'html': cls.generate_consolidated_html_report,
                'csv': cls.generate_consolidated_csv_report,
                'xlsx': cls.generate_consolidated_excel_report,
                'md': cls.generate_consolidated_markdown_report,
                'markdown': cls.generate_consolidated_markdown_report
            }
            
            generator = report_generators.get(format_type.lower())
            
            if generator:
                return generator(scan_data, base_filename, output_directory)
            else:
                logger.error(f"Unsupported report format: {format_type}")
                return None
                
        except Exception as e:
            logger.error(f"Error generating {format_type} report: {str(e)}", exc_info=True)
            return None
            