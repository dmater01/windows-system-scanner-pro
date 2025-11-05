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
    including JSON, XML, HTML, CSV, and Excel, and provides search capabilities
    for finding specific computers within scan results data.
    """
    
    @staticmethod
    def generate_consolidated_json_report(
        scan_data: Dict[str, Any],
        base_filename: str,
        output_directory: str = "output_files"
    ) -> Optional[str]:
        """
        Generate a consolidated JSON report from scan results.
        
        Args:
            scan_data: Dictionary with hostnames as keys and scan results as values
            base_filename: Base name for the output file (without extension)
            output_directory: Directory where the report should be saved
            
        Returns:
            Path to the generated file if successful, None if failed
            
        Raises:
            FileNotFoundError: If output directory cannot be created
            PermissionError: If file cannot be written due to permissions
        """
        filepath = "" # Initialize filepath
        try:
            ReportGenerationService._create_output_directory_if_not_exists(output_directory)
            
            # Ensure filename construction handles cases where base_filename might include .json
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
        
        except FileNotFoundError as e_fnf: # Specific exception for directory creation
            logger.error(f"Failed to create output directory for JSON report '{base_filename}': {e_fnf}", exc_info=True)
            raise # Re-raise to inform the caller
        except PermissionError as e_perm: # Specific exception for file writing
            logger.error(f"Permission denied writing JSON report '{filepath}': {e_perm}", exc_info=True)
            raise # Re-raise to inform the caller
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
        
        Args:
            scan_data: Dictionary with hostnames as keys and scan results as values
            base_filename: Base name for the output file (without extension)
            output_directory: Directory where the report should be saved
            
        Returns:
            Path to the generated file if successful, None if failed
            
        Raises:
            ImportError: If 'dicttoxml' library is not installed
        """
        # logger.info("XML report generation requested but not yet implemented") # FIXED: Commented out
        # return None                                                           # FIXED: Commented out

        try:
            from dicttoxml import dicttoxml # type: ignore
        except ImportError:
            logger.critical("The 'dicttoxml' library is required for XML report generation but is not installed. Please run: pip install dicttoxml")
            raise # Re-raise for the caller to handle or log appropriately

        filepath = "" # Initialize filepath
        try:
            ReportGenerationService._create_output_directory_if_not_exists(output_directory)
            
            # Ensure filename construction
            if base_filename.lower().endswith('.xml'):
                actual_base_filename = base_filename[:-4]
            else:
                actual_base_filename = base_filename
            
            filename = f"{actual_base_filename}.xml"
            filepath = ReportGenerationService._get_unique_filename(output_directory, filename)

            logger.debug(f"Attempting to convert scan_data to XML for: {filepath}")
            
            # Convert the dictionary to XML bytes using dicttoxml
            xml_data = dicttoxml(scan_data, custom_root='ScanResults', attr_type=False)
            xml_data_decoded = xml_data.decode('utf-8') # Decode bytes to string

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
        (Basic implementation, consider using a templating engine for more complex reports)
        
        Args:
            scan_data: Dictionary with hostnames as keys and scan results as values
            base_filename: Base name for the output file (without extension)
            output_directory: Directory where the report should be saved
            
        Returns:
            Path to the generated file if successful, None if failed
        """
        filepath = "" # Initialize filepath
        try:
            ReportGenerationService._create_output_directory_if_not_exists(output_directory)
            
            if base_filename.lower().endswith('.html'):
                actual_base_filename = base_filename[:-5]
            else:
                actual_base_filename = base_filename
            
            filename = f"{actual_base_filename}.html"
            filepath = ReportGenerationService._get_unique_filename(output_directory, filename)

            # Basic HTML structure
            html_content = f"""
            <html>
            <head>
                <title>Scan Report: {actual_base_filename}</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    h1 {{ color: #333; }}
                    h2 {{ color: #555; border-bottom: 1px solid #eee; padding-bottom: 5px; }}
                    h3 {{ color: #777; }}
                    pre {{ background-color: #f4f4f4; padding: 10px; border: 1px solid #ddd; overflow-x: auto; }}
                    table {{ border-collapse: collapse; width: 100%; margin-bottom: 20px; }}
                    th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; vertical-align: top; }}
                    th {{ background-color: #f9f9f9; }}
                    .error {{ color: red; font-weight: bold; }}
                    .collected {{ color: green; }}
                    .placeholder {{ font-style: italic; color: #888; }}
                </style>
            </head>
            <body>
                <h1>Scan Report: {actual_base_filename}</h1>
                <p>Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            """

            for host, data in scan_data.items():
                html_content += f"<h2>Host: {host}</h2>"
                html_content += f"<p>Scan Timestamp: {data.get('timestamp', 'N/A')}</p>"

                if "wmi_data" in data:
                    html_content += "<h3>WMI Data</h3>"
                    for wmi_class, wmi_details in data["wmi_data"].items():
                        html_content += f"<h4>{wmi_class} (Status: <span class='{wmi_details.get('status', '')}'>{wmi_details.get('status', 'N/A')}</span>, Count: {wmi_details.get('count', 0)})</h4>"
                        if wmi_details.get("data") and isinstance(wmi_details["data"], list):
                            for item in wmi_details["data"]:
                                html_content += "<pre>" + json.dumps(item, indent=2) + "</pre>"
                        elif wmi_details.get("error"):
                             html_content += f"<p class='error'>Error: {wmi_details['error']}</p>"
                
                if "registry_data" in data:
                    html_content += "<h3>Registry Data</h3>"
                    for reg_path, reg_details in data["registry_data"].items():
                        html_content += f"<h4>{reg_path} (Status: <span class='{reg_details.get('status', '')}'>{reg_details.get('status', 'N/A')}</span>, Count: {reg_details.get('count', 0)})</h4>"
                        if reg_details.get("values"):
                            html_content += "<pre>" + json.dumps(reg_details["values"], indent=2) + "</pre>"
                        elif reg_details.get("error"):
                             html_content += f"<p class='error'>Error: {reg_details['error']}</p>"

                if "errors" in data and data["errors"]:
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
    def generate_consolidated_csv_report(
        scan_data: Dict[str, Any],
        base_filename: str,
        output_directory: str = "output_files"
    ) -> Optional[str]:
        """
        Generate a consolidated CSV report from scan results.
        # Detailed CSV generation logic to be implemented. This is a placeholder.
        """
        logger.warning("CSV report generation is a placeholder and may not be fully functional for all data structures.") # Clarified warning
        filepath = "" # Initialize
        try:
            import pandas as pd # type: ignore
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

            all_data_flat = []
            for host, host_data in scan_data.items():
                base_info = {"Host": host, "Timestamp": host_data.get("timestamp")}
                
                # Flatten WMI data
                if "wmi_data" in host_data:
                    for wmi_class, wmi_details in host_data["wmi_data"].items():
                        if wmi_details.get("status") == "collected" and wmi_details.get("data"):
                            for item_index, item in enumerate(wmi_details["data"]): # Added index for multiple items
                                flat_item = {**base_info, "DataType": "WMI", "Category": wmi_class, "ItemIndex": item_index}
                                if isinstance(item, dict):
                                    for k, v in item.items():
                                        flat_item[f"WMI_{k}"] = str(v) if isinstance(v, (list, dict)) else v
                                else: # Handle non-dict items if they occur
                                    flat_item[f"WMI_Value"] = str(item) if isinstance(item, (list, dict)) else item
                                all_data_flat.append(flat_item)
                        elif wmi_details.get("error"):
                             all_data_flat.append({**base_info, "DataType": "WMI", "Category": wmi_class, "Error": wmi_details["error"]})
                
                # Flatten Registry data
                if "registry_data" in host_data:
                     for reg_path, reg_details in host_data["registry_data"].items():
                        if reg_details.get("status") == "collected" and reg_details.get("values"):
                            flat_item = {**base_info, "DataType": "Registry", "Category": reg_path}
                            if isinstance(reg_details["values"], dict):
                                for k,v in reg_details["values"].items():
                                    flat_item[f"Reg_{k}"] = str(v) if isinstance(v, (list,dict)) else v
                            else: # Handle non-dict values if they occur
                                 flat_item[f"Reg_Value"] = str(reg_details["values"]) if isinstance(reg_details["values"], (list,dict)) else reg_details["values"]
                            all_data_flat.append(flat_item)
                        elif reg_details.get("error"):
                             all_data_flat.append({**base_info, "DataType": "Registry", "Category": reg_path, "Error": reg_details["error"]})
                
                if "errors" in host_data and host_data["errors"]:
                    for error_index, error_item in enumerate(host_data["errors"]): # Added index
                        all_data_flat.append({**base_info, "DataType": "GeneralError", "ErrorIndex": error_index, "Error": error_item})
            
            if not all_data_flat:
                logger.warning(f"No data flattened for CSV report: {base_filename}. Creating an empty report or report with a message.")
                df = pd.DataFrame([{"Message": "No processable data found for CSV report."}])
            else:
                df = pd.DataFrame(all_data_flat)

            df.to_csv(filepath, index=False, encoding='utf-8')
            logger.info(f"Attempted CSV report generation (placeholder functionality): {filepath}") # Clarified log
            return filepath

        except Exception as e:
            logger.error(f"Error during CSV report generation (placeholder) for {base_filename} (path: {filepath}): {str(e)}", exc_info=True)
            return None

    @staticmethod
    def generate_consolidated_excel_report(
        scan_data: Dict[str, Any],
        base_filename: str,
        output_directory: str = "output_files"
    ) -> Optional[str]:
        """
        Generate a consolidated Excel report from scan results.
        # Detailed Excel generation logic to be implemented. This is a placeholder.
        """
        logger.warning("Excel report generation is a placeholder and may not be fully functional for all data structures.") # Clarified warning
        filepath = "" # Initialize
        try:
            import pandas as pd # type: ignore
        except ImportError:
            logger.critical("The 'pandas' library is required for Excel report generation. Please run: pip install pandas openpyxl")
            return None 

        try:
            ReportGenerationService._create_output_directory_if_not_exists(output_directory)
            
            if base_filename.lower().endswith('.xlsx'):
                actual_base_filename = base_filename[:-5]
            else:
                actual_base_filename = base_filename
            filename = f"{actual_base_filename}.xlsx"

            filepath = ReportGenerationService._get_unique_filename(output_directory, filename)

            all_data_flat = [] 
            summary_data = [] 

            for host, host_data in scan_data.items():
                summary_data.append({
                    "Host": host, 
                    "Timestamp": host_data.get("timestamp"),
                    "WMI_Classes_Scanned": len(host_data.get("wmi_data", {})),
                    "Registry_Paths_Scanned": len(host_data.get("registry_data", {})),
                    "Host_Errors": len(host_data.get("errors", []))
                })
                base_info = {"Host": host, "Timestamp": host_data.get("timestamp")}
                if "wmi_data" in host_data:
                    for wmi_class, wmi_details in host_data["wmi_data"].items():
                        if wmi_details.get("status") == "collected" and wmi_details.get("data"):
                             for item_index, item in enumerate(wmi_details["data"]): # Added index
                                flat_item = {**base_info, "DataType": "WMI", "Category": wmi_class, "ItemIndex": item_index}
                                if isinstance(item, dict):
                                    for k, v in item.items():
                                        flat_item[f"WMI_{k}"] = str(v) if isinstance(v, (list, dict)) else v
                                else: # Handle non-dict items
                                    flat_item[f"WMI_Value"] = str(item) if isinstance(item, (list, dict)) else item
                                all_data_flat.append(flat_item)
                        elif wmi_details.get("error"):
                             all_data_flat.append({**base_info, "DataType": "WMI", "Category": wmi_class, "Error": wmi_details["error"]})
                if "registry_data" in host_data:
                     for reg_path, reg_details in host_data["registry_data"].items():
                        if reg_details.get("status") == "collected" and reg_details.get("values"):
                            flat_item = {**base_info, "DataType": "Registry", "Category": reg_path}
                            if isinstance(reg_details["values"], dict):
                                for k,v in reg_details["values"].items():
                                    flat_item[f"Reg_{k}"] = str(v) if isinstance(v, (list,dict)) else v
                            else: # Handle non-dict values
                                flat_item[f"Reg_Value"] = str(reg_details["values"]) if isinstance(reg_details["values"], (list,dict)) else reg_details["values"]
                            all_data_flat.append(flat_item)
                        elif reg_details.get("error"):
                             all_data_flat.append({**base_info, "DataType": "Registry", "Category": reg_path, "Error": reg_details["error"]})
                if "errors" in host_data and host_data["errors"]:
                     for error_index, error_item in enumerate(host_data["errors"]): # Added index
                        all_data_flat.append({**base_info, "DataType": "GeneralError", "ErrorIndex": error_index, "Error": error_item})
            
            # Ensure openpyxl is installed for ExcelWriter, pandas might not explicitly require it at import time
            try:
                import openpyxl # Check if it can be imported
            except ImportError:
                logger.critical("The 'openpyxl' library is required for Excel report generation with pandas. Please run: pip install openpyxl")
                return None


            with pd.ExcelWriter(filepath, engine='openpyxl') as writer: 
                if all_data_flat:
                    df_details = pd.DataFrame(all_data_flat)
                    df_details.to_excel(writer, sheet_name='Detailed Scan Data', index=False)
                else: 
                    pd.DataFrame([{"Message": "No detailed data available for Excel report."}]).to_excel(writer, sheet_name='Detailed Scan Data', index=False)

                if summary_data:
                    df_summary = pd.DataFrame(summary_data)
                    df_summary.to_excel(writer, sheet_name='Scan Summary', index=False)
                else:
                     pd.DataFrame([{"Message": "No summary data available."}]).to_excel(writer, sheet_name='Scan Summary', index=False)
            
            logger.info(f"Attempted Excel report generation (placeholder functionality): {filepath}") # Clarified log
            return filepath

        except Exception as e:
            logger.error(f"Error during Excel report generation (placeholder) for {base_filename} (path: {filepath}): {str(e)}", exc_info=True)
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
        
        Args:
            scan_data: Dictionary with hostnames as keys and scan results as values
            format_type: Report format ('json', 'xml', 'html', 'csv', 'xlsx')
            base_filename: Base name for the output file (without extension)
            output_directory: Directory where the report should be saved
            
        Returns:
            Path to the generated file if successful, None if failed or unsupported format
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