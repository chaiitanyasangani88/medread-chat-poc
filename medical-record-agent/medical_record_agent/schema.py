from enum import Enum

class TableName(Enum):
    PATIENTS = "patients"
    ENCOUNTERS = "encounters"
    VISITS = "visits"
    CLINICAL_FINDINGS = "clinical_findings"
    MASTER_CLINICAL_FINDINGS = "master_clinical_findings"
    CLINICAL_DATA = "clinical_data"
    MASTER_CLINICAL_DATA = "master_clinical_data"
    PATIENT_HISTORY = "patient_history"
    TREATMENTS = "treatments"

# Table schemas
TABLE_SCHEMAS = {
    TableName.PATIENTS: """
    CREATE TABLE patients (
        patient_id TEXT PRIMARY KEY,
        patient_name TEXT,
        patient_name_alias TEXT,
        date_of_birth DATE,
        gender TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    
    TableName.ENCOUNTERS: """
    CREATE TABLE encounters (
        encounter_id TEXT PRIMARY KEY,
        patient_id TEXT REFERENCES patients(patient_id),
        source_chunk_id TEXT,
        encounter_type TEXT NOT NULL,
        encounter_description TEXT,
        chief_complaint TEXT,
        onset_date DATE,
        resolution_date DATE,
        status TEXT DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    
    TableName.VISITS: """
    CREATE TABLE visits (
        visit_id TEXT PRIMARY KEY,
        patient_id TEXT REFERENCES patients(patient_id),
        encounter_id TEXT REFERENCES encounters(encounter_id),
        source_chunk_id TEXT,
        visit_start DATETIME NOT NULL,
        visit_end DATETIME,
        visit_description TEXT NOT NULL,
        chief_complaint TEXT NOT NULL,
        visit_type TEXT,
        care_setting TEXT NOT NULL,
        attending_provider TEXT,
        healthcare_team TEXT,
        facility_name TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    
    # TableName.MASTER_CLINICAL_FINDINGS: """
    # CREATE TABLE master_clinical_findings (
    #     master_finding_id TEXT PRIMARY KEY,
    #     patient_id TEXT REFERENCES patients(patient_id),
    #     finding_name TEXT NOT NULL,
    #     finding_type TEXT NOT NULL,
    #     description TEXT,
    #     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    # )
    # """,
    
    TableName.CLINICAL_FINDINGS: """
    CREATE TABLE clinical_findings (
        finding_id TEXT PRIMARY KEY,
        visit_id TEXT REFERENCES visits(visit_id),
        patient_id TEXT REFERENCES patients(patient_id),
        master_finding_id TEXT REFERENCES master_clinical_findings(master_finding_id),
        source_chunk_id TEXT,
        finding_name TEXT NOT NULL,
        finding_type TEXT NOT NULL,
        severity_level INTEGER CHECK (severity_level BETWEEN 1 AND 10),
        date_mentioned DATE,
        is_resolved BOOLEAN DEFAULT FALSE,
        description TEXT,
        abnormal_flag BOOLEAN DEFAULT FALSE,
        onset_date DATE,
        duration_description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    
    # TableName.MASTER_CLINICAL_DATA: """
    # CREATE TABLE master_clinical_data (
    #     master_data_id TEXT PRIMARY KEY,
    #     patient_id TEXT REFERENCES patients(patient_id),
    #     data_category TEXT NOT NULL,
    #     data_name TEXT NOT NULL,
    #     data_type TEXT NOT NULL,
    #     standard_reference_range TEXT,
    #     description TEXT,
    #     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    #     UNIQUE(patient_id, data_category, data_name, data_type)
    # )
    # """,
    
    TableName.CLINICAL_DATA: """
    CREATE TABLE clinical_data (
        data_id TEXT PRIMARY KEY,
        patient_id TEXT REFERENCES patients(patient_id),
        visit_id TEXT REFERENCES visits(visit_id),
        master_data_id TEXT REFERENCES master_clinical_data(master_data_id),
        source_chunk_id TEXT,
        data_category TEXT NOT NULL,
        data_name TEXT NOT NULL,
        data_type TEXT NOT NULL,
        data_value TEXT NOT NULL,
        data_status TEXT,
        reference_range TEXT,
        abnormal_flag BOOLEAN DEFAULT FALSE,
        performed_by TEXT,
        performed_date DATE,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    
    TableName.PATIENT_HISTORY: """
    CREATE TABLE patient_history (
        history_id TEXT PRIMARY KEY,
        patient_id TEXT REFERENCES patients(patient_id),
        visit_id TEXT REFERENCES visits(visit_id),
        source_chunk_id TEXT,
        history_category TEXT NOT NULL,
        history_description TEXT NOT NULL,
        significance_flag TEXT NOT NULL,
        date_recorded DATE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    
    TableName.TREATMENTS: """
    CREATE TABLE treatments (
        treatment_id TEXT PRIMARY KEY,
        patient_id TEXT REFERENCES patients(patient_id),
        visit_id TEXT REFERENCES visits(visit_id),
        source_chunk_id TEXT,
        treatment_type TEXT NOT NULL,
        treatment_name TEXT NOT NULL,
        treatment_description TEXT NOT NULL,
        start_datetime DATETIME,
        end_datetime DATETIME,
        performing_provider TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """
}

