import sqlite3
import uuid
from typing import Dict, Any, Optional, List
from datetime import datetime
from medical_record_agent.schema import TableName, TABLE_SCHEMAS

class DatabaseManager:
    def __init__(self, db_path: str = "/Users/vivek/Documents/medical_rag/medical_records.db"):
        self.db_path = db_path
        self.connection = None
    
    def connect(self):
        """Establish database connection"""
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        return self.connection
    
    def disconnect(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def __enter__(self):
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
    
    def create_table(self, table_name: TableName):
        """Create a table if it doesn't exist"""
        if not self.connection:
            raise Exception("Database not connected")
        
        schema = TABLE_SCHEMAS.get(table_name)
        if not schema:
            raise ValueError(f"Schema not found for table: {table_name}")
        
        cursor = self.connection.cursor()
        cursor.execute(schema)
        self.connection.commit()
    
    def drop_table(self, table_name: TableName):
        """Drop a table if it exists"""
        if not self.connection:
            raise Exception("Database not connected")
        
        cursor = self.connection.cursor()
        cursor.execute(f"DROP TABLE IF EXISTS {table_name.value}")
        self.connection.commit()
    
    def table_exists(self, table_name: TableName) -> bool:
        """Check if table exists"""
        if not self.connection:
            raise Exception("Database not connected")
        
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name=?
        """, (table_name.value,))
        return cursor.fetchone() is not None
    
    def execute_query(self, query: str, params: tuple = ()) -> List[Dict]:
        """Execute a SELECT query and return results as list of dictionaries"""
        if not self.connection:
            raise Exception("Database not connected")
        
        cursor = self.connection.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        return [dict(row) for row in rows]
    
    def execute_single_query(self, query: str, params: tuple = ()) -> Optional[Dict]:
        """Execute a SELECT query and return single result as dictionary"""
        if not self.connection:
            raise Exception("Database not connected")
        
        cursor = self.connection.cursor()
        cursor.execute(query, params)
        row = cursor.fetchone()
        
        return dict(row) if row else None
    
    def execute_non_query(self, query: str, params: tuple = ()) -> int:
        """Execute INSERT/UPDATE/DELETE query and return rows affected"""
        if not self.connection:
            raise Exception("Database not connected")
        
        cursor = self.connection.cursor()
        cursor.execute(query, params)
        self.connection.commit()
        
        return cursor.rowcount

