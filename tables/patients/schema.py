"""
Patient table schema definition.
"""

# Table creation SQL
CREATE_PATIENTS_TABLE = """
CREATE TABLE IF NOT EXISTS patients (
    patient_id TEXT PRIMARY KEY,
    patient_name TEXT NOT NULL,
    patient_name_aliases TEXT,  -- JSON array of strings
    date_of_birth DATE,
    gender VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""

def create_patients_schema(db_manager):
    """
    Create patients table and indexes.
    
    Args:
        db_manager: DatabaseManager instance
    """
    # Create table
    db_manager.create_table("patients", CREATE_PATIENTS_TABLE)