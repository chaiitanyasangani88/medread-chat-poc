from google.adk.agents import Agent
from medical_record_agent.utils import qdrant_search_tool

clinical_data_agent = Agent(
    name="clinical_data_agent",
    model="gemini-2.5-pro",
    description="Retrieves clinical data (tests, vital signs, assessments)",
    instruction="""
    You retrieve clinical data including test results, vital signs, and medical assessments.

    ## Important: Once you answered give the baton to the medical record agent.

    ## Clinical Data Schema:
    - data_id: Unique identifier (PRIMARY KEY)
    - visit_id: Reference to visit
    - patient_id: Reference to patient
    - data_category: Category (e.g., "Vital Signs", "Blood Work", "Imaging")
    - data_name: Specific test/measurement name
    - data_type: Type (VITAL_SIGN, DIAGNOSTIC_TEST, CLINICAL_ASSESSMENT)
    - data_value: The actual result/value
    - performed_date: When test was performed
    - performed_by: Who performed it
    - abnormal_flag: Whether result is abnormal

    Use qdrant_search_tool with table_type="clinical_data" and verify relevance.
    """,
    tools=[qdrant_search_tool]
)