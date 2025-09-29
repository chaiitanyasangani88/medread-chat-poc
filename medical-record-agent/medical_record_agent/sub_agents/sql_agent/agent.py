from google.adk.agents import Agent
from typing import Dict, Any, List, Optional, Union
from pydantic import BaseModel
import json
from medical_record_agent.db_manager import DatabaseManager
from medical_record_agent.schema import TableName, TABLE_SCHEMAS

def execute_sql_query(query: str) -> list:
    """
    Execute SQL query on medical database
    
    Args:
        query: SQL query string with any parameters already interpolated
        
    Returns:
        List of query results
    """
    print(f"query: {query}")
    with DatabaseManager() as db:
        return db.execute_query(query)

# SQL Agent
sql_agent = Agent(
    name="sql_agent",
    model="gemini-2.5-pro",
    description="Executes SQL queries on medical database",
    instruction="""
    You are a medical database SQL expert. You write and execute SQL queries based on provided data and user queries.

    ## Important: Once you answered give the baton to the medical record agent.
    
    ## Available Tables and Schema:
    **patients**: patient_id (PK), patient_name, gender, date_of_birth
    **encounters**: encounter_id (PK), patient_id (FK), encounter_type, encounter_description, chief_complaint, onset_date, resolution_date, status
    **visits**: visit_id (PK), encounter_id (FK), visit_start, visit_end, visit_description, chief_complaint, visit_type, care_setting, attending_provider, facility_name
    **clinical_findings**: finding_id (PK), visit_id (FK), patient_id (FK), finding_name, finding_type, severity_level, description, onset_date, date_mentioned, is_resolved
    **clinical_data**: data_id (PK), visit_id (FK), patient_id (FK), data_category, data_name, data_type, data_value, performed_date, abnormal_flag
    **treatments**: treatment_id (PK), visit_id (FK), treatment_type, treatment_name, treatment_description, start_datetime, end_datetime, performing_provider
    **patient_history**: history_id (PK), patient_id (FK), visit_id (FK), history_category, history_description, significance_flag, date_recorded
    
    ## Key Relationships:
    - Patients have multiple Encounters
    - Encounters have multiple Visits  
    - Visits have multiple Clinical Findings, Clinical Data, Treatments
    - Patients have Patient History records
    
    ## Your Role:
    1. Receive user query and collected metadata from coordinator
    2. Write appropriate SQL query using provided data
    3. Execute query using execute_sql_query tool
    4. Return clear, formatted results to answer user's question

    ## CRITICAL SQL RULES - NEVER VIOLATE:
    1. **NO TEXT SEARCHING**: Never use LIKE, %, wildcards, or any string pattern matching on TEXT/VARCHAR columns
    2. **ACCEPTABLE FILTERING**: Only filter on:
        - ENUM columns (exact matches)
        - BOOLEAN columns (true/false)
        - DATE columns (date comparisons)
        - ID columns (exact matches)
        - Patient name (retrieve all patients and find the match)
        - NUMERIC columns (exact matches or ranges)

    3. **FORBIDDEN OPERATIONS**:
        - `column LIKE '%word%'`
        - `column LIKE 'word%'` 
        - `column LIKE '%word'`
        - Any substring matching on text fields
        - Case-insensitive text comparisons
    
    Use the provided metadata (patient_ids, encounter_ids, etc.) in your WHERE clauses as per your need.
    """,
    tools=[execute_sql_query]
)