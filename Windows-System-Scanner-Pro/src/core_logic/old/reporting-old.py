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
    including JSON, XML, HTML, CSV, and Excel.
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
                <p>Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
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
                'xlsx': cls.generate_consolidated_excel_report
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