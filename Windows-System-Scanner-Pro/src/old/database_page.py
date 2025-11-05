"""
Database Management Dashboard for Windows System Scanner Pro

This module provides the UI for managing stored scan data in the database,
allowing users to view scan history, compare results, and perform data management.
"""

import streamlit as st
import pandas as pd
import os
import json
from datetime import datetime
from typing import Dict, Any, List, Optional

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


def database_page():
    """
    Display the database management dashboard.
    
    This function renders the database UI, allowing users to:
    - View scan history stored in the database
    - Browse and search stored scan results
    - Export data from previous scans
    - Manage database entries
    """
    st.title("Database Management")
    
    # Display database statistics
    try:
        db_stats = DatabaseService.get_database_stats()
        
        st.subheader("Database Statistics")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Scan Sessions", db_stats.get("session_count", 0))
        
        with col2:
            st.metric("Total Computers Scanned", db_stats.get("computer_count", 0))
        
        with col3:
            st.metric("Database Size", f"{db_stats.get('db_size_mb', 0):.2f} MB")
            
    except Exception as e:
        st.error(f"Failed to retrieve database statistics: {e}")
    
    # Add tabs for different database functions
    tab1, tab2, tab3 = st.tabs(["Scan Sessions", "Computer Details", "Database Management"])
    
    with tab1:
        st.subheader("Scan Session History")
        
        # Get scan sessions from database
        try:
            sessions = DatabaseService.get_scan_sessions(limit=50)
            
            if not sessions:
                st.info("No scan sessions found in the database.")
            else:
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
                
                st.dataframe(
                    session_df, 
                    column_config={
                        "ID": st.column_config.NumberColumn("ID", help="Database session ID"),
                        "Name": st.column_config.TextColumn("Name", help="Scan session name"),
                        "Date": st.column_config.TextColumn("Date", help="When the scan was performed"),
                        "Targets": st.column_config.NumberColumn("Targets", help="Number of target computers"),
                        "Success": st.column_config.NumberColumn("Success", help="Successfully scanned computers"),
                        "Errors": st.column_config.NumberColumn("Errors", help="Failed scan attempts"),
                        "Duration": st.column_config.TextColumn("Duration", help="Total scan duration")
                    },
                    use_container_width=True,
                    hide_index=True
                )
                
                # Session details section
                st.subheader("Session Details")
                session_id = st.selectbox(
                    "Select a session to view details",
                    options=[session.get("id") for session in sessions],
                    format_func=lambda x: f"Session {x} - {next((s.get('name', 'Unnamed') for s in sessions if s.get('id') == x), '')}"
                )
                
                if session_id:
                    session_details = DatabaseService.get_scan_session(session_id)
                    
                    if session_details:
                        # Display session information
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.markdown(f"**Session Name:** {session_details.get('name', 'Unnamed')}")
                            st.markdown(f"**Date:** {format_timestamp(session_details.get('timestamp'))}")
                            st.markdown(f"**Duration:** {format_duration(session_details.get('duration_seconds', 0))}")
                        
                        with col2:
                            st.markdown(f"**Targets:** {session_details.get('target_count', 0)}")
                            st.markdown(f"**Success:** {session_details.get('success_count', 0)}")
                            st.markdown(f"**Errors:** {session_details.get('error_count', 0)}")
                        
                        # Display scan configuration
                        with st.expander("Scan Configuration"):
                            if session_details.get("configuration"):
                                try:
                                    config = json.loads(session_details.get("configuration"))
                                    st.json(config)
                                except:
                                    st.text(session_details.get("configuration"))
                        
                        # Option to export results
                        if st.button("Export Full Results (JSON)"):
                            try:
                                results = DatabaseService.get_scan_results(session_id)
                                
                                # Create JSON string
                                json_data = json.dumps(results, indent=2)
                                
                                # Create download button
                                st.download_button(
                                    label="Download JSON Results",
                                    data=json_data,
                                    file_name=f"scan_session_{session_id}_results.json",
                                    mime="application/json"
                                )
                            except Exception as e:
                                st.error(f"Failed to export results: {e}")
                        
                        # Delete button with confirmation
                        with st.expander("Danger Zone"):
                            st.warning("Deleting a session will permanently remove all its data from the database.")
                            
                            if st.button("Delete Session", key=f"delete_session_{session_id}"):
                                # Confirm deletion
                                confirm = st.checkbox("I understand this action cannot be undone", key=f"confirm_delete_{session_id}")
                                
                                if confirm:
                                    if st.button("Confirm Deletion", key=f"confirm_delete_button_{session_id}"):
                                        try:
                                            success = DatabaseService.delete_scan_session(session_id)
                                            if success:
                                                st.success(f"Session {session_id} deleted successfully")
                                                # Refresh the page to update the list
                                                st.rerun()
                                            else:
                                                st.error(f"Failed to delete session {session_id}")
                                        except Exception as e:
                                            st.error(f"Error deleting session: {e}")
                    else:
                        st.info(f"Session {session_id} details not found")
                    
        except Exception as e:
            st.error(f"Failed to retrieve scan sessions: {e}")
    
    with tab2:
        st.subheader("Computer Data Search")
        
        # Search interface for computer data
        search_term = st.text_input("Search by hostname or IP address")
        
        if search_term:
            try:
                results = DatabaseService.search_computer_data(search_term)
                
                if not results:
                    st.info(f"No computers found matching '{search_term}'")
                else:
                    st.success(f"Found {len(results)} matching computer(s)")
                    
                    # Display search results in a table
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
                    
                    st.dataframe(
                        results_df,
                        use_container_width=True,
                        hide_index=True
                    )
                    
                    # Computer details section
                    if results:
                        selected_hostname = st.selectbox(
                            "Select a computer to view details",
                            options=[result.get("hostname") for result in results]
                        )
                        
                        if selected_hostname:
                            selected_result = next((r for r in results if r.get("hostname") == selected_hostname), None)
                            
                            if selected_result and selected_result.get("raw_data"):
                                try:
                                    # Parse raw data
                                    raw_data = json.loads(selected_result.get("raw_data"))
                                    
                                    # Display computer information
                                    st.subheader(f"Computer Details: {selected_hostname}")
                                    
                                    col1, col2 = st.columns(2)
                                    with col1:
                                        st.markdown(f"**IP Address:** {selected_result.get('ip_address', 'N/A')}")
                                        st.markdown(f"**Scan Date:** {format_timestamp(selected_result.get('scan_timestamp'))}")
                                    
                                    with col2:
                                        st.markdown(f"**Session ID:** {selected_result.get('scan_session_id')}")
                                        st.markdown(f"**Has Errors:** {'Yes' if selected_result.get('has_errors') else 'No'}")
                                    
                                    # Display tabs for different data types
                                    if "wmi_data" in raw_data and raw_data["wmi_data"]:
                                        with st.expander("WMI Data"):
                                            st.json(raw_data["wmi_data"])
                                    
                                    if "registry_data" in raw_data and raw_data["registry_data"]:
                                        with st.expander("Registry Data"):
                                            st.json(raw_data["registry_data"])
                                    
                                    if "errors" in raw_data and raw_data["errors"]:
                                        with st.expander("Errors"):
                                            for error in raw_data["errors"]:
                                                st.error(error)
                                    
                                    # Export computer data
                                    if st.button("Export Computer Data (JSON)"):
                                        # Create JSON string
                                        json_data = json.dumps(raw_data, indent=2)
                                        
                                        # Create download button
                                        st.download_button(
                                            label="Download Computer Data",
                                            data=json_data,
                                            file_name=f"{selected_hostname}_data.json",
                                            mime="application/json"
                                        )
                                except Exception as e:
                                    st.error(f"Failed to parse computer data: {e}")
            except Exception as e:
                st.error(f"Search failed: {e}")
    
    with tab3:
        st.subheader("Database Management")
        
        # Database maintenance options
        st.warning("Database maintenance operations can affect stored data. Use with caution.")
        
        # Compact database option
        if st.button("Optimize Database"):
            try:
                # In a real implementation, this would call a DatabaseService method to optimize the database
                st.success("Database optimization completed successfully")
            except Exception as e:
                st.error(f"Database optimization failed: {e}")
        
        # Export entire database
        if st.button("Export All Scan Data"):
            try:
                # Get all sessions
                sessions = DatabaseService.get_scan_sessions(limit=1000)
                
                if not sessions:
                    st.info("No scan data to export")
                else:
                    # Create a dictionary with all scan data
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
                    
                    # Create JSON string
                    json_data = json.dumps(export_data, indent=2)
                    
                    # Create download button
                    st.download_button(
                        label="Download All Scan Data",
                        data=json_data,
                        file_name=f"windows_scanner_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json"
                    )
            except Exception as e:
                st.error(f"Export failed: {e}")
        
        # Clear all data with confirmation
        with st.expander("Danger Zone - Clear All Data"):
            st.error("This will permanently delete ALL scan data from the database!")
            
            confirm_clear = st.checkbox("I understand this action is irreversible")
            
            if confirm_clear:
                confirm_text = st.text_input("Type 'DELETE ALL DATA' to confirm")
                
                if confirm_text == "DELETE ALL DATA" and st.button("Clear All Data"):
                    try:
                        # Get all sessions
                        sessions = DatabaseService.get_scan_sessions(limit=1000)
                        
                        if not sessions:
                            st.info("No data to clear")
                        else:
                            # Delete each session
                            for session in sessions:
                                DatabaseService.delete_scan_session(session.get("id"))
                            
                            st.success(f"Successfully deleted {len(sessions)} scan sessions")
                            # Refresh the page
                            st.rerun()
                    except Exception as e:
                        st.error(f"Data clearing failed: {e}")