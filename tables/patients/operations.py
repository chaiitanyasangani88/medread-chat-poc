"""
Patient table operations.
"""

import json
from typing import Dict, List, Optional
from datetime import datetime

from core.database import DatabaseManager
from .schema import create_patients_table


class PatientDB(DatabaseManager):
    """Patient-specific database operations."""
    
    def __init__(self, db_path: str = "medical_rag.db"):
        super().__init__(db_path)
        self.table_name = "patients"
        self._ensure_table_exists()
    
    def _ensure_table_exists(self):
        """Ensure patients table exists."""
        if not self.table_exists(self.table_name):
            create_patients_table(self)
    
    def _serialize_aliases(self, aliases: List[str]) -> str:
        """Convert aliases list to JSON string."""
        if not aliases:
            return "[]"
        return json.dumps(aliases)
    
    def _deserialize_aliases(self, aliases_json: str) -> List[str]:
        """Convert JSON string back to aliases list."""
        if not aliases_json:
            return []
        try:
            return json.loads(aliases_json)
        except json.JSONDecodeError:
            return []
    
    def create_patient(
        self, 
        patient_name: str,
        date_of_birth: Optional[str] = None,
        gender: Optional[str] = None,
        patient_name_aliases: Optional[List[str]] = None
    ) -> str:
        """
        Create a new patient record.
        
        Args:
            patient_name: Patient's primary name
            date_of_birth: Date of birth (YYYY-MM-DD format)
            gender: Patient's gender
            patient_name_aliases: List of alternative names
        
        Returns:
            Created patient's ID
        """
        patient_id = self.generate_uuid()
        
        data = {
            "patient_id": patient_id,
            "patient_name": patient_name,
            "patient_name_aliases": self._serialize_aliases(patient_name_aliases or []),
            "date_of_birth": date_of_birth,
            "gender": gender,
            "created_at": self.current_timestamp(),
            "updated_at": self.current_timestamp()
        }
        
        self.insert_record(self.table_name, data, return_id=False)
        return patient_id
    
    def get_patient_by_id(self, patient_id: str) -> Optional[Dict]:
        """
        Get patient by ID.
        
        Args:
            patient_id: Patient's ID
        
        Returns:
            Patient record with deserialized aliases or None
        """
        record = self.get_record(self.table_name, "patient_id = ?", (patient_id,))
        
        if record:
            record["patient_name_aliases"] = self._deserialize_aliases(
                record.get("patient_name_aliases", "")
            )
        
        return record
    
    def get_patient_by_name(self, patient_name: str) -> Optional[Dict]:
        """
        Get patient by exact name match.
        
        Args:
            patient_name: Patient's name
        
        Returns:
            Patient record with deserialized aliases or None
        """
        record = self.get_record(self.table_name, "patient_name = ?", (patient_name,))
        
        if record:
            record["patient_name_aliases"] = self._deserialize_aliases(
                record.get("patient_name_aliases", "")
            )
        
        return record
    
    def search_patients_by_name(self, search_term: str) -> List[Dict]:
        """
        Search patients by name (partial match).
        
        Args:
            search_term: Term to search for in names
        
        Returns:
            List of matching patient records
        """
        search_pattern = f"%{search_term}%"
        records = self.get_records(
            self.table_name,
            "patient_name LIKE ? OR patient_name_aliases LIKE ?",
            (search_pattern, search_pattern),
            order_by="patient_name"
        )
        
        for record in records:
            record["patient_name_aliases"] = self._deserialize_aliases(
                record.get("patient_name_aliases", "")
            )
        
        return records
    
    def update_patient(
        self, 
        patient_id: str,
        patient_name: Optional[str] = None,
        date_of_birth: Optional[str] = None,
        gender: Optional[str] = None,
        patient_name_aliases: Optional[List[str]] = None
    ) -> bool:
        """
        Update patient record.
        
        Args:
            patient_id: Patient's ID
            patient_name: New patient name
            date_of_birth: New date of birth
            gender: New gender
            patient_name_aliases: New aliases list
        
        Returns:
            True if record was updated, False if not found
        """
        update_data = {"updated_at": self.current_timestamp()}
        
        if patient_name is not None:
            update_data["patient_name"] = patient_name
        if date_of_birth is not None:
            update_data["date_of_birth"] = date_of_birth
        if gender is not None:
            update_data["gender"] = gender
        if patient_name_aliases is not None:
            update_data["patient_name_aliases"] = self._serialize_aliases(patient_name_aliases)
        
        affected = self.update_record(
            self.table_name,
            update_data,
            "patient_id = ?",
            (patient_id,)
        )
        
        return affected > 0
    
    def add_patient_alias(self, patient_id: str, alias: str) -> bool:
        """
        Add an alias to a patient's name list.
        
        Args:
            patient_id: Patient's ID
            alias: New alias to add
        
        Returns:
            True if alias was added, False if patient not found
        """
        patient = self.get_patient_by_id(patient_id)
        if not patient:
            return False
        
        aliases = patient["patient_name_aliases"]
        if alias not in aliases:
            aliases.append(alias)
            return self.update_patient(patient_id, patient_name_aliases=aliases)
        
        return True  # Alias already exists
    
    def delete_patient(self, patient_id: str) -> bool:
        """
        Delete a patient record.
        
        Args:
            patient_id: Patient's ID
        
        Returns:
            True if record was deleted, False if not found
        """
        affected = self.delete_record(self.table_name, "patient_id = ?", (patient_id,))
        return affected > 0