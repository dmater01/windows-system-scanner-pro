"""
Database Module for Windows System Scanner Pro

This module provides the database connectivity and models for persisting
scan results, history, and configurations.
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Union

import sqlalchemy
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from sqlalchemy.exc import SQLAlchemyError

# Get the configured logger
logger = logging.getLogger("windows_scanner")

# Create database directory if it doesn't exist
DB_DIR = "database"
if not os.path.exists(DB_DIR):
    try:
        os.makedirs(DB_DIR)
    except OSError as e:
        logger.error(f"Failed to create database directory {DB_DIR}: {e}", exc_info=True)
        DB_DIR = "." # Fallback to current directory if creation fails

DATABASE_URL = f"sqlite:///{os.path.join(DB_DIR, 'scanner.db')}"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ScanSession(Base):
    """Model representing a scan session."""
    __tablename__ = "scan_sessions"

    id = Column(Integer, primary_key=True, index=True)
    scan_id_str = Column(String, unique=True, index=True, nullable=False)
    timestamp = Column(DateTime, default=datetime.now)
    name = Column(String, index=True)
    description = Column(String, nullable=True)
    target_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    duration_seconds = Column(Integer, default=0)
    configuration = Column(Text)  # Store as JSON string

    computers = relationship("ComputerData", back_populates="session", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "scan_id_str": self.scan_id_str,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "name": self.name,
            "description": self.description,
            "target_count": self.target_count,
            "success_count": self.success_count,
            "error_count": self.error_count,
            "duration_seconds": self.duration_seconds,
            "configuration": json.loads(self.configuration) if self.configuration else {}
        }

class ComputerData(Base):
    """Model representing data collected for a single computer in a scan session."""
    __tablename__ = "computer_data"

    id = Column(Integer, primary_key=True, index=True)
    scan_session_id = Column(Integer, ForeignKey("scan_sessions.id"), nullable=False)
    hostname = Column(String, index=True)
    ip_address = Column(String, nullable=True, index=True)
    scan_timestamp = Column(DateTime, default=datetime.now)
    has_errors = Column(Boolean, default=False)
    wmi_data_count = Column(Integer, default=0)
    registry_data_count = Column(Integer, default=0)
    raw_data = Column(Text)  # Store as JSON string

    session = relationship("ScanSession", back_populates="computers")

    def to_dict(self):
        return {
            "id": self.id,
            "scan_session_id": self.scan_session_id,
            "hostname": self.hostname,
            "ip_address": self.ip_address,
            "scan_timestamp": self.scan_timestamp.isoformat() if self.scan_timestamp else None,
            "has_errors": self.has_errors,
            "wmi_data_count": self.wmi_data_count,
            "registry_data_count": self.registry_data_count,
            "data": json.loads(self.raw_data) if self.raw_data else {}
        }

class DatabaseService:
    """Provides static methods for database operations."""

    @staticmethod
    def get_db_session() -> Session:
        """Creates and returns a new database session."""
        return SessionLocal()

    @staticmethod
    def create_tables():
        """Create all database tables."""
        try:
            Base.metadata.create_all(bind=engine)
            logger.info("Database tables created or already exist.")
        except Exception as e:
            logger.error(f"Error creating database tables: {e}", exc_info=True)

    @staticmethod
    def store_scan_results(
        scan_id: str,
        scan_name: str,
        scan_description: str,
        scan_configuration: Dict[str, Any],
        all_targets_data: Dict[str, Any]
    ) -> Optional[int]:
        """
        Store results of a full scan session and its associated computer data.
        The scan_id provided by the orchestrator is used for the ScanSession.scan_id_str.
        """
        db: Optional[Session] = None # Ensure db is defined for finally block
        try:
            db = DatabaseService.get_db_session()

            target_count = len(all_targets_data)
            success_count = sum(1 for data in all_targets_data.values() if not data.get("errors"))
            error_count = target_count - success_count

            duration = scan_configuration.get("duration_seconds", 0)
            if not isinstance(duration, (int, float)): # Basic type check
                logger.warning(f"Invalid duration_seconds type ({type(duration)}), defaulting to 0.")
                duration = 0

            scan_session = ScanSession(
                scan_id_str=scan_id, # Use the orchestrator-generated scan_id
                timestamp=datetime.now(), # Overall session timestamp
                name=scan_name,
                description=scan_description,
                target_count=target_count,
                success_count=success_count,
                error_count=error_count,
                duration_seconds=int(duration),
                configuration=json.dumps(scan_configuration, default=str)
            )
            db.add(scan_session)
            db.flush()  # To get scan_session.id for foreign key relationships

            if scan_session.id is None:
                logger.error("Failed to obtain scan_session.id after flush. Aborting computer data storage.")
                db.rollback()
                return None

            for hostname_key, target_specific_data in all_targets_data.items():
                if not isinstance(target_specific_data, dict):
                    logger.warning(f"Skipping target {hostname_key} due to invalid data format: {type(target_specific_data)}")
                    continue

                actual_hostname = target_specific_data.get("target", hostname_key)
                
                # --- CORRECTED IP ADDRESS LOGIC ---
                if actual_hostname != hostname_key and "." in actual_hostname: # actual_hostname is likely an IP, and different from the key
                    ip_address = actual_hostname
                elif "." in hostname_key: # hostname_key itself is likely an IP
                    ip_address = hostname_key
                else: # No clear IP found
                    ip_address = None
                # --- END CORRECTED IP ADDRESS LOGIC ---

                wmi_count = 0
                if "wmi_data" in target_specific_data and isinstance(target_specific_data["wmi_data"], dict):
                    for wmi_class_data in target_specific_data["wmi_data"].values():
                        if isinstance(wmi_class_data, dict):
                             wmi_count += wmi_class_data.get("count",0)

                reg_count = 0
                if "registry_data" in target_specific_data and isinstance(target_specific_data["registry_data"], dict):
                    for reg_key_data in target_specific_data["registry_data"].values():
                        if isinstance(reg_key_data, dict):
                            reg_count += reg_key_data.get("count",0)

                has_errors = bool(target_specific_data.get("errors"))

                target_timestamp_str = target_specific_data.get("timestamp", datetime.now().isoformat())
                try:
                    computer_scan_timestamp = datetime.fromisoformat(target_timestamp_str)
                except ValueError:
                    logger.warning(f"Invalid timestamp format for target {hostname_key}: {target_timestamp_str}. Using current time.")
                    computer_scan_timestamp = datetime.now()

                computer_rec = ComputerData(
                    scan_session_id=scan_session.id,
                    hostname=hostname_key,
                    ip_address=ip_address,
                    scan_timestamp=computer_scan_timestamp,
                    has_errors=has_errors,
                    wmi_data_count=wmi_count,
                    registry_data_count=reg_count,
                    raw_data=json.dumps(target_specific_data, default=str)
                )
                db.add(computer_rec)

            db.commit()
            logger.info(f"Stored scan session '{scan_name}' (Scan ID: {scan_id}, DB ID: {scan_session.id}) with {len(all_targets_data)} computer records.")
            return scan_session.id
        except SQLAlchemyError as e_sql:
            logger.error(f"SQLAlchemyError storing scan results: {str(e_sql)}", exc_info=True)
            if db: db.rollback()
            return None
        except Exception as e:
            logger.error(f"Unexpected error storing scan results: {str(e)}", exc_info=True)
            if db: db.rollback()
            return None
        finally:
            if db: db.close()

    @staticmethod
    def get_scan_sessions(limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieve recent scan sessions."""
        db: Optional[Session] = None
        try:
            db = DatabaseService.get_db_session()
            sessions = db.query(ScanSession).order_by(ScanSession.timestamp.desc()).limit(limit).all()
            return [session.to_dict() for session in sessions]
        except Exception as e:
            logger.error(f"Error retrieving scan sessions: {str(e)}", exc_info=True)
            return []
        finally:
            if db: db.close()

    @staticmethod
    def get_scan_session(session_db_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve a specific scan session by its database ID."""
        db: Optional[Session] = None
        try:
            db = DatabaseService.get_db_session()
            session = db.query(ScanSession).filter(ScanSession.id == session_db_id).first()
            return session.to_dict() if session else None
        except Exception as e:
            logger.error(f"Error retrieving scan session ID {session_db_id}: {str(e)}", exc_info=True)
            return None
        finally:
            if db: db.close()

    @staticmethod
    def get_scan_results(session_db_id: int) -> Dict[str, Any]:
        """Retrieve all computer results for a given scan session ID."""
        db: Optional[Session] = None
        results = {}
        try:
            db = DatabaseService.get_db_session()
            computers = db.query(ComputerData).filter(ComputerData.scan_session_id == session_db_id).all()
            for comp_data in computers:
                hostname = comp_data.hostname
                if comp_data.raw_data:
                    try:
                        results[hostname] = json.loads(comp_data.raw_data)
                    except json.JSONDecodeError:
                        logger.error(f"Could not parse raw_data for computer {hostname} in session {session_db_id}")
                        results[hostname] = {"error": "Failed to parse stored raw data."}
                else:
                    results[hostname] = {"error": "No raw data stored."}
            return results
        except Exception as e:
            logger.error(f"Error retrieving scan results for session ID {session_db_id}: {str(e)}", exc_info=True)
            return {"error": f"Failed to retrieve results: {str(e)}"}
        finally:
            if db: db.close()

    @staticmethod
    def delete_scan_session(session_db_id: int) -> bool:
        """Delete a scan session and its associated computer data."""
        db: Optional[Session] = None
        try:
            db = DatabaseService.get_db_session()
            session = db.query(ScanSession).filter(ScanSession.id == session_db_id).first()
            if session:
                db.delete(session)
                db.commit()
                logger.info(f"Deleted scan session {session_db_id}")
                return True
            logger.warning(f"Scan session {session_db_id} not found for deletion.")
            return False
        except Exception as e:
            logger.error(f"Error deleting scan session {session_db_id}: {str(e)}", exc_info=True)
            if db: db.rollback()
            return False
        finally:
            if db: db.close()

    @staticmethod
    def search_computer_data(search_term: str) -> List[Dict[str, Any]]:
        """Search for computer data across all scan sessions by hostname or IP."""
        db: Optional[Session] = None
        try:
            db = DatabaseService.get_db_session()
            search_pattern = f"%{search_term}%"
            computers = db.query(ComputerData).join(ScanSession).\
                filter(
                    sqlalchemy.or_(
                        ComputerData.hostname.ilike(search_pattern),
                        ComputerData.ip_address.ilike(search_pattern)
                    )
                ).\
                order_by(ScanSession.timestamp.desc(), ComputerData.hostname).all()

            return [
                {
                    "computer": comp.to_dict(),
                    "session": comp.session.to_dict()
                } for comp in computers
            ]
        except Exception as e:
            logger.error(f"Error searching for computer data: {str(e)}", exc_info=True)
            return []
        finally:
            if db: db.close()

    @staticmethod
    def get_database_stats() -> Dict[str, Any]:
        """
        Get statistics about the database.
        """
        db: Optional[Session] = None
        try:
            db = DatabaseService.get_db_session()

            session_count = db.query(ScanSession).count()
            computer_count = db.query(ComputerData).count()

            db_file_path = None
            if db.bind and hasattr(db.bind.url, 'database'):
                 db_file_path = db.bind.url.database

            db_size_bytes = 0
            if db_file_path and os.path.exists(db_file_path):
                db_size_bytes = os.path.getsize(db_file_path)
            db_size_mb = db_size_bytes / (1024 * 1024)

            return {
                "session_count": session_count,
                "computer_count": computer_count,
                "db_size_mb": db_size_mb
            }
        except Exception as e:
            logger.error(f"Error getting database stats: {str(e)}", exc_info=True)
            return {
                "session_count": 0,
                "computer_count": 0,
                "db_size_mb": 0.0
            }
        finally:
            if db: db.close()

try:
    DatabaseService.create_tables()
except Exception as e_create_tbl:
    logger.critical(f"Failed to create database tables on module load: {e_create_tbl}", exc_info=True)