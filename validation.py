# validation.py
from pydantic import BaseModel
from typing import Any, Dict

def is_valid_patient_info(patient_info: Any) -> bool:
    """Check if patient info is valid (non-null and non-empty)"""
    if not patient_info:
        return False
    
    # Check if it's a Pydantic model instance
    if isinstance(patient_info, BaseModel):
        data = patient_info.model_dump()
    elif isinstance(patient_info, dict):
        data = patient_info
    else:
        return False
    
    # Check if at least one field has meaningful data
    for key, value in data.items():
        if value is not None and value != "":
            return True
    
    return False

def patient_info_to_dict(patient_info: Any) -> Dict[str, Any]:
    """Convert patient info to dictionary for database insertion"""
    if isinstance(patient_info, BaseModel):
        data = patient_info.model_dump()
    elif isinstance(patient_info, dict):
        data = patient_info.copy()
    else:
        raise ValueError("Invalid patient info format")
    
    # Map fields to database schema
    db_data = {}
    if data.get('name'):
        db_data['patient_name'] = data['name']
    if data.get('gender'):
        db_data['gender'] = data['gender']
    if data.get('date_of_birth'):
        db_data['date_of_birth'] = data['date_of_birth']
    
    return db_data

# usage_example.py
from db_manager import DatabaseManager
from schemas import TableName
from validation import is_valid_patient_info, patient_info_to_dict

def process_patient_extraction(pdf_path, page_number):
    """Complete workflow for patient extraction and database insertion"""
    
    # Extract patient info (your existing function)
    patient_info = extract_patient_info(pdf_path, page_number)
    
    # Validate the extraction result
    if not is_valid_patient_info(patient_info):
        print("Invalid or empty patient information extracted")
        return None
    
    # Convert to database format
    patient_data = patient_info_to_dict(patient_info)
    
    # Database operations
    with DatabaseManager() as db:
        # Create table if it doesn't exist
        if not db.table_exists(TableName.PATIENTS):
            db.create_table(TableName.PATIENTS)
        
        # Insert patient record
        patient_id = db.insert_record(TableName.PATIENTS, patient_data)
        print(f"Patient record inserted with ID: {patient_id}")
        
        return patient_id

# Example usage:
if __name__ == "__main__":
    # Process patient extraction
    patient_id = process_patient_extraction("sample.pdf", 1)
    
    # Example of other database operations
    with DatabaseManager() as db:
        # Get patient record
        patient = db.get_record(TableName.PATIENTS, patient_id=patient_id)
        print(f"Retrieved patient: {patient}")
        
        # Drop table if needed
        # db.drop_table(TableName.PATIENTS)