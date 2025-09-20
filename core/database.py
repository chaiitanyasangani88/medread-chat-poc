"""
Core database management for Medical RAG system using SQLite.
Provides base functionality that can be extended by table-specific operations.
"""

import sqlite3
import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
from datetime import datetime
import uuid


class DatabaseManager:
    """Base database manager for SQLite operations."""
    
    def __init__(self, db_path: str = "medical_rag.db"):
        """
        Initialize database manager.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.logger = logging.getLogger(__name__)
        self._ensure_db_directory()
        self._setup_logging()
    
    def _ensure_db_directory(self):
        """Ensure database directory exists."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def _setup_logging(self):
        """Setup logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections.
        
        Yields:
            sqlite3.Connection: Database connection
        """
        conn = None
        try:
            conn = sqlite3.connect(
                self.db_path,
                timeout=30.0,
                check_same_thread=False
            )
            # Enable foreign key constraints
            conn.execute("PRAGMA foreign_keys = ON")
            # Set row factory for dict-like access
            conn.row_factory = sqlite3.Row
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            self.logger.error(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    @contextmanager
    def get_cursor(self):
        """
        Context manager for database cursor with transaction handling.
        
        Yields:
            sqlite3.Cursor: Database cursor
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                yield cursor
                conn.commit()
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Transaction rolled back due to error: {e}")
                raise
    
    def execute_query(
        self, 
        query: str, 
        params: Optional[Tuple] = None,
        fetch: str = "none"
    ) -> Optional[Union[List[sqlite3.Row], sqlite3.Row]]:
        """
        Execute a SQL query with optional parameters.
        
        Args:
            query: SQL query string
            params: Query parameters tuple
            fetch: Fetch mode - "all", "one", or "none"
        
        Returns:
            Query results based on fetch mode
        """
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            if fetch == "all":
                return cursor.fetchall()
            elif fetch == "one":
                return cursor.fetchone()
            elif fetch == "none":
                return None
            else:
                raise ValueError("fetch must be 'all', 'one', or 'none'")
    
    def execute_many(self, query: str, params_list: List[Tuple]) -> int:
        """
        Execute query multiple times with different parameters.
        
        Args:
            query: SQL query string
            params_list: List of parameter tuples
        
        Returns:
            Number of affected rows
        """
        with self.get_cursor() as cursor:
            cursor.executemany(query, params_list)
            return cursor.rowcount
    
    def table_exists(self, table_name: str) -> bool:
        """
        Check if a table exists in the database.
        
        Args:
            table_name: Name of the table to check
        
        Returns:
            True if table exists, False otherwise
        """
        query = """
        SELECT name FROM sqlite_master 
        WHERE type='table' AND name=?
        """
        result = self.execute_query(query, (table_name,), fetch="one")
        return result is not None
    
    def create_table(self, table_name: str, schema: str) -> None:
        """
        Create a table with the given schema.
        
        Args:
            table_name: Name of the table
            schema: SQL CREATE TABLE statement
        """
        try:
            self.execute_query(schema)
            self.logger.info(f"Table '{table_name}' created successfully")
        except sqlite3.Error as e:
            self.logger.error(f"Error creating table '{table_name}': {e}")
            raise
    
    def drop_table(self, table_name: str) -> None:
        """
        Drop a table if it exists.
        
        Args:
            table_name: Name of the table to drop
        """
        query = f"DROP TABLE IF EXISTS {table_name}"
        try:
            self.execute_query(query)
            self.logger.info(f"Table '{table_name}' dropped successfully")
        except sqlite3.Error as e:
            self.logger.error(f"Error dropping table '{table_name}': {e}")
            raise
    
    def get_table_schema(self, table_name: str) -> List[Dict]:
        """
        Get schema information for a table.
        
        Args:
            table_name: Name of the table
        
        Returns:
            List of column information dictionaries
        """
        query = f"PRAGMA table_info({table_name})"
        rows = self.execute_query(query, fetch="all")
        
        if rows:
            return [dict(row) for row in rows]
        return []
    
    def insert_record(
        self, 
        table_name: str, 
        data: Dict[str, Any],
        return_id: bool = True
    ) -> Optional[str]:
        """
        Insert a record into a table.
        
        Args:
            table_name: Name of the table
            data: Dictionary of column-value pairs
            return_id: Whether to return the inserted record's ID
        
        Returns:
            ID of inserted record if return_id=True
        """
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?" for _ in data])
        query = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"
        
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, tuple(data.values()))
                if return_id:
                    # Assume primary key is the first column and is UUID/text
                    return cursor.lastrowid or list(data.values())[0]
            self.logger.debug(f"Record inserted into {table_name}")
        except sqlite3.Error as e:
            self.logger.error(f"Error inserting into {table_name}: {e}")
            raise
    
    def update_record(
        self, 
        table_name: str, 
        data: Dict[str, Any], 
        where_clause: str,
        where_params: Tuple = ()
    ) -> int:
        """
        Update records in a table.
        
        Args:
            table_name: Name of the table
            data: Dictionary of column-value pairs to update
            where_clause: WHERE clause (without WHERE keyword)
            where_params: Parameters for WHERE clause
        
        Returns:
            Number of affected rows
        """
        set_clause = ", ".join([f"{col} = ?" for col in data.keys()])
        query = f"UPDATE {table_name} SET {set_clause} WHERE {where_clause}"
        params = tuple(data.values()) + where_params
        
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, params)
                affected = cursor.rowcount
            self.logger.debug(f"Updated {affected} records in {table_name}")
            return affected
        except sqlite3.Error as e:
            self.logger.error(f"Error updating {table_name}: {e}")
            raise
    
    def delete_record(
        self, 
        table_name: str, 
        where_clause: str, 
        where_params: Tuple = ()
    ) -> int:
        """
        Delete records from a table.
        
        Args:
            table_name: Name of the table
            where_clause: WHERE clause (without WHERE keyword)
            where_params: Parameters for WHERE clause
        
        Returns:
            Number of affected rows
        """
        query = f"DELETE FROM {table_name} WHERE {where_clause}"
        
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, where_params)
                affected = cursor.rowcount
            self.logger.debug(f"Deleted {affected} records from {table_name}")
            return affected
        except sqlite3.Error as e:
            self.logger.error(f"Error deleting from {table_name}: {e}")
            raise
    
    def get_record(
        self, 
        table_name: str, 
        where_clause: str, 
        where_params: Tuple = ()
    ) -> Optional[Dict]:
        """
        Get a single record from a table.
        
        Args:
            table_name: Name of the table
            where_clause: WHERE clause (without WHERE keyword)
            where_params: Parameters for WHERE clause
        
        Returns:
            Dictionary of record data or None
        """
        query = f"SELECT * FROM {table_name} WHERE {where_clause}"
        row = self.execute_query(query, where_params, fetch="one")
        
        return dict(row) if row else None
    
    def get_records(
        self, 
        table_name: str, 
        where_clause: str = "1=1", 
        where_params: Tuple = (),
        order_by: str = "",
        limit: Optional[int] = None
    ) -> List[Dict]:
        """
        Get multiple records from a table.
        
        Args:
            table_name: Name of the table
            where_clause: WHERE clause (without WHERE keyword)
            where_params: Parameters for WHERE clause
            order_by: ORDER BY clause (without ORDER BY keyword)
            limit: Maximum number of records to return
        
        Returns:
            List of record dictionaries
        """
        query = f"SELECT * FROM {table_name} WHERE {where_clause}"
        
        if order_by:
            query += f" ORDER BY {order_by}"
        
        if limit:
            query += f" LIMIT {limit}"
        
        rows = self.execute_query(query, where_params, fetch="all")
        return [dict(row) for row in rows] if rows else []
    
    @staticmethod
    def generate_uuid() -> str:
        """Generate a new UUID string."""
        return str(uuid.uuid4())
    
    @staticmethod
    def current_timestamp() -> str:
        """Get current timestamp as string."""
        return datetime.now().isoformat()
    
    def get_database_info(self) -> Dict[str, Any]:
        """
        Get general database information.
        
        Returns:
            Dictionary with database metadata
        """
        info = {
            "database_path": str(self.db_path),
            "database_size": self.db_path.stat().st_size if self.db_path.exists() else 0,
            "tables": []
        }
        
        # Get list of tables
        query = "SELECT name FROM sqlite_master WHERE type='table'"
        rows = self.execute_query(query, fetch="all")
        
        if rows:
            for row in rows:
                table_name = row["name"]
                count_query = f"SELECT COUNT(*) as count FROM {table_name}"
                count_row = self.execute_query(count_query, fetch="one")
                
                info["tables"].append({
                    "name": table_name,
                    "record_count": count_row["count"] if count_row else 0
                })
        
        return info